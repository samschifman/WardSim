# N3 — Theatres short of a bed, a discharge to come, and nursing

Rules and marks as in `../M/M0-protocol.md`. Proposed numbers are in `N3-register-rows.csv` (Pass `N3`,
names `p6c_`). What `parameter-register.csv` already answers is named, not repeated.

## The answer in a paragraph

**No US source was found for the share of cancelled operations that are for want of a bed**, nor for who
decides and at what hour. In the one US list of reasons read, the top three (none of them beds) make up 78%, so beds are
at most 22% there. Whether US cases go ahead and wait in recovery instead has no count either. In an Australian hospital 15% of recovery patients were held for a non-clinical reason, by a median
of 70 minutes, half of them because the ward had no bed. **Predictions of discharge are weak until late**: physicians name 27% of
tomorrow's leavers in the morning and 67% by early evening; a morning huddle names 51% of those who go that
day, and 65% of those it names do go. A case manager's expected date is exactly right in 24% at admission and only
34% the day before (within one day: 46% and 80%). **No source gives the share of ward beds closed for want of nurses
on a given shift**; the evidence is of hospitals saying it happens, and of a 9% fall in one state's staffed
ward beds over three years. An arrival costs a ward nurse from 6 minutes (from recovery) to
almost 3 hours (a hard emergency admission), a simple discharge about 15.

## (f) Theatres and beds

| Finding | Value | Source | Mark |
|---|---|---|---|
| Scheduled minutes cancelled, 21 facilities of a US nonacademic system | inpatients 8.1%, from home 1.6%; inpatients about half of all cancelled minutes | Dexter 2014, https://europepmc.org/article/MED/24722257 | [OA] |
| Scheduled inpatient cases cancelled on the day, US academic hospital | 11.8% (26.8% counting from 07:00 the day before) | Epstein 2015, https://europepmc.org/article/MED/26086516 | [OA] |
| Reasons, US academic centre, general theatres | poor preparation 29.4%, change in condition 28.5%, scheduling 20.2%; beds are not in the top three | Xue 2013, https://doi.org/10.4172/2155-6148.1000314 | [OA] |
| Elective cases delayed or cancelled, US hospital with eight theatres | 771 of 6,608 (11.6% as printed); 7 the year after | Rathlev 2018, https://ihoptimize.org/wp-content/uploads/2025/03/Redesigning-the-Surgical-Schedule-to-Enhance-Productivity-in-the-Operating-Room.pdf | [O] |
| Held in recovery for a non-clinical reason | 421 of 2,783 (15%); median 70 min (25–420); no ward bed 52%, ward nurses too busy 32%, meal breaks 10% | Cowie 2012 (Australia), https://europepmc.org/article/MED/23164204 | [OA] |
| The same, one-day surgery unit | transport 45.5%, bed 13%, receiving nurse not ready 7.3% | Cobbe 2018, https://europepmc.org/article/MED/30236575 | [OA] |
| Wait from ready to leaving recovery, US children's hospital | median 56 min, 36 after more early discharges | Destino 2019, https://cdn.mdedge.com/files/s3fs-public/issues/articles/jhm014010022.pdf | [O], abstract page |
| Overnight holds in recovery, US 526-bed hospital | "eliminated two months after" unit bed huddles and a hospital bed meeting began; no count | Resar 2011, https://europepmc.org/article/MED/21618898 | [OA] |
| Intensive-care patients first held in recovery for want of a bed | 83 of 230 (36.1%); median 72 h (48–144) | one Greek hospital, 13-bed unit, 2021–23, https://www.ajan.com.au/index.php/AJAN/article/download/1261/794/10990 | [O], abstract page |
| State rule in the pandemic | Massachusetts: postpone elective surgery if under 15% of capacity is free | CalMatters 2022, https://calmatters.org/health/coronavirus/2022/01/california-weighs-order-canceling-elective-surgeries-as-covid-surges/ | [O] |

- **Two causes to keep apart.** In Rathlev the delays came from emergency cases added on, not beds: a theatre
  kept free for them removed nearly all. The paper disagrees with itself (334 to 3 in six months in the abstract; 771 to 7
  in a year in the text; a 20% cancellation rate elsewhere), so no row is proposed.
- **Beds as a cause elsewhere.** The register's `m2_cancellation_reasons` (31% for want of beds) is the United
  Kingdom's. It should not be read as a US figure. The Assumed 10% in `cancellation_reasons` keeps no US support, and Xue
  allows at most 22% for every reason outside its top three.
- **Recovery.** About 7.9% of all recovery patients in Cowie waited for a ward bed (derived), close to
  the Assumed 5% in `pacu_hold_rate`. Holds of over 6 hours are already there, from one hospital (5.7%).
- **Who decides, and when:** no source found. Resar describes the structure (unit huddles feeding one
  hospital bed meeting) without the hour or who may call off a case.

## (g) A discharge to come

**What is written and where.** Three different things, in different hands:

| What | Who and where | Source | Mark |
|---|---|---|---|
| Expected discharge date: a field of the record | entered or updated at daily rounds by doctors, trainees and nurses (seven US hospitals); by case managers (Houston); by care-transition and social-work staff, 2.2–2.5 times a stay (one US system) | Na 2023, https://arxiv.org/pdf/2305.15629; Kantheti 2026, https://pmc.ncbi.nlm.nih.gov/articles/PMC13543018/; hospital medicine abstract 2026, https://shmabstracts.org/abstract/effect-of-documented-medical-readiness-on-accuracy-and-timeliness-of-estimated-discharge-date/ | [O] |
| Medical readiness: a second field, by the doctors | "Ready now, Today, Tomorrow, 2–4 days, 5+ days, Unknown"; at least once in 9,364 stays of 14,058 | the same abstract | [O] |
| Conditional discharge order | 43.8% of patients on usual medical teams, 61.7% where the team has its own case manager and social worker | Chong 2025, https://europepmc.org/article/MED/40119664 | [OA] |
| Sign on the ward's electronic board | appears "at least several hours and up to a full day" before | Jennings 2013, https://pmc.ncbi.nlm.nih.gov/articles/PMC3968944/ | [O] |

The nurse-initiated conditional order holds the criteria that must be met; a nurse then starts the discharge
(Vaughan 2022, a children's service, https://europepmc.org/article/MED/35502605 [OA]).
At one US hospital 88% of case managers said they update the date on most or all weekdays, 25% at weekends (hospital
medicine abstract 2024, https://shmabstracts.org/abstract/a-resident-led-intervention-improves-estimated-discharge-date-edd-accuracy/ [O]).

**How right it is.**

| Who, when | Named among those who go (sensitivity) | Go among those named | Source | Mark |
|---|---|---|---|---|
| Physicians, for tomorrow: 07–09h / 12–14h / 17–19h | 27% / 50% / 67% | 33% / 48% / 69% | Sullivan 2015, https://cdn.mdedge.com/files/s3fs-public/pdfs/journals/jhm2439.pdf | [O] |
| Physicians, for today: all times / midday | 73% / 88% | 69% / 79% | the same | [O] |
| Morning huddle, for today by midnight | 51.3% (specificity 82.7%) | 65% (derived) | Barnes 2016, https://pmc.ncbi.nlm.nih.gov/articles/PMC4954620/ | [O] |
| Morning huddle, by 14:00 | 33.6% (92.9%) | 37% (derived) | the same | [O] |
| Rounds, expected date within 48 h, seven hospitals | 55–81% | 41–60% | Na 2023 | [O] |

| Case manager's date (Kantheti 2026 [O]) | Exact | Within a day | Mean error |
|---|---|---|---|
| At admission | 23.6% | 46.3% | 4.27 days |
| 48 h before | 24.7% | 63.6% | 1.29 |
| 24 h before | 33.6% | 79.5% | 0.98 |

- This fills M5's gap "expected date right the day before", and agrees with
  `p6_expected_date_first_day_right` (22.7%).
- **Which way it errs.** At admission the date is too early by 3.4 days on average; the day before there is no lean
  (0.04). The huddle undercounts: 6.54 named against 8.29 gone a day.
- **How many have one.** Of 22,349 stays 54% had an entry 12–36 hours before leaving and 41% at 36–60 hours
  (derived, a lower bound). On time and within a day: 48.1% where the doctors also recorded readiness, 27.5% where they did not.
  `m2_readiness_recorded_timing` (never entered, 34%) stands beside these.
- **Disagreement.** Physicians asked one by one do better than a huddle on the same-day question, but in different
  hospitals; Sullivan counted only "at least 80% likely".

## (h) Nursing

**Short shifts:** the register's `p6_ward_short_shift_share` and `p6_ward_short_shift_by_time` stand; nothing better was found.

**Beds closed for want of nurses.**

| Finding | Value | Source | Mark |
|---|---|---|---|
| Staffed medical-surgical beds, Massachusetts, 2021 to 2024 | 11,541 to 10,542 (−9%); intensive care −16% | state hospital association 2024, https://www.mhalink.org/wp-content/uploads/2024/05/Inside-the-Healthcare-Crisis-MHA-Report.pdf | [O] |
| Staffed beds, US | −16% after the pandemic; cause not studied | news release on Leuchter 2025, https://www.eurekalert.org/news-releases/1073936 | [O] |
| Nurses saying their hospital had to close beds | 40% of 500, December 2022 | recruiters' trade body, https://www.prnewswire.com/news-releases/aaihr-survey-majority-of-nurses-eyeing-the-exits-if-staffing-shortage-not-corrected-301726409.html | [O] |
| Texas hospitals with fewer inpatient beds because of COVID-19 | 119 of 328 (36.3%) | https://dshs.texas.gov/sites/default/files/chs/cnws/HNSS/2022/2022_HNSS_COVID_accessible.pdf | [O] |
| Texas hospitals delaying admissions for want of nurses | 24.4% (2017), 20.8% (2019) | https://www.dshs.texas.gov/sites/default/files/chs/cnws/HNSS/2017/HospitalStaffing.pdf, https://www.dshs.texas.gov/sites/default/files/chs/cnws/HNSS/2019/2019-HNSS-Staffing.pdf | [O] |

None of these is a share of beds closed on a shift. **By what rule:** no source describes a US hospital's rule for
capping a ward. Two things bear on it. Where a state sets a ratio, the beds a ward can use follow from the nurses
present times the ratio (our inference): Oregon allows 4 patients a nurse on medical-surgical units, 5 until 30 June 2026
(https://oregon.public.law/statutes/ors_441.765 [O]); California's 5 is in `nurse_patient_ratio_icu`. And a
veterans' hospital that counted by the hour, allowing for turnover, put one ward's capacity at 21.6 patients where
the simple ratio gave 28.6 (Ware 2024, https://europepmc.org/article/MED/39584562 [OA]).

**What an arrival or departure costs in nurse time.**

| Event | Minutes | Source | Mark |
|---|---|---|---|
| Arrival from recovery (12 seen) | 6–25 | Jennings 2013, US 581-bed community hospital | [O] |
| Transfer in (7) | 13–49 | the same | [O] |
| Emergency admission (7) | 9 to almost 180, two nurses | the same | [O] |
| Direct admission (2) | about 60; 194 with two admission nurses | the same | [O] |
| Simple discharge (15 of 20) | about 15 | the same | [O] |
| Transfer between wards, sending / receiving | 17.7 / 24.6 (SD 14.6 / 16.9) | Blay 2017 (Australia), https://opus.lib.uts.edu.au/bitstream/10453/126604/6/Blay-2017%20%284%29.pdf | [O] |
| Bed change within the ward | 11.3 | the same | [O] |
| Charting the admission history | 9.3; 2.6 after cutting the form | Karp 2019, https://europepmc.org/article/MED/31094915 | [OA] |
| Admission, bedside part only | 7.4 (14.3 when done fully) | two Brazilian hospitals, https://scielo.br/j/reben/a/D99qJ8wjmbd8VwDBvkSSpcc/?lang=en | [O] |

**Correction to `ward_nursing_step_times`** (Assumed 20 minutes in, 15 out): the 15 is supported. The 20 suits
arrivals from recovery and other wards, and is short for emergency and direct admissions, for which there is only a wide
range, no mean. The Brazilian times stop when the nurse leaves the room and are left out of the rows.

**Churn.** On those two US wards about 0.25 (medical) and 0.30 (surgical) arrivals and departures a bed-day (derived); over
half fall between 11:00 and 17:30. Nurses preferred 90 minutes between admissions and could manage 60. On harm the evidence
**disagrees**: each high-turnover shift went with a 4% higher hazard of death (1.02–1.06) in one US centre (Needleman 2011,
https://europepmc.org/article/MED/21410372 [OA]) and with none in another (Needleman 2020,
https://europepmc.org/article/MED/31391314 [OA]).

## Verdict

**Part-sourced.** Sourced: how right predictions are, by hour and by who makes them; how the date sharpens; nurse time by kind of
arrival (as ranges). Thin: recovery holds (not US adult), the share with a conditional order (one hospital). **Not sourced:** US
cancellations for want of a bed, who decides and when, beds capped per shift and the rule.

## Not found

- **Share of US cancellations, on the day, for want of a ward or intensive-care bed.** Six searches (reasons, "no bed",
  bed availability, ICU bed, by specialty, capacity programmes). Only the UK, Egypt, Lebanon and others came up; not used.
- **Who calls off a case for beds, and the hour.** Searched bed huddle, capacity plan, command centre, full-capacity protocol.
- **How often US adults wait in recovery for a ward bed, and how long.** Four searches; only single programmes without counts.
- **The clock time at which an expected date or conditional order is entered**, and how often a condition is met.
- **Nurses' or case managers' own same-day and next-day predictions**, apart from the huddle and the case manager's date.
- **Beds or hours closed per ward or shift for want of nurses, and a hospital's capping rule.** Three searches.
- **A mean US nurse time for an emergency admission, or for handover from the emergency department.** The register's
  `handover_duration` is for shift change.
- **Could not open in full:** the site holding most free full texts began asking for a human check part-way, so Xue 2013,
  Olson 2015 and Ware 2024 were not read in full. **Xue's and Olson's tables of reasons are the first thing to look at by hand**: they may
  hold the US bed share.

## Assumptions it would need

1. The share of cancellations for want of a bed: keep it small, or let it come from the run, and say it is unsourced.
2. The decision's hour and holder: a morning bed meeting is the documented structure; hour and authority are ours.
3. Beds usable on a shift = nurses present x the most patients each may have.
4. A central nurse time for an emergency admission within 9–180 minutes.
