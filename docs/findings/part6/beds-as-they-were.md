# H118: beds as they were, five checks by running

Run 30 December 2026 on a clean export of 0.12.1 (`97a85b6`): `hospital-week-wards` and
`hospital-week-wards-demonstration`, fourteen days' warm-up, one week, seeds 1 to 5, nothing attached.
Scripts: `scripts/beds_week.py`, `beds_flow.py`, `beds_icu_and_record.py`. The mean of five seeds, and
each seed in brackets. Not clinically reviewed.

## 1. How full, where, and how long a bed is waited for

| | Calibrated | Demonstration |
|---|---|---|
| Ward beds held | **69%** (56, 77, 75, 73, 65) | 69% (55, 75, 76, 75, 66) |
| … medical wards, each | 65–66% | 65–67% |
| … surgical ward | 80% | 79% |
| … by hour | 67% at midnight, 72% at noon | the same |
| Intensive care held | 63% (56, 76, 96, 50, 40) | 86% (99, 99, 98, 66, 69) |
| Hours in which no bed was ready: medical wards | **none** | none |
| … surgical ward | 9% | 7% |
| … intensive care | 16%, nearly all in seed 3 | 54%, in seeds 1 to 3 |
| Beds closed for want of a nurse | none | none |
| Placed on the wrong ward | 0.26 a day, 1.7% of placements | 0.31 a day, 2.1% |

| The wait, median (hours) | Calibrated | Demonstration | Did the judge count it? |
|---|---|---|---|
| Emergency department to a ward | 0.34; 1.1% over 4 h | 0.34; 1.4% | yes |
| Recovery to a ward | 0 | 0 | yes |
| Emergency department to intensive care | 0.3 to 0.5, and **32 in seed 3** | 21 (17, 45, 44, 0.3, 0.5) | no (`ward-bed-wait` counts ward beds) |
| Home to a ward | 0.02 | 0.02 | **no** |
| Intensive care to a ward | 0.21 | 0.20 | **no** |
| A ward to intensive care | 0.17, and 16 in seed 3 | 3.9 (2.8, 11, 5.8, 0.2, 0.2) | **no** |

The 0.34 hours is the coordinator's own work. **Nobody waits for a ward bed because there is none; people wait
for an intensive-care bed, in the weeks when that unit is full.**

## 2. Why 69%

| | Here | The register |
|---|---|---|
| Come to a ward from the emergency department, a day | 14.7 | 14.7: 110 arrivals a day × 13.4% admitted |
| … from home; after an operation | 4.5; 2.4 | 4.4 set |
| Stay, mean days, by way of the emergency department | 4.8 | 5.2 (4.6 to 5.9 by age), from arrival |
| … the rest | 4.2 to 4.7 | about 4.0 (assumed) |

Neither is short. **The hospital has fewer patients than its 172 ward beds are for**, and the number of arrivals is a
sizing assumption (`ed_arrivals_per_day`, 110, range 80 to 140), so that is what may be moved.

## 3. The same week with more patients

`ed-arrivals-per-day` and `direct-admissions-per-day` raised together by overrides.

| | As shipped | +12% | +30% |
|---|---|---|---|
| Ward beds held | 69% | **75%** (67, 81, 76, 79, 71) | **89%** (89, 90, 89, 93, 84) |
| Hours in which a medical ward had no bed ready, each | none | none | 12 to 17% |
| … surgical ward | 9% | 11% | 41% |
| Intensive care held; hours with no bed ready | 63%; 16% | 75%; 28% | 88%; 67% |
| Emergency department to a ward: median; over 4 h | 0.34 h; 1.1% | 0.33 h; 2.3% | 0.38 h; **9.8%** |
| Emergency department to intensive care, median | 0.3 to 0.5 h, 32 in one seed | 0.3 to 0.4 h, 53 in one seed | 33 h (10, 55, 102, 0.5, 0.3) |
| A ward to intensive care, median | 0.17 h, 16 in one seed | 0.1 to 0.2 h, 10 in one seed | 8.9 h (6.7, 13, 17, 8, 0.2) |
| Placed on the wrong ward | 1.7% | 3.0% | 9.1% |

**At the occupancy US hospitals report, waiting for a ward bed does not appear.** It begins somewhere between 75% and 89%, and even at 89% the
usual patient waits no longer: one in ten does. Intensive care jams first.

## 4. Two queues for one intensive-care bed

A patient on a ward asks intensive care itself; one in the emergency department asks the coordinator. A freed bed goes to
**the ward's patient, always**: over the four full weeks (demonstration seeds 1 to 3, calibrated seed 3) 31 beds went to ward
patients, and in 30 of them someone in the emergency department had been waiting, for up to 101 hours; none of the 59 given to the
emergency department went past a ward patient. Nobody decided that: the unit answers its own queue the instant a bed is clean,
and the coordinator has work to do first.

A patient leaving intensive care goes back to the ward bed that was kept for them all the while (about 8 beds at a time). One
who came straight from the emergency department has none, and nobody looks for one: their intensive-care bed is given up, they
set off for the least busy ward, and **wait there for a bed**, on their feet, in no bed at all. With beds to spare the wait is
short: a median of 12 minutes.

## 5. What the record says of a bed

In every one of those weeks, each time a bed's status was written: a patient in it, `O`; **kept for someone who has not come, `O`**; free and
clean, `U`; **free and dirty, `U`**, with the state in an extension only. So a reader could tell neither a bed nobody was in from
one somebody was, nor a bed that could be used from one that could not.

## Where the plan's section 2 was wrong

- §2.2 has the band for intensive care at 71 to 76%. The one US source found for a hospital of this kind
  has 65%, 60 to 76 (`p6c_icu_occupancy`), so the calibrated unit's 63% is where it should be.
- §2.2 expected the wrong-ward rate to rise with occupancy towards the published 20%. It comes from the surgical ward,
  44 beds by itself, and reaches 9% when the wards are 89% full (check 3).
- §2.2's 46 minutes in the emergency department (ten baseline weeks of another system's trial) is not what is measured
  here, 21 minutes from the bed being asked for to its being given; the two need not start and end at the same moments.
