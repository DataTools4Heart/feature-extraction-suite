# UC2 encounter analysis

- Server: `http://localhost:6080/fhir`
- Generated: 2026-12-04 11:51 UTC
- Encounters: **17071**, patients: **1120**
- ED admission source codes: `emd`
- All encounters on the server are counted; the heart-failure criterion is not applied.

## 1. Overview

### Encounters by class

| Class | Encounters | Share | Patients |
|---|---|---|---|
| AMB | 13140 | 77.0% | 1029 |
| IMP | 3850 | 22.6% | 1089 |
| EMER | 81 | 0.5% | 75 |

### Encounters by admission source

| Admission source | Count | Share |
|---|---|---|
| (none) | 14471 | 84.8% |
| emd | 2600 | 15.2% |

### Admission source per class

| Admission source | AMB | IMP | EMER |
|---|---|---|---|
| (none) | 13140 | 1250 | 81 |
| emd | 0 | 2600 | 0 |

### Missing dates

| Class | Encounters | No start | No end |
|---|---|---|---|
| AMB | 13140 | 0 | 0 |
| IMP | 3850 | 0 | 0 |
| EMER | 81 | 0 | 0 |

## 2. EMER and IMP linkage

- EMER encounters: **81**; IMP encounters: **3850**.
- IMP without a start date, left out below: **0**.
- IMP analysed: **3850**, of which **2600** (67.5%) have an ED admission source.

An IMP is linked to an EMER encounter of the same patient that started before the IMP and ended at most N hours before the IMP start (an EMER without an end date uses its start). If several match, the closest is used. An IMP without such an EMER counts as coming from the ED only when its admission source says so.

### Time from the closest earlier EMER to the IMP start

| Gap | IMP | Share |
|---|---|---|
| ED still open at IMP start (overlap) | 0 | 0.0% |
| 0-6 h | 5 | 0.1% |
| 6-12 h | 0 | 0.0% |
| 12-24 h | 0 | 0.0% |
| 24-48 h | 1 | 0.0% |
| 48 h - 7 days | 3 | 0.1% |
| more than 7 days | 239 | 6.2% |
| no earlier EMER for the patient | 3602 | 93.6% |

### Window: 24 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 24 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 76 |
| 2. ED + IMP: IMP that starts within 24 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 5 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 24 h before it (counted as IMP rows) | 2596 |
| **Total UC2 rows before the HF criterion** | **2677** |
| Not in UC2: IMP with no ED evidence | 1249 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| ED + IMP: EMER ended <= 24 h before (admission source = ED) | 4 | 0.1% |
| ED + IMP: EMER ended <= 24 h before (no ED admission source) | 1 | 0.0% |
| IMP from ED (admission source), no EMER in the window | 2596 | 67.4% |
| IMP with no ED evidence | 1249 | 32.4% |

EMER encounters:

| Category | Count | Share |
|---|---|---|
| ED only (not linked to any IMP) | 76 | 93.8% |
| linked to an IMP (EMER ended <= 24 h before it) | 5 | 6.2% |

- IMP with more than one candidate EMER in the window: **0**
- EMER linked to more than one IMP: **0**

### Window: 48 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 48 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 75 |
| 2. ED + IMP: IMP that starts within 48 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 6 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 48 h before it (counted as IMP rows) | 2596 |
| **Total UC2 rows before the HF criterion** | **2677** |
| Not in UC2: IMP with no ED evidence | 1248 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| ED + IMP: EMER ended <= 48 h before (admission source = ED) | 4 | 0.1% |
| ED + IMP: EMER ended <= 48 h before (no ED admission source) | 2 | 0.1% |
| IMP from ED (admission source), no EMER in the window | 2596 | 67.4% |
| IMP with no ED evidence | 1248 | 32.4% |

EMER encounters:

| Category | Count | Share |
|---|---|---|
| ED only (not linked to any IMP) | 75 | 92.6% |
| linked to an IMP (EMER ended <= 48 h before it) | 6 | 7.4% |

- IMP with more than one candidate EMER in the window: **0**
- EMER linked to more than one IMP: **0**
