# N1 — Choosing a bed, the wrong ward, moves between wards, reservations

Track N1 of phase H119 (`docs/history/plans/DEVELOPMENT_PLAN_PART6C.md`, rows a, c, i, j), under
`../M/M0-protocol.md`. Proposed numbers are in `N1-register-rows.csv` (Pass `N1`, names `p6c_`).
Marks: **[O]** full text opened; **[OA]** abstract or official summary only. "Derived" means worked
out here from printed figures.

## The answer in a paragraph

**One office assigns beds**: a house or administrative supervisor, with a placement coordinator,
by level of care first, then service, then what the room must be. **No US hospital policy
that ranks the waiting patients by where they come from was found.** The one written ranking is a US
textbook's (intensive care need, then surgery, catheter laboratory, transfers and direct admissions,
and the emergency department last), and other sources disagree with it. Within the emergency queue
the best US account is the longest wait first. **The wrong ward is caused by the right one being full
or nearly full**, not by a fixed wait, but **no source gives the rate against occupancy**. The path to
a longer stay with most support is that the patient's doctors are elsewhere, so the plan and the
discharge are settled later in the day. **At one US hospital 9 to 10% of medical admissions were moved
to another floor within six hours because the first bed was wrong**; no US figure for all ward moves
was found. **No source was found for the coordinator's working time, for how long a reservation is
held, or for how often one is cancelled.**

## (a) How a bed is chosen

### Who decides

| Finding | Source |
|---|---|
| House supervisor, bed placement coordinator, and at times the charge nurse | University of Toledo Medical Center, [2021 policy](https://www.utoledo.edu/policies/utmc/nursing/generalpolicies/pdfs/3364-110-01-10-patient-bed-assignment.pdf) and [2026 guideline](https://www.utoledo.edu/policies/utmc/nursing/guidelines/general/pdfs/Guideline%20General%20-%20Patient%20bed%20assignment%20.pdf) [O] |
| Administrative supervisor "assigns patients to rooms based on bed availability"; a transfer centre asks them | [Orlando Health policy 2875](https://health.usf.edu/media/pdfhjxdv/oh-transfer-of-pts-from-other-facilities-2875-1.pdf), 2020 [O] |
| House supervisor at each hospital until 2013; then a central office with a placement supervisor and representatives | [Palomar Health](https://www.vituity.com/healthcare-insights/improved-care-coordination-and-throughput/), California [O] |
| Specially trained admitting staff | Prucnal 2025, below [O] |
| Experienced nurses as patient placement managers | Rathlev 2014, below [O] |

### By what

| Criterion | Source |
|---|---|
| Ordered level of care; then nursing complexity (isolation, mentation, immunosuppression), diagnosis, age, gender, condition, needs, beds available | Toledo [O] |
| Level of care, service, gender and precautions in shared rooms, infection needing a private room, special room type | [Prucnal 2025](https://journalpub.escholarship.org/westjem/article/42477/galley/43146/download), a US teaching hospital of about 1,000 beds [O] |
| Sex, private or shared, isolation, acuity, telemetry, specialty | Dick & Agness, below [O] |

### In what order

| Order | Kind of source | Source |
|---|---|---|
| 1 need for intensive care, from anywhere; 2 post-surgical; 3 post-catheter; 4 transfers and direct admissions; 5 emergency department. The authors say the emergency department comes last "in every organization I have ever seen" | US textbook; experience, not data | [Dick & Agness, chapter on bed assignment](https://ebrary.net/145266/health/assignment) [O] |
| **Time since the bed request**, with a matching bed. The emergency nurse may add priority for a clinical need (e.g. high delirium risk) | One US hospital's algorithm; emergency admissions to medicine only | Prucnal 2025 [O] |
| No specific rule for the right ward against another; modelled as first come, first served whatever the source | Mayo Clinic Arizona, as described by modellers | [Saghafian](https://appext.hks.harvard.edu/publications/getFile.aspx?Id=5159) [O] |
| Elective, then emergency, then step-outs from intensive care and same-day surgery together; the longest wait within each. Step-outs come later because they were seen to wait longer | Singapore; a model built from the hospital's guideline and data | [Shi 2016, author copy](https://people.orie.cornell.edu/jdai/publications/NUH12252013-final-namedCopy.pdf) [O] |
| When intensive care is full, moving out a patient with transfer orders comes first, and one lodged in another unit is "high priority" for a ward bed | One US hospital, 2013 | [Vanderbilt high-census plan](https://www.vumc.org/trauma-and-scc/sites/vumc.org.trauma-and-scc/files/public_files/Manual/VUMC%20High%20Census%20Plan_ICU%20High%20Census%20rev6.pdf) [O]; row in track N2 |

**They disagree.** The textbook puts the recovery room ahead of the emergency department; Singapore
puts the emergency department ahead of same-day surgery; Mayo is modelled with no order. No survey
was found to say which is commoner. For this hospital the textbook's order, with the longest wait
first inside each class, is the only US ranking there is: **Low confidence**, and it should be content
that can be changed. A step-out ranks high *because* intensive care is full; with room there, no source
ranks it.

### The coordinator's work

- **No source found** for minutes per placement or placements per shift (three searches; one Australian
  thesis on patient moves was only searched by keyword).
- **One bound, derived.** Baystate hired 1.7 more nurses to bring placement managers into a three-way
  call on every medical admission, about 60 a day (1,253 in 21 days). At 40 paid hours a week that is
  **about 10 staffed minutes an admission**, on top of the work already done. It is staffing, not
  timed work, but it does not contradict `p6_bed_assignment_work` (Assumed, median 10).
- **Asking to assignment, with a bed of the right kind already free: mean 1.07 hours**, lognormal with
  a coefficient of variation of 1, which is a median of 45 min (derived) (Shi, Singapore). It is time to
  "search and negotiate". **This is the first opened source for `bed_assignment_time`** (Assumed, median 30,
  sigma 1.0); it suggests 45 and 0.83, but from another country and a hospital with about 560 modelled
  beds. It is longer in the morning, during rounds.

## (c) The wrong ward

### Is it lack of a bed, or a fixed wait?

| Finding | Source |
|---|---|
| Used when the service's beds are fully occupied | Song 2020 [abstract](https://econpapers.repec.org/RePEc:inm:ormnsc:v:66:y:2020:i:9:p:3825-3842) [OA] |
| Also when a few are left and are being kept for someone sicker. How full the service is at that moment shifts the chance enough to serve as the study's instrument. Bed managers send the healthier patients | Song, [author interview](https://knowledge.wharton.upenn.edu/article/hospital-capacity-pooling-impact/) [O, not the paper] |
| "When demand exceeds capacity" | [Kohn 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7572738/) [O] |
| A wait before going elsewhere: 5.0 h if asked for 7am–7pm, 0.2 h at night. **Tuned by trial and error, not measured.** A fixed 4 h did not reproduce the hospital's waits | Shi 2016 [O] |

So a fixed four-hour wait is **not supported**. What is supported: no bed of the service free, sooner
at night, when one nurse manager may place elsewhere without negotiating.

### How often

| Share | Who | Source |
|---|---|---|
| 19.6% | Medical and surgical patients, one US teaching hospital, 2016–19 | Song 2020 [OA] |
| 33% (24–40% by hospital) | Medicine, three Philadelphia hospitals, for the whole stay | Kohn 2020 [O] |
| 26.6% | Medicine, six Ontario hospitals, 2015–17 | [Zannella 2022](https://pubmed.ncbi.nlm.nih.gov/35504572/) [OA] |
| 25.0–27.0% of all; 28.5–29.9% from the emergency department | Singapore | Shi 2016 [O] |

These fit `m2_off_service_share` (0.20, range 0.10–0.33); only its top could rise to 0.40. All are
large hospitals, mostly teaching ones. **Against occupancy: no source found** (three searches; Kohn, Stylianou, Stowell
and Shi were read and none gives a rate by occupancy). The rate should come out of the model, and at 75%
occupancy a lower figure than 20% is not contradicted by anything opened.

**Few are moved back.** At Kohn's hospitals only 224 patients changed between a right and a wrong ward
during the stay, about **1.2%** of all (derived). McGill's plan caps other services' use of surgical beds
at an *expected* 24 hours, 48 on Fridays and Saturdays ([summary](https://muhc.ca/sites/default/files/docs/2025-08/Executive-Summary_Bed-Managers_EN-FINAL.pdf), Canada) [O]; no figure says how often that is met.

### By what path it lengthens the stay

| Path | Evidence | Source |
|---|---|---|
| **Distance from the team** | Named as a key mechanism; nursing mismatch was not. Remaining stay +22.8%, readmission +13.1% | Song 2020 [OA] |
| **Talked about last** | Doctors are not on the ward for its daily progress round, so these patients are left to its end or the afternoon, and a discharge due that day slips to the next | Song interview [O]; clinicians' account, no rate |
| **Seen again less often** | Doctors kept to one unit had 1.8 times the odds (1.37–2.34) of visiting a patient's room more than once a day; 84% of rooms were visited once. They covered 3 units against 6 | [Kara 2020](https://www.the-hospitalist.org/wp-content/uploads/legacy/files/issues/articles/338_kara00450620_2.pdf), US [O] |
| **Nobody to call; papers left undone** | No named contact, specialist hard to reach, discharge papers not completed by the right team | [La Regina 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6614225/) [O]; no rate |
| **Harm to the others** | Each 10 points more off-service goes with a 10.9% longer stay for patients on the *right* ward | Lim 2024 [abstract](https://econpapers.repec.org/RePEc:inm:ormnsc:v:70:y:2024:i:11:p:7692-7711) [OA] |

**The size is disputed.** Kohn: +0.2 day at the median. Zannella: 0.10 day *shorter*. Saghafian: no
difference in stay at Mayo. Song, who allows for healthier patients being chosen: +22.8% of the remaining
stay. The plain comparisons are biased towards no effect if Song is right. Keep
`m2_off_service_los_effect` as the check, with Song as an upper bound. On death, one Canadian hospital
found a hazard ratio of 3.42 at admission, falling with time (Bai 2018, read only as a
[summary](https://the-hospitalist.org/?p=7866)), against no effect in Kohn and Zannella; row 159 stands.

## (i) Moves between wards

### How often, and why

| Finding | Value | Source |
|---|---|---|
| **Moved to another floor within 6 h because the first was wrong** | **9.3% and 9.6%** of medical admissions; 3.3% and 3.4% with a placement nurse in the admitting call | [Rathlev 2014](https://journalpub.escholarship.org/westjem/article/8160/galley/4698/download), US, 650 beds [O] |
| Ward-to-ward transfers an episode | 1.9 (27,142 in 14,157; derived), **including** theatre, intensive care, assessment units and the discharge lounge | [Blay 2017](https://opus.lib.uts.edu.au/bitstream/10453/126604/6/Blay-2017%20%284%29.pdf), Australia, stays of 48 h or more [O] |
| Bed-to-bed moves inside a ward, an episode | 0.53 (7,573; derived) | Blay 2017 [O] |
| At least one move between wards that share no specialty | 12.9% of emergency stays | [Scientific Reports 2023](https://www.nature.com/articles/s41598-023-41966-w), three English sites [O] |

`intrahospital_transfer_rate` (Assumed 1.0) stays without a US source. Its note's "2.4 moves" is Blay's
total; the part that is between units is 1.9, theatre and intensive care included. The one US figure is
0.09 to 0.10 for a **wrong first bed** alone, and needs a hospital with many kinds of ward: its authors
say it may not apply where the choices are few.

Reasons, from English bed managers: a patient who fits no one ward; no capacity, so patients are moved
to make room; a service or equipment held elsewhere; and rare events. **No shares were given.**

### What it costs

| Finding | Value | Source |
|---|---|---|
| Nurse's time, sending ward | mean 17.7 min | Blay 2017 (75 timed moves) [O] |
| Nurse's time, receiving ward | mean 24.6 min | Blay 2017 [O] |
| Nurse's time, bed to bed in one ward | mean 11.3 min | Blay 2017 [O] |
| From confirmed to complete, sending / receiving | mean 61.6 / 68.3 min (SD 61 / 49) | Blay 2017 [O] |
| Nurses taking part | mean 1.7 sending, 1.9 receiving | Blay 2017 [O] |
| Cost of one wrong assignment | $106 (cleaning, placement and nursing time) | Rathlev 2014 [O] |

The receiving time supports the Assumed 20 min of `ward_nursing_step_times`.

### What is lost, and harm

| Finding | Value | Source |
|---|---|---|
| Patients with an unintended medicine discrepancy at an internal transfer | 62.0% (80 of 129); 36.4% with one that could cause discomfort or worse; omission the commonest (55.6%) | [Lee 2010](https://doi.org/10.1345/aph.1P314), Toronto, 10 units [OA] |
| Odds of hospital-onset *C. difficile*, each further transfer | 1.07 (1.02–1.13) | [Ohio State](https://pmc.ncbi.nlm.nih.gov/articles/PMC7321831/), US, 386 cases [O] |
| Falls and wound infection | Odds rise with each move; the abstract gives no size. No link with medicine errors | [Blay 2017b](https://opus.lib.uts.edu.au/handle/10453/123798) [OA] |
| Longer stay for each further transfer | +1.92 days (usual), +2.84 (between unrelated wards) | Scientific Reports 2023 [O] |

The last should **not be put in**: a longer stay gives more chances to be moved, and the study cannot
separate the two. Lee mixes kinds of unit, may include intensive care, and predates today's records.
**No source found for the share of facts lost at a ward-to-ward handover**, so `m2_handover_item_omitted`
stays Assumed; Lee gives a rate per patient, for medicines only.

## (j) Reservations

| Question | Finding |
|---|---|
| How long is a bed held for someone who has not come? | **No source found.** Policies opened from Toledo, Orlando and Northern Light Health give no time |
| Does a hold have an end? | At Northern Light Health a bed kept for a patient in surgery is held until the patient returns or staff release it and tell the coordinator ([workflow, 2025](https://hi.northernlighthealth.org/Flyers/Non-Providers/Hospital-Nurse/Cap-Mgmt/Capacity-Management-Held-Bed-Process.aspx)) [O]: **ended by an event, not a clock** |
| How often is an assignment cancelled or changed? | **No source found.** The nearest is the 9 to 10% moved after arriving (Rathlev), which is not a cancellation |
| Is a transfer promised a bed? | At Orlando, when full, the transfer is accepted with no bed; the other hospital is called **daily** [O]. Acceptance is not a reservation |

**From bed assigned to patient in it:**

| Value | Source |
|---|---|
| Mean 1.20 h, lognormal, coefficient of variation 0.6 (median 62 min, sigma 0.55, derived). A bed already available | Shi 2016, Singapore [O] |
| Longer on average than asking to assignment, in a mean total of 111 min, so above 55 min (derived). By hour, roughly 40 to 80 min, read from a chart | Saghafian, Mayo Clinic Arizona [O] |

The two agree. This is the whole interval (report, readiness, transport), so it is a check on what the
model already produces, not a delay to add.

**Assumed hold.** If a limit is needed: **4 hours**, then the coordinator looks again. By Shi's
distribution over 99% of patients have arrived by then (derived), so it catches only what has gone wrong.

## What has no source

Searched for (about 25 searches in all) and not found:

1. The coordinator's minutes per placement, or placements per shift.
2. A US hospital's written order across sources, or a survey of them.
3. The wrong-ward rate against occupancy. The full text of Song 2020, most likely to hold it, was not open.
4. How long a reservation is held; how often one is cancelled or changed.
5. Ward-to-ward transfers per stay in a US hospital, intensive care left out; the reasons as shares.
6. Facts lost at a ward-to-ward handover, per item.

Nearly every number is from a large hospital, most of them teaching ones. **None is from a US community
hospital of our size.**
