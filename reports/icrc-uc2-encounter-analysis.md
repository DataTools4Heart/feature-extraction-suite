# UC2 encounter analysis

- Server: `http://localhost:6080/fhir`
- Generated: 2026-12-04 12:52 UTC
- Encounters: **558932**, patients: **43070**
- ED admission source codes: `emd`
- All encounters on the server are counted; the heart-failure criterion is not applied.

## 1. Overview

### Encounters by class

| Class | Encounters | Share | Patients |
|---|---|---|---|
| AMB | 486317 | 87.0% | 42210 |
| IMP | 42487 | 7.6% | 22775 |
| EMER | 30128 | 5.4% | 12986 |

### Encounters by admission source

| Admission source | Count | Share |
|---|---|---|
| (none) | 554265 | 99.2% |
| emd | 4667 | 0.8% |

### Admission source per class

| Admission source | AMB | IMP | EMER |
|---|---|---|---|
| (none) | 486317 | 37820 | 30128 |
| emd | 0 | 4667 | 0 |

### Missing dates

| Class | Encounters | No start | No end |
|---|---|---|---|
| AMB | 486317 | 0 | 0 |
| IMP | 42487 | 0 | 0 |
| EMER | 30128 | 0 | 0 |

## 2. EMER and IMP linkage

- EMER encounters: **30128**; IMP encounters: **42487**.
- IMP without a start date, left out below: **0**.
- IMP analysed: **42487**, of which **4667** (11.0%) have an ED admission source.

An IMP is linked to an EMER encounter of the same patient that started before the IMP and ended at most N hours before the IMP start (an EMER without an end date uses its start). If several match, the closest is used. An IMP without such an EMER counts as coming from the ED only when its admission source says so.

### Time from the closest earlier EMER to the IMP start

| Gap | IMP | Share |
|---|---|---|
| ED still open at IMP start (overlap) | 0 | 0.0% |
| 0-6 h | 5040 | 11.9% |
| 6-12 h | 0 | 0.0% |
| 12-24 h | 245 | 0.6% |
| 24-48 h | 99 | 0.2% |
| 48 h - 7 days | 278 | 0.7% |
| more than 7 days | 6193 | 14.6% |
| no earlier EMER for the patient | 30632 | 72.1% |

### Window: 24 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 24 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 24845 |
| 2. ED + IMP: IMP that starts within 24 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 5285 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 24 h before it (counted as IMP rows) | 3128 |
| **Total UC2 rows before the HF criterion** | **33258** |
| Not in UC2: IMP with no ED evidence | 34074 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| ED + IMP: EMER ended <= 24 h before (admission source = ED) | 1539 | 3.6% |
| ED + IMP: EMER ended <= 24 h before (no ED admission source) | 3746 | 8.8% |
| IMP from ED (admission source), no EMER in the window | 3128 | 7.4% |
| IMP with no ED evidence | 34074 | 80.2% |

EMER encounters:

| Category | Count | Share |
|---|---|---|
| ED only (not linked to any IMP) | 24845 | 82.5% |
| linked to an IMP (EMER ended <= 24 h before it) | 5283 | 17.5% |

- IMP with more than one candidate EMER in the window: **210**
- EMER linked to more than one IMP: **2**

### Window: 48 hours

Proposed UC2 cases:

| Case | Count |
|---|---|
| 1. ED only: EMER not linked to any IMP, i.e. no IMP starts within 48 h after it ends, or that IMP is linked to a closer EMER (counted as EMER rows) | 24747 |
| 2. ED + IMP: IMP that starts within 48 h after an EMER of the same patient ends (counted once, as the IMP row; that EMER is not counted in case 1) | 5384 |
| 3. IMP from ED: IMP with admission source = ED but no EMER ending within 48 h before it (counted as IMP rows) | 3128 |
| **Total UC2 rows before the HF criterion** | **33259** |
| Not in UC2: IMP with no ED evidence | 33975 |

IMP encounters:

| Category | Count | Share |
|---|---|---|
| ED + IMP: EMER ended <= 48 h before (admission source = ED) | 1539 | 3.6% |
| ED + IMP: EMER ended <= 48 h before (no ED admission source) | 3845 | 9.0% |
| IMP from ED (admission source), no EMER in the window | 3128 | 7.4% |
| IMP with no ED evidence | 33975 | 80.0% |

EMER encounters:

| Category | Count | Share |
|---|---|---|
| ED only (not linked to any IMP) | 24747 | 82.1% |
| linked to an IMP (EMER ended <= 48 h before it) | 5381 | 17.9% |

- IMP with more than one candidate EMER in the window: **261**
- EMER linked to more than one IMP: **3**
