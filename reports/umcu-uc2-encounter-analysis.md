# UC2 encounter analysis

- Server: `http://localhost:6080/fhir`
- Generated: 2026-12-04 12:03 UTC
- Encounters: **26080**, patients: **5524**
- ED admission source codes: `emd`
- All encounters on the server are counted; the heart-failure criterion is not applied.

## 1. Overview

### Encounters by class

| Class | Encounters | Share | Patients |
|---|---|---|---|
| IMP | 13164 | 50.5% | 5105 |
| SS | 10557 | 40.5% | 2145 |
| HH | 1931 | 7.4% | 43 |
| EMER | 420 | 1.6% | 335 |
| AMB | 8 | 0.0% | 6 |

### Encounters by admission source

| Admission source | Count | Share |
|---|---|---|
| (none) | 24117 | 92.5% |
| emd | 1562 | 6.0% |
| outp | 166 | 0.6% |
| hosp-trans | 162 | 0.6% |
| other | 64 | 0.2% |
| nursing | 7 | 0.0% |
| psych | 1 | 0.0% |
| rehab | 1 | 0.0% |

### Admission source per class

| Admission source | IMP | SS | HH | EMER | AMB |
|---|---|---|---|---|---|
| (none) | 11507 | 10509 | 1931 | 166 | 4 |
| emd | 1533 | 29 | 0 | 0 | 0 |
| hosp-trans | 101 | 17 | 0 | 40 | 4 |
| nursing | 6 | 1 | 0 | 0 | 0 |
| other | 15 | 1 | 0 | 48 | 0 |
| outp | 0 | 0 | 0 | 166 | 0 |
| psych | 1 | 0 | 0 | 0 | 0 |
| rehab | 1 | 0 | 0 | 0 | 0 |

### Missing dates

| Class | Encounters | No start | No end |
|---|---|---|---|
| IMP | 13164 | 0 | 0 |
| SS | 10557 | 0 | 0 |
| HH | 1931 | 0 | 0 |
| EMER | 420 | 0 | 0 |
| AMB | 8 | 0 | 0 |

## 2. EMER and IMP linkage

- EMER encounters: **420**; IMP encounters: **13164**.
- IMP without a start date, left out below: **0**.
- IMP analysed: **13164**, of which **1533** (11.6%) have an ED admission source.

An IMP is linked to an EMER encounter of the same patient that started before the IMP and ended at most N hours before the IMP start (an EMER without an end date uses its start). If several match, the closest is used. An IMP without such an EMER counts as coming from the ED only when its admission source says so.

### Time from the closest earlier EMER to the IMP start

| Gap | IMP | Share |
|---|---|---|
| ED still open at IMP start (overlap) | 159 | 1.2% |
| 0-6 h | 81 | 0.6% |
| 6-12 h | 1 | 0.0% |
| 12-24 h | 1 | 0.0% |
| 24-48 h | 2 | 0.0% |
| 48 h - 7 days | 10 | 0.1% |
| more than 7 days | 534 | 4.1% |
| no earlier EMER for the patient | 12376 | 94.0% |

### Window: 24 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 24 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 178 |
| 2. ED + IMP: IMP that starts within 24 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 242 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 24 h before it (counted as IMP rows) | 1464 |
| **Total UC2 rows before the HF criterion** | **1884** |
| Not in UC2: IMP with no ED evidence | 11458 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| ED + IMP: EMER ended <= 24 h before (admission source = ED) | 69 | 0.5% |
| ED + IMP: EMER ended <= 24 h before (no ED admission source) | 173 | 1.3% |
| IMP from ED (admission source), no EMER in the window | 1464 | 11.1% |
| IMP with no ED evidence | 11458 | 87.0% |

EMER encounters:

| Category | Count | Share |
|---|---|---|
| ED only (not linked to any IMP) | 178 | 42.4% |
| linked to an IMP (EMER ended <= 24 h before it) | 242 | 57.6% |

- IMP with more than one candidate EMER in the window: **0**
- EMER linked to more than one IMP: **0**

### Window: 48 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 48 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 176 |
| 2. ED + IMP: IMP that starts within 48 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 244 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 48 h before it (counted as IMP rows) | 1462 |
| **Total UC2 rows before the HF criterion** | **1882** |
| Not in UC2: IMP with no ED evidence | 11458 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| ED + IMP: EMER ended <= 48 h before (admission source = ED) | 71 | 0.5% |
| ED + IMP: EMER ended <= 48 h before (no ED admission source) | 173 | 1.3% |
| IMP from ED (admission source), no EMER in the window | 1462 | 11.1% |
| IMP with no ED evidence | 11458 | 87.0% |

EMER encounters:

| Category | Count | Share |
|---|---|---|
| ED only (not linked to any IMP) | 176 | 41.9% |
| linked to an IMP (EMER ended <= 48 h before it) | 244 | 58.1% |

- IMP with more than one candidate EMER in the window: **0**
- EMER linked to more than one IMP: **0**
