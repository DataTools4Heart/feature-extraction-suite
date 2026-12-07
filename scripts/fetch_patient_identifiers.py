"""
Look up the Patient.identifier values of the patients listed in a cohort sample report, and
write them to a new Markdown report.

Input is the Markdown file written by `scripts/sample_score_cohorts.py`: one "### <use case>"
section per use case, each with a table whose first two columns are "Patient ID" and
"Encounter ID". Sections without a table ("Not available", "No patients ...") are carried over
as such.

For every patient ID the script reads the Patient resource from the FHIR server
(`GET <base>/Patient?_id=<id1>,<id2>,...&_elements=identifier`, in batches) and reports every
`Patient.identifier.value` it has, with its `system` when present. A patient with no identifier
is reported as "(no identifier)", and a patient that is not on the server as "(not found)".

Usage:
    python scripts/fetch_patient_identifiers.py maggic_ehmrg_score_cohort_sample.md \
        [--fhir-base http://localhost:8080/fhir] [--token T] [--output patient_identifiers.md]
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

DEFAULT_FHIR_BASE = "http://localhost:8080/fhir"
BATCH_SIZE = 50
NOT_FOUND = "(not found)"
NO_IDENTIFIER = "(no identifier)"


def parse_sample_report(path):
    """Return [{"label": str, "rows": [(patient_id, encounter_id)], "note": str|None}] in file order."""
    sections = []
    current = None
    header = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("### "):
                current = {"label": line[4:].strip(), "rows": [], "note": None}
                sections.append(current)
                header = None
                continue
            if current is None:
                continue
            if line.startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if header is None:
                    header = cells
                    if not header or header[0] != "Patient ID":
                        raise ValueError(f"Unexpected table header in section '{current['label']}': {line}")
                elif all(re.fullmatch(r":?-+:?", c) for c in cells):
                    continue  # separator row
                else:
                    encounter = cells[1] if len(cells) > 1 and len(header) > 1 and header[1] == "Encounter ID" else ""
                    current["rows"].append((cells[0], encounter))
            elif line.strip() and not current["rows"] and current["note"] is None:
                current["note"] = line.strip()
    return sections


def _rebase(url, fhir_base):
    """Servers in Docker return `next` links with their internal host name: keep path+query, use our base."""
    if not url:
        return None
    parts = urllib.parse.urlsplit(url)
    base = urllib.parse.urlsplit(fhir_base)
    return urllib.parse.urlunsplit((base.scheme, base.netloc, parts.path, parts.query, ""))


def fetch_identifiers(fhir_base, patient_ids, timeout, token=None):
    """Return {patient_id: [(value, system)]} for the patients found on the server."""
    found = {}
    ids = list(dict.fromkeys(patient_ids))
    for i in range(0, len(ids), BATCH_SIZE):
        batch = ids[i:i + BATCH_SIZE]
        query = urllib.parse.urlencode({"_id": ",".join(batch), "_elements": "identifier", "_count": len(batch)})
        url = f"{fhir_base.rstrip('/')}/Patient?{query}"
        while url:
            bundle = _get_json(url, timeout, token)
            for entry in bundle.get("entry", []):
                res = entry.get("resource", {})
                if res.get("resourceType") != "Patient":
                    continue
                found[res["id"]] = [
                    (ident.get("value"), ident.get("system"))
                    for ident in res.get("identifier", [])
                    if ident.get("value")
                ]
            url = _rebase(next((l["url"] for l in bundle.get("link", []) if l.get("relation") == "next"), None),
                          fhir_base)
    return found


def _get_json(url, timeout, token=None):
    headers = {"Accept": "application/fhir+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:500]
        raise SystemExit(f"FHIR request failed ({e.code}) for {url}\n{body}")
    except urllib.error.URLError as e:
        raise SystemExit(f"Cannot reach the FHIR server at {url}: {e.reason}")


def _md(text):
    return (text or "").replace("|", "\\|")


def build_report(input_path, fhir_base, sections, identifiers):
    all_ids = {pid for s in sections for pid, _ in s["rows"]}
    found = sum(1 for pid in all_ids if pid in identifiers)
    with_ident = sum(1 for pid in all_ids if identifiers.get(pid))

    out = [
        "# Patient Identifiers of the Score Cohort Sample",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Input: `{os.path.basename(input_path)}`",
        f"FHIR server: `{fhir_base}`",
        "",
        "## Summary",
        "",
        "| Use case | Patients | Found on server | With identifier |",
        "|---|---|---|---|",
    ]
    for s in sections:
        pids = list(dict.fromkeys(pid for pid, _ in s["rows"]))
        if not pids:
            out.append(f"| {s['label']} | – | – | – |")
            continue
        out.append(f"| {s['label']} | {len(pids)} | {sum(p in identifiers for p in pids)} | "
                   f"{sum(bool(identifiers.get(p)) for p in pids)} |")
    out += [f"| **All use cases (distinct patients)** | **{len(all_ids)}** | **{found}** | **{with_ident}** |", ""]

    out += ["## Patients", ""]
    for s in sections:
        out += [f"### {s['label']}", ""]
        if not s["rows"]:
            out += [s["note"] or "No patients listed.", ""]
            continue
        out += ["| Patient ID | Encounter ID | Identifier value | Identifier system |", "|---|---|---|---|"]
        for pid, enc in s["rows"]:
            if pid not in identifiers:
                values, systems = NOT_FOUND, ""
            elif not identifiers[pid]:
                values, systems = NO_IDENTIFIER, ""
            else:
                values = "<br>".join(_md(v) for v, _ in identifiers[pid])
                systems = "<br>".join(_md(sy) or "–" for _, sy in identifiers[pid])
            out.append(f"| {pid} | {enc or '–'} | {values} | {systems} |")
        out.append("")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", help="Markdown report written by sample_score_cohorts.py")
    parser.add_argument("--fhir-base", default=DEFAULT_FHIR_BASE, help=f"FHIR base URL (default: {DEFAULT_FHIR_BASE})")
    parser.add_argument("-o", "--output", default=None,
                        help="Output Markdown path (default: <input name>_identifiers.md next to the input)")
    parser.add_argument("--token", default=None, help="Bearer token, if the FHIR server requires one")
    parser.add_argument("--timeout", type=float, default=30, help="HTTP timeout in seconds (default: 30)")
    args = parser.parse_args()

    sections = parse_sample_report(args.input)
    if not sections:
        sys.exit(f"No '### <use case>' sections found in {args.input}")
    patient_ids = [pid for s in sections for pid, _ in s["rows"]]
    identifiers = fetch_identifiers(args.fhir_base, patient_ids, args.timeout, args.token) if patient_ids else {}

    output = args.output or os.path.splitext(args.input)[0] + "_identifiers.md"
    with open(output, "w", encoding="utf-8", newline="\n") as f:
        f.write(build_report(args.input, args.fhir_base, sections, identifiers) + "\n")
    print(f"{len(set(patient_ids))} patients, {len(identifiers)} found on the server -> {output}")


if __name__ == "__main__":
    main()
