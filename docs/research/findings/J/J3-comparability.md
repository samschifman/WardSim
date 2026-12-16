# J3 — The comparability table (phase H65)

14 December 2026. Every figure considered for the standards, against what the simulator (the
conditions hospital, adults only) can produce, field by field (rule 8). A figure is **usable** only
if its cohort, clock (named points), statistic, handling of patients still in care, unit and
population can all be stated in the simulator's terms; otherwise it is **not usable**, stays out of
`standard.yaml`, and the last column says what would make it usable.

**The simulator's side.** Named points (`content/vocabulary/points.yaml`): arrived, triaged,
roomed, first-seen, decision, departed, left-unseen, admitted-to-ward, left-ward,
admitted-to-critical-care, left-critical-care, bed-requested, bed-found, imaging-done,
imaging-reported, specimen-received, result-ready, checked-in-for-surgery, in-theatre,
out-of-theatre, left-recovery, clinic-arrived, seen-in-clinic, left-clinic, declared-ready; and,
in the contract as it stands at H65's end, `booked-start`, `later:<a>|<b>`, `event:<name>`, a
duration threshold (`at_most`/`at_least`), `day-share` and `booking_status`. Needs: triage-level
1-5, disposition (home, admit, critical-care, transfer), needs-lab, needs-imaging (none, xray,
ct), presenting-complaint, condition. Sources: emergency-arrivals, direct-admissions,
elective-surgery (booked), clinic (booked). Places: bed, icu-bed, treatment-bay, operating-room.
**Not in the simulator:** mode of arrival, an order time (imaging or laboratory), leaving the
hospital as a whole, observation stays, step-down beds, children.

**Population convention** (`standards/README.md`): "adults" covers a source's 15+, 18+ or 19+
cut, because the simulator's adults were drawn from NHAMCS's 15+ rows. "All ages" is never
adults.

Sources marked † were opened in H65 (`sources.csv`); ‡ were not opened in H65 (register text or a
search summary only) and are listed for completeness, never used.

## A. Who arrives

| # | Figure | Source | Cohort / population | Statistic | Simulator | Differs in | Verdict | What would make it usable |
|---|---|---|---|---|---|---|---|---|
| A1 | Triage level 1-5 of triaged: 1.74 / 17.06 / 53.46 / 25.45 / 2.29% | NHAMCS 2022 T6 † | ED visits 15+, triaged | share | need triage-level over emergency-arrivals | Untriaged 33.8% set aside (assumed alike) | **Usable** (`ed-triage-level-1..5`) | — |
| A2 | Reason: abdominal pain 9.02%, chest pain 6.29%, shortness of breath 4.14% | NHAMCS 2022 T9 † | ED visits 15+ | share | need presenting-complaint | — | **Usable** (`ed-reason-*`) | — |
| A3 | Other reasons (headache, fever, cough, vomiting, back, unspecified pain, psychological) | NHAMCS 2022 T9 † | all ages only (not in every adult list) | share | presenting-complaint | Population | Not usable | Adult shares from the public-use file |
| A4 | Admitted to the same hospital 13.06% | NHAMCS 2022 T24 † | ED visits 15+ | share | need disposition admit or critical-care | — | **Usable** (`ed-admitted-share`) | — |
| A5 | Of admitted, to critical care 17.9% (bounded 17.4-18.4%) | NHAMCS 2022 T23 † | admissions, all ages, bounded for adults | share | need disposition critical-care among admit or critical-care | Population bounded, not exact | **Usable** (`ed-admitted-to-critical-care-share`), wide band | Adult cut from the public-use file |
| A6 | Admitted to an operating room 1.0% of visits | NHAMCS 2022 T23 † | all ages; disposition straight to theatre | share | in-theatre for emergency-arrivals | Population; route (the simulator's emergency operations follow a ward admission) | Not usable | Adult share of ED visits with an operation during the stay |
| A7 | Arrived by ambulance 19.5% (15+) | NHAMCS 2022 T4 † | ED visits 15+ | share | — | The simulator has no mode of arrival | Not usable | A mode-of-arrival need |
| A8 | Arrived outside business hours 56.3% | NHAMCS 2022 T3 † | all ages | share | arrived@hour | Population | Not usable | Adult cut (public-use file) |
| A9 | Arrivals by hour and by weekday | register (NHAMCS PUF) ‡ | adults 18+ | share | arrived@hour / weekday | Not opened in H65 | Not usable | The public-use file, downloaded and recomputed |
| A10 | Arrivals by month, national | none found | — | — | arrived@month | — | — | HCUPnet NEDS (wanted) |
| A11 | Arrivals by month, California (12 figures) | HCAI Utilization Trends † | ED visits 19+, **not admitted** | share of a year | arrived@month over emergency-arrivals not passing bed-requested | — | **Usable** (us-california `ed-arrivals-month-*`) | — |
| A12 | ED visits a day for a 200-bed hospital | AHA ‡ (paywalled) | — | rate | ed arrivals per_day | Not opened | Not usable | AHA Hospital Statistics |
| A13 | Share of stays admitted through the ED / direct admissions | HCUP SB ‡ | all ages | share | sources | Not opened; and the share depends on booked volume, which the hospital fills (§4.3) | Not usable | An adult direct-admissions-per-bed figure |
| A14 | Booked in-person outpatient visits not attended 4.55% | Amagai 2024 † | adults, one network | share | booking_status not_attended, service outpatient-visit | One network, not national | **Usable** (`clinic-not-attended-share`), wide band | A national figure (MGMA, wanted) |
| A15 | Observation stays 2.5% of visits | NHAMCS 2022 T23 † | all ages | share | — | No observation unit | Not usable | — |
| A16 | Tests: any blood test 47.5%, X-ray 36.7%, CT 23.4% | NHAMCS 2022 T17 † | all ages; a visit may have both X-ray and CT | share | needs-lab, needs-imaging | Population; the simulator gives one imaging kind per patient | Not usable | Adult cut, with "CT, else X-ray, else none" computed from the public-use file |
| A17 | ED admitted share, California 14% (2023) | HCAI visualization † | all ages | share | — | Population; no spread | Not usable (national stands in) | Adult cut |

## B. What happens

| # | Figure | Source | Cohort / population | Clock | Statistic | Still in care | Simulator (judge measure, H66) | Differs in | Verdict | What would make it usable |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 | Wait to see physician/APRN/PA: median 16.0, mean 38.1 min | NHAMCS 2022 T3 † | all ED visits, all ages; 11% blank | arrival to first clinician | median | n/a (completed) | arrived to first-seen, median | Population | Not usable | Adult median from the public-use file |
| B2 | Time in the ED, in bands | NHAMCS 2022 T3 † | all ages | arrival to departure | distribution only | — | arrived to departed | Population; no median | Not usable | Public-use file |
| B3 | OP-18b 162 min (2025) | CMS national † | all ED patients discharged, no age limit (spec v10.0 †); excludes psychiatric and transfers | arrival to departure | national value of hospital medians | excluded | ed-los-discharged-median | Population; statistic (of hospitals, not of patients); cohort excludes psychiatric | Not usable | An adult, patient-level median |
| B4 | OP-18a 168, 18c 257, 18d 287; 18b by volume 123/165/203/200 | CMS national † | as B3 | as B3 | as B3 | — | — | as B3 | Not usable | as B3 |
| B5 | OP-18b California 174; by volume 143/157/191/201 | CMS state † | as B3 | as B3 | as B3 | — | — | as B3 | Not usable | as B3 |
| B6 | ED stay sent home median 183, admitted 357 min | register (NHAMCS PUF, adults) ‡ | adults | arrival to departure | median | excluded | ed-los-*-median | Not opened in H65 | Not usable | Recompute from the downloaded file |
| B7 | Left without being seen 1.9% (NHAMCS), 2% (OP-22, 2024) | NHAMCS T23 †, CMS † | all ages | — | share | — | ed-left-unseen-share | Population; OP-22 is hospital-reported counts | Not usable | Adult cut |
| B8 | Boarding: hospital-month medians 2.00 h (Jan 2020), 3.42 h (Dec 2021); 6.58 h above 85% occupancy | Janke 2022 † | hospitals in Epic's benchmark; ages not reported | admission order to ED departure | median of hospital-months | — | ed-boarding-median (decision to departed) | Statistic (of hospital-months); population; start (order vs decision — close) | Not usable | A patient-level adult median |
| B9 | ED-level median stay admitted 289, discharged 147 min (2018) | Canellas 2023 (EDBA) † | general and adult-only EDs | not defined | ED-level | — | ed-los-*-median | Clock undefined; statistic; population | Not usable | — |
| B10 | 75.9% of EDs boarded admitted patients 2 h or more | NHAMCS 2022 T26 † | EDs | — | share of EDs | — | — | Unit of analysis (EDs) | Not usable | — |
| B11 | Adult non-critical-care beds occupied 76.0% (CA 78.9%) | NHSN weekly † | adult inpatient beds minus adult ICU beds; Wednesdays | — | level (ratio of sums, mean over weeks) | n/a | ward-occupancy (level, bed) | Wednesday snapshots vs continuous; observation and psychiatric beds included | **Usable** (`ward-occupancy`) | — |
| B12 | Adult critical-care beds occupied 72.9% (CA 72.8%) | NHSN weekly † | adult ICU beds | — | level | n/a | icu-occupancy (level, icu-bed) | Wednesday snapshots | **Usable** (`critical-care-occupancy`) | — |
| B13 | Staffed beds occupied 75.3% | Leuchter 2025 ‡ | all staffed beds, all ages | — | level | — | — | Not opened; place set and population | Not usable | Superseded by B11/B12 |
| B14 | Critical-care unit stay median 1.57 days (IQR 0.82-2.97) | eICU-CRD † | ICU unit stays, adult unit types | unit admission to unit discharge | median | completed only | admitted-to-critical-care to left-critical-care, median (the judge has a mean so far) | — (the judge needs a median measure) | **Usable** (`critical-care-stay`) | — |
| B15 | Hospital stay of ED admissions: mean 5.9 days (all ages), 6.04 (15+, weighted) | NHAMCS 2022 T24 † | admitted via ED | admission to hospital discharge, whole days | mean | completed | ward-stay-mean (admitted-to-ward to left-ward, elapsed days) | Clock (hospital stay, not ward stay; no point for leaving the hospital); counted in whole days | Not usable | A hospital-exit point and a day-count measure, or a published ward-stay figure |
| B16 | Hospital stay of ICU patients median 5.49 days | eICU-CRD † | ICU patients | hospital admission to discharge | median | completed | — | Cohort and clock | Not usable | as B15 |
| B17 | Laboratory turnaround (STAT troponin 60 min; Canadian ED 2004) | register ‡ | various | order or collection to result | median | — | lab-turnaround-median (specimen-received to result-ready) | Not opened; clocks differ | Not usable | CAP Q-Probes receipt-to-result (wanted) |
| B18 | CT order to completion median 108 min | Dhanik 2024 ‡ (search summary) | one Boston ED | order to scan completion | median | — | imaging-done to imaging-reported | Clock (no order point; stops before the report) | Not usable | A national examination-to-report figure |
| B19 | First cases on time 76% | register (VA) ‡ | VA operating rooms | booked start to in-room | share | — | first-case-on-time-share (booked-start to in-theatre at most 5 min) | Not opened; threshold unknown | Not usable | A national figure with a stated threshold |
| B20 | Latest room past its day on 59% of days | register (Dexter 2019) ‡ | — | — | day-share | — | latest-room-past-1530-share | Not opened | Not usable | — |
| B21 | Day-of-surgery cancellation 5% / 1.23% | register ‡ | multi-country / one US centre | — | share | — | surgery-cancelled-share | Not opened; definitions mixed | Not usable | A US figure defining "on the day" |
| B22 | PACU stay median 84 min (IQR 63-112) | Gabriel 2022 † | one freestanding ambulatory surgery centre, all ages | PACU in to discharge | median | completed | recovery-median | Setting; population | Not usable | A hospital day-surgery adult figure |
| B23 | Recovery over three hours | register (Assumed) | — | — | share | — | recovery-over-three-hours-share | No source | — | — |
| B24 | Clinic wait median 4.1 min | Oostrom 2017 ‡ | US outpatient | (to be checked) | median | — | clinic-wait-median (later of check-in and booked start, to seen) | Not opened; clock unverified | Not usable | Open the paper; check the clock |
| B25 | Transport response, bed cleaning | register (Assumed) | — | — | — | — | — | No source | — | — |
| B26 | OP-23 stroke scan within 45 min 69%; SEP-1 66% | CMS national † | condition-specific processes | — | share | — | — | The simulator models neither | Not usable | — |
| B27 | Part 2.5 facts with published rates (falls, off-service share, results not followed up, handover omissions, messages a day, ICU discharge delay, ward-to-ICU delay) | K3 (opened 11 Dec), Callen † | various, mostly not US-national | — | rates per patient-day, shares of patients or tests | — | event:<name> rates per day | Unit (per patient-day or share vs per day); population; definitions | Not usable as figures | J4: direction only |

## C. The comparisons of H44 (`findings/H44-soak.md`) re-examined

| H44 measure (this run) | H44's comparison row | Verdict now | Why |
|---|---|---|---|
| ED arrivals a day (109.2) | — | No figure | A12 |
| Arrival to first seen, median (27 min) | — | No figure | B1 (all ages) |
| ED stay sent home, median (136) | `ed_los_discharged` 183 | **Regression figure only** | B6 not reopened; B3 all ages and of hospitals |
| ED stay admitted, median (265) | `ed_los_admitted` 357 | **Regression figure only** | as above |
| Left without being seen (0.4%) | `lwbs_rate` 1.8% | **Regression figure only** | B7 all ages |
| Decision to leaving the ED, admitted (103) | `boarding_time` 63 | **Regression figure only** | B8 hospital-level; PUF not reopened |
| Ward beds occupied (58.9%) | `bed_occupancy_rate` 75.3% | **Replaced** by B11 (76.0%) | Leuchter's figure was all beds; NHSN gives adult non-ICU. H44's run started empty and had no warm-up, so its 58.9% is not a fair reading in any case |
| ICU beds occupied (36.2%) | — | **New figure** B12 (72.9%) | — |
| Ward stay, median (2.64 d) | `los_by_admission_route` mean 5.2 | **Not comparable** | Median vs mean; ward stay vs hospital stay; elapsed vs whole days (B15) |
| Laboratory receipt to result (18 min) | `lab_turnaround_time` 60 | **Not comparable** | Clocks differ (B17) |
| Imaging examination to report (38 min) | `imaging_turnaround_ed` (Assumed, order to report) | **Not comparable** | Order-to-report vs examination-to-report (B18) |
| First cases within 5 min (61.0%) | `first_case_on_time_rate` 76% (VA) | **Regression figure only** | B19 |
| Latest room past 15:30 (73.3%) | `late_start_minutes` / Dexter 59% | **Regression figure only** | B20 |
| Cancelled on the day (1.0%) | 5% | **Regression figure only** | B21 |
| Recovery median (103 min) | `pacu_los` 80 (Gabriel 84) | **Not comparable** | B22 (freestanding centre, all ages) |
| Recovery over three hours (7.9%) | Assumed 5% | No figure | B23 |
| Clinic wait (8.8 min) | `clinic_wait_time` 4.1 | **Regression figure only** | B24 not opened; clock unverified |
| Clinic patients who did not come (6.0%) | `no_show_rate` 7% | **Replaced** by A14 (4.55%, band 3.3-11.2%) | H44's 6.0% lies inside the new band |

"Regression figure only": kept in H44 and in `scripts/soak_report.py`'s successor as a check that
the simulator has not drifted, never as a target.

## D. Two gaps in the contract found here (proposed for `CHANGES_NEEDED.md`)

1. **A share of a mix.** The mix of who arrives (a need's value, a month or hour of arrival) is
   not a point passed. The standards use the `numerator` convention of `standards/README.md`; a
   contract field (a numerator cohort of needs; an arrival-time bucket) would let a judge match
   them without parsing strings.
2. **Whole-hospital stays and day counts.** Published lengths of stay are hospital stays counted
   in days; the simulator has no point for leaving the hospital and no way to state "whole days".
   Either would make B15 usable.
