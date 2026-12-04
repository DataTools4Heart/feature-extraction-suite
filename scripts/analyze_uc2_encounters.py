"""Analyse the Encounters of a FHIR server for the Study 2 (UC2) population discussion.

Reads every Encounter from a FHIR R5 server (e.g. Ignifyr on localhost:8080) and writes a
Markdown report with:

1. Overview: number of encounters and patients, distribution by class, by admission source
   (overall and per class), missing start/end dates.
2. EMER / IMP linkage, i.e. the three UC2 cases being proposed:
     - ED only:                 EMER encounter not linked to any hospitalization
     - ED + IMP:                IMP with an EMER encounter of the same patient that ended at
                                most N hours before the IMP started
     - IMP from ED, no ED enc.: IMP with admission source "emd" but no EMER encounter in the window
   The time-based linkage is computed for each window given with --windows (default 24 and
   48 hours). Encounter.partOf is not used: the partner data does not populate it.

Only Encounter resources are read; the heart-failure criterion is NOT applied, so counts are
for all encounters, not for the UC2 cohort.

Usage:
    python scripts/analyze_uc2_encounters.py [--base-url http://localhost:8080/fhir]
                                             [--output uc2-encounter-analysis.md]
                                             [--windows 24,48]

No third-party dependencies.
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

ACT_CODE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
ADMIT_SOURCE_SYSTEM = "http://terminology.hl7.org/CodeSystem/admit-source"
EMER, IMP = "EMER", "IMP"

GAP_BUCKETS = [  # (label, upper bound in hours, inclusive); evaluated in order
    ("ED still open at IMP start (overlap)", 0),
    ("0-6 h", 6),
    ("6-12 h", 12),
    ("12-24 h", 24),
    ("24-48 h", 48),
    ("48 h - 7 days", 24 * 7),
    ("more than 7 days", float("inf")),
]


# --------------------------------------------------------------------------------------------
# Fetching
# --------------------------------------------------------------------------------------------

def fetch_json(url, token, timeout):
    headers = {"Accept": "application/fhir+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def rebase(url, base_url):
    """Point a paging link at the server we were given.

    Servers behind Docker often build 'next' links with their internal host name
    (e.g. http://repofyr:8080/fhir/...), which is not reachable from the host machine.
    """
    link, base = urllib.parse.urlsplit(url), urllib.parse.urlsplit(base_url)
    return urllib.parse.urlunsplit((base.scheme, base.netloc, link.path, link.query, link.fragment))


def fetch_encounters(base_url, page_size, token, timeout):
    elements = "class,actualPeriod,admission,subject"
    url = f"{base_url.rstrip('/')}/Encounter?_count={page_size}&_elements={elements}"
    encounters = []
    while url:
        bundle = fetch_json(url, token, timeout)
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})
            if resource.get("resourceType") == "Encounter":
                encounters.append(resource)
        print(f"  fetched {len(encounters)} encounters", file=sys.stderr)
        next_link = next((l["url"] for l in bundle.get("link", []) if l.get("relation") == "next"), None)
        url = rebase(next_link, base_url) if next_link else None
    return encounters


# --------------------------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------------------------

def parse_datetime(value):
    """Parse a FHIR date/dateTime. Partial dates use their first instant, naive times are UTC."""
    if not value:
        return None
    if len(value) == 4:
        value += "-01-01"
    elif len(value) == 7:
        value += "-01"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def local_ref(reference):
    """'Encounter/123', 'http://x/fhir/Encounter/123' or '123' -> '123'."""
    if not reference:
        return None
    return reference.rstrip("/").split("/")[-1]


def class_codes(resource):
    """R5 class is a list of CodeableConcepts; R4 has a single Coding. Accept both."""
    raw = resource.get("class")
    concepts = raw if isinstance(raw, list) else ([{"coding": [raw]}] if raw else [])
    codes = []
    for concept in concepts:
        for coding in concept.get("coding", []):
            if coding.get("code") and coding.get("system", ACT_CODE_SYSTEM) == ACT_CODE_SYSTEM:
                codes.append(coding["code"])
    return sorted(set(codes))


def admit_source(resource):
    """Return 'code' for the standard admit-source system, 'system|code' otherwise, or None."""
    concept = (resource.get("admission") or resource.get("hospitalization") or {}).get("admitSource") or {}
    for coding in concept.get("coding", []):
        if coding.get("code"):
            system = coding.get("system")
            return coding["code"] if system == ADMIT_SOURCE_SYSTEM else f"{system}|{coding['code']}"
    if concept.get("text"):
        return f"text: {concept['text']}"
    return None


def simplify(resource):
    period = resource.get("actualPeriod") or resource.get("period") or {}
    codes = class_codes(resource)
    return {
        "id": resource.get("id"),
        "patient": local_ref((resource.get("subject") or {}).get("reference")),
        "classes": codes,
        "class_label": "+".join(codes) if codes else "(no class)",
        "start": parse_datetime(period.get("start")),
        "end": parse_datetime(period.get("end")),
        "admit_source": admit_source(resource),
    }


# --------------------------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------------------------

def gap_hours(emer, imp):
    """Hours from the end of the ED visit (its start when it has no end) to the IMP start."""
    emer_end = emer["end"] or emer["start"]
    return (imp["start"] - emer_end).total_seconds() / 3600


def gap_bucket(hours):
    if hours < 0:
        return GAP_BUCKETS[0][0]
    for label, bound in GAP_BUCKETS[1:]:
        if hours <= bound:
            return label
    return GAP_BUCKETS[-1][0]


def analyse(encounters, windows, ed_admit_sources):
    emers = [e for e in encounters if EMER in e["classes"]]
    imps = [e for e in encounters if IMP in e["classes"]]

    emers_by_patient = defaultdict(list)
    for e in emers:
        if e["start"]:
            emers_by_patient[e["patient"]].append(e)

    result = {"windows": {}, "admit_ed": 0, "gaps": Counter(), "imp_no_start": []}
    candidates_imps = []
    for imp in imps:
        if imp["start"] is None:
            result["imp_no_start"].append(imp["id"])
            continue
        candidates_imps.append(imp)

        by_admit = imp["admit_source"] in ed_admit_sources
        result["admit_ed"] += by_admit

        preceding = [e for e in emers_by_patient.get(imp["patient"], []) if e["start"] <= imp["start"]]
        gaps = sorted((gap_hours(e, imp), e["id"]) for e in preceding)
        nearest = min(gaps, key=lambda g: abs(g[0]), default=None)
        result["gaps"][gap_bucket(nearest[0]) if nearest else "no earlier EMER for the patient"] += 1
        imp["_gaps"], imp["_by_admit"] = gaps, by_admit

    for window in windows:
        imp_category = Counter()
        emer_link = {}  # EMER id -> how it is linked
        emer_link_count = Counter()
        ambiguous = 0
        for imp in candidates_imps:
            in_window = [(g, eid) for g, eid in imp["_gaps"] if g <= window]
            admit = " (admission source = ED)" if imp["_by_admit"] else " (no ED admission source)"
            if in_window:
                category = f"ED + IMP: EMER ended <= {window} h before{admit}"
                if len(in_window) > 1:
                    ambiguous += 1
                closest = min(in_window, key=lambda g: abs(g[0]))[1]
                emer_link[closest] = f"linked to an IMP (EMER ended <= {window} h before it)"
                emer_link_count[closest] += 1
            elif imp["_by_admit"]:
                category = "IMP from ED (admission source), no EMER in the window"
            else:
                category = "IMP with no ED evidence"
            imp_category[category] += 1

        emer_category = Counter()
        for e in emers:
            category = emer_link.get(e["id"], "ED only (not linked to any IMP)")
            emer_category[category] += 1

        result["windows"][window] = {
            "imp": imp_category,
            "emer": emer_category,
            "ambiguous": ambiguous,
            "emer_multi": sum(1 for n in emer_link_count.values() if n > 1),
        }
    return result


# --------------------------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------------------------

def pct(n, total):
    return f"{100 * n / total:.1f}%" if total else "-"


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def count_table(counter, total, label, sort_by_count=True):
    items = sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0]))) if sort_by_count else sorted(counter.items())
    return table([label, "Count", "Share"], [[key, n, pct(n, total)] for key, n in items])


def render(encounters, analysis, args, windows):
    total = len(encounters)
    out = [
        "# UC2 encounter analysis",
        "",
        f"- Server: `{args.base_url}`",
        f"- Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"- Encounters: **{total}**, patients: **{len({e['patient'] for e in encounters})}**",
        f"- ED admission source codes: {', '.join(f'`{c}`' for c in args.ed_admit_sources)}",
        "- All encounters on the server are counted; the heart-failure criterion is not applied.",
        "",
        "## 1. Overview",
        "",
        "### Encounters by class",
        "",
    ]
    by_class = Counter(e["class_label"] for e in encounters)
    patients_by_class = defaultdict(set)
    for e in encounters:
        patients_by_class[e["class_label"]].add(e["patient"])
    out.append(table(["Class", "Encounters", "Share", "Patients"],
                     [[c, n, pct(n, total), len(patients_by_class[c])]
                      for c, n in sorted(by_class.items(), key=lambda kv: -kv[1])]))

    out += ["", "### Encounters by admission source", ""]
    out.append(count_table(Counter(e["admit_source"] or "(none)" for e in encounters), total, "Admission source"))

    out += ["", "### Admission source per class", ""]
    classes = [c for c, _ in by_class.most_common()]
    sources = sorted({e["admit_source"] or "(none)" for e in encounters})
    cross = Counter((e["class_label"], e["admit_source"] or "(none)") for e in encounters)
    out.append(table(["Admission source"] + classes,
                     [[s] + [cross[(c, s)] for c in classes] for s in sources]))

    out += ["", "### Missing dates", ""]
    out.append(table(["Class", "Encounters", "No start", "No end"],
                     [[c, by_class[c],
                       sum(1 for e in encounters if e["class_label"] == c and not e["start"]),
                       sum(1 for e in encounters if e["class_label"] == c and not e["end"])]
                      for c in classes]))

    emers = sum(1 for e in encounters if EMER in e["classes"])
    imps = sum(1 for e in encounters if IMP in e["classes"])
    considered = imps - len(analysis["imp_no_start"])
    out += [
        "",
        "## 2. EMER and IMP linkage",
        "",
        f"- EMER encounters: **{emers}**; IMP encounters: **{imps}**.",
        f"- IMP without a start date, left out below: **{len(analysis['imp_no_start'])}**.",
        f"- IMP analysed: **{considered}**, of which **{analysis['admit_ed']}** "
        f"({pct(analysis['admit_ed'], considered)}) have an ED admission source.",
        "",
        "An IMP is linked to an EMER encounter of the same patient that started before the IMP and "
        "ended at most N hours before the IMP start (an EMER without an end date uses its start). "
        "If several match, the closest is used. An IMP without such an EMER counts as coming from "
        "the ED only when its admission source says so.",
    ]
    out += ["", "### Time from the closest earlier EMER to the IMP start", ""]
    order = [label for label, _ in GAP_BUCKETS] + ["no earlier EMER for the patient"]
    out.append(table(["Gap", "IMP", "Share"],
                     [[g, analysis["gaps"][g], pct(analysis["gaps"][g], considered)] for g in order]))

    for window in windows:
        w = analysis["windows"][window]
        ed_only = w["emer"]["ED only (not linked to any IMP)"]
        ed_imp = sum(n for k, n in w["imp"].items() if k.startswith("ED + IMP"))
        imp_from_ed = w["imp"]["IMP from ED (admission source), no EMER in the window"]
        out += [
            "",
            f"### Window: {window} hours",
            "",
            "Proposed UC2 cases:",
            "",
            table(["Case", "Count"],
                  [[f"1. ED only: EMER not linked to any IMP, i.e. no IMP starts within {window} h "
                    "after it ends, or that IMP is linked to a closer EMER (counted as EMER rows)", ed_only],
                   [f"2. ED + IMP: IMP that starts within {window} h after an EMER of the same "
                    "patient ends (counted once, as the IMP row; that EMER is not counted in case 1)",
                    ed_imp],
                   [f"3. IMP from ED: IMP with admission source = ED but no EMER ending within "
                    f"{window} h before it (counted as IMP rows)", imp_from_ed],
                   ["**Total UC2 rows before the HF criterion**", f"**{ed_only + ed_imp + imp_from_ed}**"],
                   ["Not in UC2: IMP with no ED evidence", w["imp"]["IMP with no ED evidence"]]]),
            "",
            "IMP encounters:",
            "",
            count_table(w["imp"], considered, "Category", sort_by_count=False),
            "",
            "EMER encounters:",
            "",
            count_table(w["emer"], emers, "Category", sort_by_count=False),
            "",
            f"- IMP with more than one candidate EMER in the window: **{w['ambiguous']}**",
            f"- EMER linked to more than one IMP: **{w['emer_multi']}**",
        ]
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://localhost:8080/fhir", help="FHIR base URL")
    parser.add_argument("--output", default="uc2-encounter-analysis.md", help="Markdown report path")
    parser.add_argument("--windows", default="24,48", help="time windows in hours, comma separated")
    parser.add_argument("--ed-admit-sources", default="emd",
                        help="admission source codes meaning 'from the ED', comma separated "
                             "(use system|code for non-standard systems)")
    parser.add_argument("--page-size", type=int, default=500)
    parser.add_argument("--token", help="bearer token, if the server needs one")
    parser.add_argument("--timeout", type=int, default=120, help="HTTP timeout in seconds")
    args = parser.parse_args()
    args.ed_admit_sources = [s.strip() for s in args.ed_admit_sources.split(",") if s.strip()]
    windows = sorted({int(w) for w in args.windows.split(",") if w.strip()})

    print(f"Reading Encounters from {args.base_url}", file=sys.stderr)
    encounters = [simplify(r) for r in fetch_encounters(args.base_url, args.page_size, args.token, args.timeout)]
    analysis = analyse(encounters, windows, set(args.ed_admit_sources))
    report = render(encounters, analysis, args, windows)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"Report written to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
