# M4 — What stands between ready and gone

Track M4 of phase H104 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`), under `M0-protocol.md`.
Proposed numbers are in `M4-register-rows.csv` (Pass `M4`, names `p6_`).

## The answer in a paragraph

Two different waits lie between ready and gone, and no source measures both. **The wait in days** falls on
about 18% of US acute medical stays (17.9% of 252,785 veterans' stays), and where the patient is going decides
it: 44% of those bound for a facility, 17% of those going home with care, 13% of those going home. Those held
wait about 3.6 days on average. The recorded causes are led by outsiders: insurance approval, a place in a
facility. **The wait in hours** falls on everyone: from the order, 44% leave within 2 hours, 36% in 2 to 4 hours
and 20% later (1,707 patients). It is made of the prescription, the medicines and the ride. The work itself is
short: about 69 minutes of a doctor's time and 20 to 45 of a nurse's. **No source gives the share of all
discharges that each named hold affects**, nor the working time of a therapist, case manager or pharmacist
on it. A build that names holds must assume those shares, and say so.

Source marks: **[O]** full text read; **[OA]** abstract only; **[O*]** read through a page-reading tool that
returned the figures asked for, not the page itself.

## The table the build needs

"Share" is of what the cell says; only the first row and the starred column are of discharges. **NF** is not
found. The starred column is **our derivation, an assumption**: 17.9% of stays held, times the cause's share of
recorded delays in another hospital, whose delays were counted in hours. Use it as an order of size only.

| Hold | Share affected | Of discharges* | Time it holds | Who does the work | Working time | In the hospital's hands? |
|---|---|---|---|---|---|---|
| Any hold of a day or more | **Sourced:** 17.9% of stays (facility 44.3, home care 17.4, home 12.8) | same | **Sourced:** mean 3.6 days | – | – | part |
| Order not yet written | **Sourced:** 83% of definite discharges at the morning survey, 30% at noon, 12% mid-afternoon (M5) | NF | **Sourced:** order at median 11:50 | Doctor | **Sourced:** mean 69 min, SD 41 (M5) | Yes |
| A consultant's advice (sign-off) | **Sourced:** 18% of possible discharges; 4% of unnecessary days | NF | NF for adults (children: mean 1.9 days) | Consultant | NF | Yes |
| A result or a test | **Sourced:** 10% of possible discharges; 11% of unnecessary days (test 7.5, reading it 3.5) | NF | NF for adults (children: 1.5 to 3.2 days) | Laboratory, radiology | NF here | Yes |
| A procedure | **Sourced:** 12% of possible discharges; 20% of unnecessary days | NF | NF | Procedure team | NF | Yes |
| Medicines list and prescription | NF as a hold | NF | **Sourced, Australia:** median 80 min | Doctor, or pharmacist and doctor | **Sourced, Canada:** mean 19 min on medicine | Yes |
| Medicines to take home | NF for adults | NF | **Sourced, children:** mean 4.9 h, SD 2.6 | Pharmacy | NF | Yes, if filled on site |
| Therapist's assessment | **Sourced:** 8% of possible discharges; 5.4% of delays | 1.0% | **Sourced:** 26 h from request; when it is the delay, mean 80 h | Physical or occupational therapist | NF | Yes |
| Social work, planning | **Sourced:** 24% of possible discharges | NF | NF | Social worker, case manager | NF | Yes, though what they arrange is not |
| Family | **Sourced:** 9.4% of delays; 3% of possible discharges | 1.7% | **Sourced:** median 27 h | Family; nurse or case manager calls | NF | Part: the call is, the answer is not |
| Ride or ambulance | **Sourced:** 6.2% of delays (26% later on) | 1.1% | **Sourced:** family 120–129 min, booked 122–156 min after the order | Family or a transport firm; nurse or case manager books | NF | Part: when it is booked |
| Equipment, home oxygen | **Sourced, Jordan:** 16%; US 2% of possible discharges ("other") | NF | **Sourced, Jordan:** 134 min added; US NF | Outside supplier; case manager orders | NF | Ordering only |
| Insurance approval | **Sourced:** 31.5% of delays | 5.6% | **Sourced:** mean 56 h | Insurer; case manager sends the request | NF | Sending only |
| A place in a facility | **Sourced:** 15.4% of delays (rehabilitation); 48% of unnecessary days (nursing facility) | 2.7% | **Sourced:** median 2.5 days, quartiles 1 and 5, for all bound for a facility | Facility; case manager refers | NF | Referring only |
| Paperwork by the doctor | **Sourced:** 45% of the 55 definite discharges still without an order mid-afternoon | NF | NF alone | Doctor | **Sourced:** 33 of the 69 min | Yes |
| Teaching and leaving, by the nurse | everyone | everyone | inside the 2 h after the order | Ward nurse | **Sourced:** median 22.5 min at the bedside; 45 min whole process | Yes |

The last column is our reading, not a source's. Nobody published such a split in what was read.

## Q1. How many are delayed after they are ready, and for how long

- **Share, by destination.** 109 veterans' hospitals (count from M5), 252,785 acute medical stays in the year
  to February 2020: at least one avoidable day in 17.9%; to a facility 44.3% of 35,307, home with home care
  17.4% of 35,369, home 12.8% of 182,109. By 2022–23: 19.1% overall, facility 52.3% ([Lucas 2025][lucas] [O]).
  This is M5's `p6_avoidable_day_share`; it is not proposed twice.
- **Length among those held** (our division of the same table): facility 4.4 days, home care 3.0, home 3.2, all
  3.6. A trauma centre: 6.1% of 17,886 delayed, by a mean of 4.9 days ([Alchaer 2026][alchaer] [OA]; already
  behind the register's row).
- **Spread for facility patients.** 100 consecutive neurology patients: median 2.5 days, quartiles 1 and 5, mean
  4.8, longest 80; 39% of their 1,226 days came after they were ready. Ready at a weekend meant a mean of 8.3
  days against 4.1 ([Roberts 2018][roberts] [O]).
- **Share of all days.** 13.5% of 2,762 patient-days at one US hospital ([Carey 2005][carey] [O]).
- **After major surgery in Ontario**: 3.1% of 595,782 planned and 19.6% of 180,478 emergency patients, median
  3 and 6 days ([Jerath 2020][jerath] [O*]). Useful for hip fracture (30.3% of emergency hip fixations).
- **A long tail.** 101 of 2,866 medical admissions (3.5%) passed 30 days and took 27.2% of the days; 37 of the
  101 were there at day 30 for non-medical reasons ([Brown 2022][brown] [O]).

**What this does to the register.** `discharge_delay_frequency` (assumed 10%, range 5–20%) looks low for medical
patients: 18% is sourced, though from veterans, 95% of them men. `delay_duration` (assumed mean about 5 days,
median 2) sits close to what is sourced. Both assumptions could now be replaced.

**How sure.** Medium. The veterans' figure is large and has a true denominator, but reviewers judged it and
gaps between reviews were filled by rule; its authors say it may be over- or under-counted.

## Q2. The named causes

**Three lists, three denominators.** They cannot be merged.

1. *Recorded delays*, one US hospital's adult medical-surgical units, 1,857 in 12 months: insurance 31.45%,
   post-acute rehabilitation 15.35%, other 10.99%, patient or family 9.42%, transport 6.24%, physical therapy
   5.44%; the remaining 21.1% is not itemised. Median 26.5 hours, mean 57.3 ([SHM abstract 659][shm] [O]).
2. *Unnecessary days*, 373 at one US hospital: a nursing-facility bed 180 (38 of them insurance, 50 no bed in
   the region, 40 the family wanting a given place), procedures 73, tests 28, no contact with the family 22,
   consultation 15, reading a test 13, refusal to leave 12, transport 6, staff delay 6 ([Carey 2005][carey] [O]).
3. *What doctors say stands in the way*, 1,181 possible discharges in the morning at five US hospitals: improvement
   24%, social work 24%, consultant 18%, not yet seen 15%, procedure 12%, laboratory or radiology 10%, therapy 8%,
   family 3%, other such as home oxygen 2% ([Zoucha 2018][zoucha] [O]).

**Warnings.** The abstract claims its delays fell by half. It compares 12 months (1,857) with 4 (931); by the
month they **rose**, from 155 to 233. Only its baseline is proposed, with its later shares as the range. Carey
prints 84% for the facility share of non-medical days; its own counts (180 of 232) give 78%, and the counts are
used here. In children, 22.8% of 171 were delayed, mostly by doctors' decisions (42.3%), planning (21.8%) and
consultation (14.1%) ([Srivastava 2009][sriv] [O]); no child was waiting for a facility.

**What the doctor's own work holds.** Of definite discharges with no order at the morning survey (261), the
reasons were rounding on everyone first (37%), staffing with the attending (31%) and other patients' non-urgent
needs (17%); mid-afternoon (55), paperwork (45%). Of 44 who could have gone the day before, 9 had no ride, 10
were too late in the day, and 15 did not want to leave ([Zoucha 2018][zoucha] [O]).

**Weekends.** Medical causes of delay were 1.49 times as likely at weekends; non-medical ones were not more
likely ([Carey 2005][carey] [O]).

**Insurance.** Medicare Advantage insurers refused 12% of requests for a nursing facility in June 2024 (0.4 to
23% by insurer); 18% of refusals were appealed and 95% of those overturned ([OIG 2026][oig] [O]).

**How sure.** That places and payers lead: high, since separate US studies 20 years apart agree. The shares: low.

## Q3. Who does the work, and how long it takes

- **Doctor:** 69.2 minutes (SD 41.2) spread over 3.7 hours: documents 32.8, the patient 13.5, other staff 10.8,
  arranging care 6.5, transit and waiting 5.7 (32 discharges, Toronto; [Sharma 2017][sharma] [OA]; M5's row).
- **Medicines list and prescription:** 19.4 minutes on medicine, 29.0 on geriatrics, 9.9 on general surgery; 3.4
  to 7.1 of it writing the prescription ([Meguerditchian 2013][meg] [O]). A pharmacist's draft took a median 3
  minutes and cut the wait for the prescription from 80 to 40 ([Soudah 2026][soudah] [O]).
- **Nurse:** median 22.5 minutes with the patient on the day (quartiles 15.5 and 30.0; 33 patients, two US
  hospitals; [Trivedi 2023][trivedi] [OA]). A US system's own time study gives 45 minutes for the admission and
  discharge processes, not separated; a remote nurse took 14.9 ([telenursing 2024][tele] [O]). The register's assumed 15 minutes
  (`ward_nursing_step_times`) looks low.
- **Therapist, case manager, social worker, pharmacy, transport booking:** not found.

**The wait dwarfs the work** wherever both are known: 80 minutes for 19 of reconciliation, 3.7 hours for 69
minutes of a doctor. That is a fact about queues and interruption, and the model should produce it, not draw it.

## Q4. From the order to the door

- **Interval.** 746 of 1,707 left within 2 hours, 612 in 2 to 4, 349 later ([Walker 2018][walker] [O]). We fit a
  lognormal, median 134 minutes, sigma 0.70, close to the register's 126 minutes and to the sigma of 0.7 that
  `discharge_arrangements` assumes. That row's median, 4 hours, runs from ready, not from the order.
- **Not the same everywhere.** A 32-bed ward of a US community hospital averaged 5 hours 6 minutes ([American
  Nurse 2023][an] [O*]); a Beirut hospital 2.2 hours, then 1.7 (17,054 patients; [El-Eid 2015][eleid] [O]).
- **Steps, with times.** Confirmed to medicines list 76 minutes, to prescription 80, to leaving 226 (Australia,
  65 patients; [Soudah 2026][soudah] [O]). Prescription to bedside 4.9 hours (US children; [Holtz 2020][holtz]
  [O]). Ride 120 to 156 minutes ([Jones 2022][jones] [OA]). Tennessee's Medicaid contract allows a ride 3
  hours in town and 4 elsewhere, from the request ([TennCare 2024][tenn] [O]).
- **Extras** at a Jordanian cancer hospital: controlled drugs 40% of patients, 43 minutes more; equipment 16%,
  134 minutes; clinic supplies 5%, 195 minutes ([Arafeh 2018][arafeh] [O]).
- **Time of day.** Order at median 11:50, departure 14:56, 918 definite discharges ([Zoucha 2018][zoucha] [O]). The share before
  noon is the register's `discharge_before_noon_rate` (13%); nothing here changes it.
- **In parallel or in turn?** The sources give each step from the order or from its own request, never a chain.
  The ride (about 2 hours) is about as long as the whole interval, so steps overlap: **do not add them up.**

## A correction to rows already held

`m2_discharge_order_to_departure` (and K2's scenario D9) has its two sources the wrong way round. The 126
minutes is the Syracuse veterans' hospital ([PMC4645910][syr] [O]); the 13:11 and 15:21 clock times, 130 minutes
apart, are the usual-rounds arm of the randomised trial ([PMC10874597][rct] [O]). The value stands.

## What the register already answers

`m2_discharge_order_to_departure` (median), `m2_discharge_waits_for_service` (65.1% waited for a service, UK, 83
patients), `discharge_lounge_dwell`, `pharmacy_verification_time` and `pharmacy_delivery_time` (ward medicines,
not medicines to take home), `discharge_before_noon_rate`, `discharge_hour_distribution`, `transport_response_time`.
From M5: `p6_avoidable_day_share`, `p6_ready_no_order_share`, `p6_doctor_time_per_discharge`.

## Verdict: getting home, the holds

**Part-sourced.** Sourced: how many are held for days and for how long, by destination; which causes lead; the
order-to-door interval and its spread; the ride; the doctor's and nurse's working time. Not sourced: each hold's share of all
discharges, the working time of everyone else, and any adult US time for medicines to take home or equipment.

## Not found

- **The share of all discharges each named hold affects.** Searched discharge-delay causes, avoidable days,
  medically ready, Pareto and order-to-exit studies. Every cause list counts delays, days or possible discharges.
- **Adult US turnaround for medicines to take home.** Searched meds-to-beds and bedside delivery: only children.
- **US share or time for home oxygen and equipment.** The California Hospital Association report is behind a
  member login; the other results were advocacy surveys.
- **How long an insurer or a facility takes to answer.** Searched prior authorisation and referral response; one
  trade summary gives a delay after refusal, but its source was not opened, so it is not used.
- **Working time** of a therapist's assessment, a case manager's referral, a social worker, a transport booking.
- **A consultant's sign-off:** no adult time, only how often it is named.
- **The Ragavan and Shaw study** named as a lead: two searches did not find it. **Selker 1989:** only
  search extracts and what Carey says of it; not used.
- A New Zealand thesis on causes after the order refused access; a Pittsburgh thesis and a Virginia project
  did not open. Brigham and Women's therapy response targets have moved and were not read.

## Assumptions it would need

1. Each hold's share of discharges (the starred column, or better, a draw by destination).
2. That the veterans' share holds for a community hospital with women and younger adults.
3. That causes recorded in one hospital's delays are the causes of the veterans' avoidable days.
4. Working time for a therapist, case manager and pharmacy: no source; label *Assumed*.
5. How holds overlap: which start at readiness, which at the order, which wait for another.

## Where restricted data would help

A hospital's own ready date, delay reason and order times, joined for every discharge. The Rochester system
records all three; its paper publishes regression effects, not the shares by cause ([PMC13660290][urmc] [O]):
against going home, a nursing facility added 41 hours after the ready date and assisted living 85.

## Sources opened

- [Lucas 2025][lucas] [O]: methods, table 3, limitations.
- [Carey 2005][carey] [O]: methods, results, discussion.
- [Zoucha 2018][zoucha] [O]: tables 1 to 3, results.
- [SHM Converge 2026, abstract 659][shm] [O]: the whole abstract; no hospital size or discharges given.
- [Roberts 2018][roberts] [O]: methods, results, discussion.
- [Walker 2018][walker] [O]: methods, results.
- [Srivastava 2009][sriv] [O]: results, table 2.
- [Journal of Brown Hospital Medicine 2022][brown] [O]: results, table 2.
- [Soudah 2026][soudah] [O]: results. [Meguerditchian 2013][meg] [O]: results.
- [Holtz Children's meds-to-beds, 2020][holtz] [O]: methods, baseline, results.
- [Arafeh 2018][arafeh] [O]: observations. [El-Eid 2015][eleid] [O]: methods, results.
- [Patel 2021, therapy turnaround][patel] [O]: therapy and imaging sections.
- [Vocke 2023, burn unit therapy][vocke] [OA].
- [OIG 2026][oig] [O]: the two-page summary, not the full report. [TennCare 2024][tenn] [O]: timing passages.
- [Telenursing cohort 2024][tele] [O]: abstract and duration results.
- [Trivedi 2023][trivedi] [OA]; [Sharma 2017][sharma] [OA]; [Jones 2022][jones] [OA]; [Alchaer 2026][alchaer] [OA].
- [Jerath 2020][jerath] [O*]; [American Nurse 2023][an] [O*].
- [Rochester ready dates 2026][urmc] [O], [Syracuse 2014][syr] [O], [rounding trial 2024][rct] [O]: re-read.

[lucas]: https://pmc.ncbi.nlm.nih.gov/articles/PMC12699839/
[carey]: https://pmc.ncbi.nlm.nih.gov/articles/PMC1490052/
[zoucha]: https://cdn.mdedge.com/files/s3fs-public/issues/articles/jhm013120816_0.pdf
[shm]: https://shmabstracts.org/abstract/standardized-physical-therapy-ordering-framework-and-early-recognization-of-discharge-delays-reduces-discharge-delays-by-50-a-multidisciplinary-innovation-in-hospital-throughput-2/
[roberts]: https://pmc.ncbi.nlm.nih.gov/articles/PMC6105065/
[walker]: https://www.ajmc.com/view/predictive-factors-of-discharge-navigation-lag-time
[sriv]: https://cdn.mdedge.com/files/s3fs-public/pdfs/journals/490_ftp.pdf
[brown]: https://bhm.scholasticahq.com/article/36593.pdf
[soudah]: https://pmc.ncbi.nlm.nih.gov/articles/PMC13369220/
[meg]: https://pmc.ncbi.nlm.nih.gov/articles/PMC3842651/
[holtz]: https://pmc.ncbi.nlm.nih.gov/articles/PMC7297402/
[arafeh]: https://pmc.ncbi.nlm.nih.gov/articles/PMC6035855/
[eleid]: https://pmc.ncbi.nlm.nih.gov/articles/PMC4554014/
[patel]: https://pmc.ncbi.nlm.nih.gov/articles/PMC8234441/
[vocke]: https://pmc.ncbi.nlm.nih.gov/articles/PMC10185168/
[oig]: https://oig.hhs.gov/documents/evaluation/11696/OEI-09-24-00331-highlights.pdf
[tenn]: https://www.tn.gov/content/dam/tn/tenncare/documents/HospitalDischargeFAQ.pdf
[tele]: https://pmc.ncbi.nlm.nih.gov/articles/PMC11027046/
[trivedi]: https://pmc.ncbi.nlm.nih.gov/articles/PMC10028544/
[sharma]: https://pubmed.ncbi.nlm.nih.gov/28349373/
[jones]: https://europepmc.org/article/MED/35617531
[alchaer]: https://europepmc.org/article/MED/41099388
[jerath]: https://pmc.ncbi.nlm.nih.gov/articles/PMC7683004/
[an]: https://myamericannurse.com/?p=354278
[urmc]: https://pmc.ncbi.nlm.nih.gov/articles/PMC13660290/
[syr]: https://pmc.ncbi.nlm.nih.gov/articles/PMC4645910/
[rct]: https://pmc.ncbi.nlm.nih.gov/articles/PMC10874597/
