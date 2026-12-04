# UC2 encounter analysis

- Server: `http://localhost:6080/fhir`
- Generated: 2026-12-04 12:32 UTC
- Encounters: **10868**, patients: **9011**
- ED admission source codes: `emd`
- All encounters on the server are counted; the heart-failure criterion is not applied.

## 1. Overview

### Encounters by class

| Class | Encounters | Share | Patients |
|---|---|---|---|
| IMP | 10868 | 100.0% | 9011 |

### Encounters by admission source

| Admission source | Count | Share |
|---|---|---|
| emd | 10868 | 100.0% |

### Admission source per class

| Admission source | IMP |
|---|---|
| emd | 10868 |

### Missing dates

| Class | Encounters | No start | No end |
|---|---|---|---|
| IMP | 10868 | 0 | 0 |

## 2. EMER and IMP linkage

- EMER encounters: **0**; IMP encounters: **10868**.
- IMP without a start date, left out below: **0**.
- IMP analysed: **10868**, of which **10868** (100.0%) have an ED admission source.

An IMP is linked to an EMER encounter of the same patient that started before the IMP and ended at most N hours before the IMP start (an EMER without an end date uses its start). If several match, the closest is used. An IMP without such an EMER counts as coming from the ED only when its admission source says so.

### Time from the closest earlier EMER to the IMP start

| Gap | IMP | Share |
|---|---|---|
| ED still open at IMP start (overlap) | 0 | 0.0% |
| 0-6 h | 0 | 0.0% |
| 6-12 h | 0 | 0.0% |
| 12-24 h | 0 | 0.0% |
| 24-48 h | 0 | 0.0% |
| 48 h - 7 days | 0 | 0.0% |
| more than 7 days | 0 | 0.0% |
| no earlier EMER for the patient | 10868 | 100.0% |

### Window: 24 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 24 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 0 |
| 2. ED + IMP: IMP that starts within 24 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 0 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 24 h before it (counted as IMP rows) | 10868 |
| **Total UC2 rows before the HF criterion** | **10868** |
| Not in UC2: IMP with no ED evidence | 0 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| IMP from ED (admission source), no EMER in the window | 10868 | 100.0% |

EMER encounters:

| Category | Count | Share |
|---|---|---|

- IMP with more than one candidate EMER in the window: **0**
- EMER linked to more than one IMP: **0**

### Window: 48 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 48 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 0 |
| 2. ED + IMP: IMP that starts within 48 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 0 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 48 h before it (counted as IMP rows) | 10868 |
| **Total UC2 rows before the HF criterion** | **10868** |
| Not in UC2: IMP with no ED evidence | 0 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| IMP from ED (admission source), no EMER in the window | 10868 | 100.0% |

EMER encounters:

| Category | Count | Share |
|---|---|---|

- IMP with more than one candidate EMER in the window: **0**
- EMER linked to more than one IMP: **0**
