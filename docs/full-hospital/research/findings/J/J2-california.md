# J2 — California: what was found (phase H65)

14 December 2026. Result: `standards/us-california/`, which `extends: us-national` (assumption z):
12 who-arrives figures (the month pattern), 2 what-happens figures (occupancy, replacing the
national ones of the same id), and 12 `fills`, all `use: parent`. No `inputs.yaml`: the one
sourced California hospital setting that maps onto an address already has California's value in
the base packages. California's public data are thin for this purpose (assumption g); this is
what could be built.

## Sources opened

- **HCAI Hospital Utilization Trends by Demographic, 2020-2024** (California Health and Human
  Services Open Data Portal, CKAN datastore). Monthly encounter counts by setting and age group,
  statewide and by facility. Its data dictionary defines the fields but not whether ED encounters
  include admitted visits; **California's Patient Data Reporting Manual (Introduction)** settles it:
  a hospital does not report an Emergency Care Data Record when the encounter ends in admission to
  the same hospital (22 CCR §97213). So HCAI's "Emergency Department" counts are visits **not**
  admitted. (HCAI's separate "Encounters by Facility" product adds admissions through the ED; the
  Utilization Trends dataset does not say it does, which is the one residual doubt.)
- **HCAI Patient Characteristics by County and Facility**: in 2023, 14% of patients seen in
  California EDs were admitted; patients 65 and over were 49% of those admitted and 19% of those
  not. All ages, one number, no spread.
- **NHSN Hospital Respiratory Data**, jurisdiction CA (as J1).
- **CMS Timely and Effective Care - State**, CA rows: OP-18a 180, OP-18b 174, OP-18c 260, OP-18d
  389 minutes (2025); OP-18b by volume: low 143, medium 157, high 191, very high 201; OP-22 2%
  (2024); OP-23 73%; SEP-1 71%.
- **California Code of Regulations, Title 22, §70217** (Legal Information Institute's copy of the
  text in force; LII's other page for the section shows only the 2004-2005 emergency amendments,
  repealed).

## Who arrives: the month pattern

Statewide ED encounters aged 19 to 39, 40 to 59 and 60+ (the source's youngest group, 0 to 18,
includes 18-year-olds), summed by month: 9.53 million in 2022, 10.02 million in 2023, 10.56
million in 2024. Share of each year's visits in each month, figure = mean of 2023 and 2024, band =
lowest to highest of 2022-2024:

| Month | 2022 | 2023 | 2024 | Figure | Band |
|---|---|---|---|---|---|
| Jan | 8.36 | 8.01 | 8.28 | 8.15 | 8.01-8.36 |
| Feb | 6.96 | 7.43 | 7.60 | 7.51 | 6.96-7.60 |
| Mar | 8.09 | 8.28 | 8.24 | 8.26 | 8.09-8.28 |
| Apr | 8.01 | 8.17 | 8.20 | 8.19 | 8.01-8.20 |
| May | 8.69 | 8.58 | 8.62 | 8.60 | 8.58-8.69 |
| Jun | 8.60 | 8.29 | 8.37 | 8.33 | 8.29-8.60 |
| Jul | 8.91 | 8.77 | 8.82 | 8.79 | 8.77-8.91 |
| Aug | 8.79 | 8.86 | 8.66 | 8.76 | 8.66-8.86 |
| Sep | 8.38 | 8.39 | 8.24 | 8.32 | 8.24-8.39 |
| Oct | 8.44 | 8.47 | 8.38 | 8.42 | 8.38-8.47 |
| Nov | 8.39 | 8.19 | 7.95 | 8.07 | 7.95-8.39 |
| Dec | 8.39 | 8.57 | 8.65 | 8.61 | 8.39-8.65 |

2020 and 2021 were left out (the pandemic's collapse and rebound). For adults in California the
year is mild: busiest in summer and December, February the lowest (fewer days). The simulator's
month curve is flat and Assumed, so the population stage may move it. The bands are narrow (three
years of a state's counts); a generated year of 40,000 arrivals has a sampling error near 0.14
points a month, so a figure inside its band is not always reachable by chance alone — an ordinary
partly fitted result under rule 17.

## What happens: occupancy

NHSN, jurisdiction CA, 52 weeks ending 6 December 2025 to 28 November 2026 (80.2-96.8% of
hospitals reporting): adult non-critical-care beds **78.9%** (weekly range 73.9-81.8%; 10th-90th
**75.5-80.9%**), adult critical-care beds **72.8%** (69.5-76.7%; **70.4-75.4%**). California's
wards run about three points fuller than the nation's; its critical care the same.

## Not usable, and why

| Figure | Why not | What would make it usable |
|---|---|---|
| OP-18a-d and OP-22 for CA | All ages; values built from hospital-level medians | An adult, patient-level median (HCAI's ED data carry no times) |
| HCAI 14% of ED patients admitted (2023) | All ages; no spread | An adult cut; it is consistent with the national adult 13.1%, which stands in |
| HCAI ED visits a facility (Encounters by Facility) | All ages, and a rate depends on the hospital's size | Adult visits per licensed bed for 150-250-bed hospitals, from HCAI's facility files joined to licensed beds (not attempted) |
| OP-23 (73%), SEP-1 (71%) | Conditions and processes the simulator does not model | — |
| Triage mix, reasons for visit, critical-care share, no-shows, critical-care stay | No California source | `fills: parent`, with reasons in `standard.yaml` |

## Hospital inputs that differ

Title 22 §70217(a), licensed nurse-to-patient ratios "at all times": critical care 1:2, step-down
1:3, telemetry 1:4, medical/surgical 1:5 (from 1 January 2005), emergency department 1:4 while
patients are treated (critical-care patients 1:2, critical trauma 1:1; at least two licensed
nurses whenever a patient is present, one a registered nurse at triage), post-anaesthesia recovery
1:2, operating room one circulating registered nurse per occupied room; relief for breaks by
competent charge nurses and managers; no averaging across shifts or units.

- `hospital/ward-nurse-limit/value` = 5 and `hospital/critical-care-nurse-limit/value` = 2 in the
  base packages already (register rows `nurse_patient_ratio_icu`, `inpatient_nurse_staffing`,
  High/Medium, citing §70217). A California input would equal them; none is written.
  **Consequence for the national standard:** the "national" hospital is staffed to California's
  law, the only state with codified ratios. No national ratio exists to replace it; a national
  calibration cannot move these (High confidence, fixed). Worth Sam's attention at the review.
- **Emergency department 1:4** and **recovery 1:2** do not map onto one address: the simulator
  holds nurse counts by shift (ED 8 by day, 5 by night, for 24 bays; recovery 4 by day), not a
  per-nurse patient limit in those units. With every bay full, 1:4 needs 6 ED nurses at night.
  Described in `standards/us-california/README.md`; **proposed for `CHANGES_NEEDED.md`**: an
  emergency-department (and recovery) nurse patient limit like the wards' `ward-nurse-limit`, so a
  region's ratio is a setting and a breach is countable.
- **Meal and rest breaks.** California labour law on meal and rest periods may give a regional
  limit for the `break_missed` guard; no source for it was **opened** in H65 (the register's
  `nurse_break_pattern` row cites California DIR guidance from an earlier session), so nothing is
  written. Wanted.

## Wanted for California

- HCAI's ED and inpatient patient-level data (limited-access request files) — adult triage-like
  acuity is not in them, but admission share, critical-care share and length of stay by age are.
- HCAI facility utilization files joined to licensed beds — adult ED visits per bed for hospitals
  like this one.
- California DIR guidance on meal and rest periods for hospital staff — the break guard.
