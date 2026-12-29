# M5 — Ready, recorded, and what comes of going too soon

Track M5 of phase H104 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`), under `M0-protocol.md`.
Proposed numbers are in `M5-register-rows.csv` (Pass `M5`, names `p6_`).

## The answer in a paragraph

The one validated rule for "fit to go" is the pneumonia rule: temperature, pulse, breathing, systolic
pressure and oxygen all inside set limits over the last 24 hours, eating, and thinking as usual. **About one
US medical patient in five (18.7%) leaves with at least one sign outside those limits**: 16.1% with one,
2.3% with two, 0.3–0.4% with three or more. Death or readmission within 30 days rises with the count:
**12.8%, 16.9%, 21.2%, 26.0%** (adjusted odds 1.3, 1.7, 1.7 against none). Most of that is death (adjusted
odds 2.1, 3.3, 3.9); **the effect on readmission alone is small (1.2, 1.4, 1.4) and two of the three studies
that looked did not find it**. All are observational. **No study gives the effect at 7 days.** Of all stays, 5.0% are
readmitted within 7 days and 13.9% within 30; about 15% of 30-day readmissions fall on days 0–3, 34% by day
7, 63% by day 15. Physicians reviewing readmissions judged "discharged too soon" in about 8%, and about
**72% of those came back within 7 days**. Readiness is acted on late in two ways: hours within the day (at the
morning survey 83% of patients who were definitely going had no order; the median order was at 11:50), and,
less often, days (17.9% of veterans' stays held at least one avoidable day). A ready date is never recorded
in 34% of discharges, and an expected date entered on the first day is right 22.7% of the time.

Source marks: **[O]** full text read; **[OA]** abstract only; **[O*]** full text read through a page-reading
tool that returned the figures asked for, not the page itself: the independent check should look at these
first.

## Q1. What makes a ward patient fit to go

### The rule

| Sign, over the 24 h before leaving | Halm 2002 [OA], pneumonia | Nguyen 2017 [O*], all medical | Sharma 2025 [O], pneumonia |
|---|---|---|---|
| Temperature unstable at | > 37.8 °C | ≥ 37.8 | ≥ 37.8 |
| Pulse | > 100 | ≥ 100 | ≥ 100 |
| Breathing rate | > 24 | > 24 | > 24 |
| Systolic pressure | < 90 | ≤ 90 | ≤ 90 |
| Oxygen saturation | < 90% | < 90% | < 90% |
| Cannot keep up eating and drinking | yes | not measured | not measured |
| Mental state abnormal | yes | not measured | not measured |

The US pneumonia guideline describes the same seven, without cut-offs: vital signs resolved, "ability to eat,
and normal mentation" (Metlay 2019 [O]). It uses them to decide how long to give antibiotics, not when
to send home.

- **COPD** (Cai 2014 [O], a Chinese consensus repeating the international GOLD criteria): short-acting
  inhaler no more than every 4 hours; walks across the room if walked before; eats and sleeps without often
  waking breathless; clinically stable 12–24 h; blood gases stable 12–24 h; understands the medicines;
  follow-up and home care arranged; patient, family and doctor confident. Consensus, not validated.
- **Bowel surgery** (Fiore 2012 [OA], 15 experts, three rounds): eating, bowel working, pain controlled by
  mouth, moving and self-caring, no complication or untreated problem.
- **Heart failure** (Salah 2026 [OA], expert opinion): decongestion confirmed. No cut-off in the abstract.

**Proposed for the build:** fit when all five signs have been inside Nguyen's limits for 24 h (range
12–24 h), the patient eats, is alert or at the usual state, and needs nothing only a ward gives. The five
limits are High for pneumonia and Medium for others; the 24 h is the window the studies looked back over,
not a tested waiting time.

**Three cautions.** (1) The studies took the *worst* reading in the window, so some of the 18.7% may have
been normal at the door. (2) The rule and NEWS2 (`../L/L1-early-warning.md`) are not the same
thing: a pulse of 105 breaks the rule and scores only 1; 37.9 °C breaks it and scores 0. A patient can
be unfit at a low score. (3) A low saturation or fast pulse may be the patient's usual (track M2); the
studies did not separate these, and Sharma says so for home oxygen.

### How often patients leave unstable

| Study | Patients | Any | 1 | 2 | 3+ |
|---|---|---|---|---|---|
| Nguyen 2017 [O*], six north Texas hospitals, five of them community, 2009–10 | 32,835 medical | 18.7% | 16.1% | 2.3% | 0.3–0.4% (96) |
| Halm 2002 [OA], four hospitals | 680 pneumonia | 19.1% | – | – | – |
| Sharma 2025 [O], two Australian hospitals | 3,984 pneumonia | 20.4% | 16.5% | 3.3% | 0.6% |
| Robinson 2019 [O*], one US 507-bed hospital, last signs | 1,781 medical | 13% | 12% | 1% | 0 |

Sharma's columns are derived (657, 133 and 23 of 3,984). Nguyen by sign: pulse 10.4%, systolic 4.0%,
saturation 3.2%, breathing 2.5%, temperature 1.5%. **High.**

## Q2. How late readiness is seen, recorded and acted on

**Within the day** (Zoucha 2018 [O], five US hospitals, doctors asked at about 8:00, 12:00 and 15:00):

- Patients called "definite" discharges and still without an order: 261 of 314 (83%) in the morning, 181 of
  608 (30%) at noon, 55 of 461 (12%) at 15:00.
- Morning reasons (more than one allowed): rounding on everyone first 37%, needing to present to the senior
  doctor 31% (43% on teaching teams, 1% on others), non-urgent issues of other patients 17%, paperwork 13%.
  By 15:00: paperwork 45%, other discharges 31%, arranging follow-up 25%.
- Order at a median 11:50 (IQR 10:35–13:45); gone at 14:56 (13:05–16:50).
- Only 314 of the 949 ever "definite" were so by the morning. Of the 314, the doctors thought 44 (14%) could
  have gone **the day before**: patient unwilling (15), too late in the day (10), no ride (9).
- 91% of "definite" discharges went that day; 48% of "possible" ones became definite by 15:00, so a doctor's
  "possible" is close to a coin toss.

In a trial with 59 hospitalists and 4,437 patients, seeing leavers first did not move the order (13:03
against 13:11, p = 0.11) or the departure (Burden 2023 [OA]). Zoucha's 43–58 minute differences between
teams are an association.

**Days.**

- Pneumonia, 686 patients in the 1990s: 65–86% stayed more than a day after reaching stability, by
  definition used (Halm 1998 [OA]). Old, and stays are now shorter: an upper bound.
- US veterans' hospitals, 252,785 medical stays in the last year before the pandemic: 17.9% had at least one
  avoidable day (home 12.8%, home with services 17.4%, facility 44.3%); mean 0.64 days a stay (Lucas 2025
  [O]). Judged by nurse reviewers against InterQual criteria, some of it imputed between reviews.
- London, 83 patients: medically fit on 26.9% of 888 days; 48% had their discharge delayed (Hendy 2012 [O*];
  the register already uses it, `m2_discharge_waits_for_service`).

**Recorded.** The register's `m2_readiness_recorded_timing` answers this: a medically-ready date is
entered before the order in 57%, only after it in 4%, never in 34% (96,415 visits; source re-opened [O*]).
It varies from 25% to 47% never entered between the four hospitals. The *reason* for a hold is recorded far
less: on one US medical ward 1.7% of discharges past the ready date had one, rising to a peak of 24% after
two years' work (Bana 2026 [OA]).

**Expected date.** Entered within 24 h of admission it equals the actual date in 890 of 3,917 stays (22.7%;
Piniella 2023 [O], one Boston hospital; 45% of stays had such an entry and qualified). It gets about 0.67
days better for each day nearer to discharge (Henry 2021 [O*], 304,802 entries). No source opened gives the
share right the day before.

**Who chases what.** No source counts holds nobody chases, or how often rounds find one. The nearest fact is
Zoucha's: the commonest reason a ready patient waits is that the doctor is with someone else.

## Q3. Returns

### How many

| Per 100 stays | 7 days | 30 days | 7-day share of the 30 |
|---|---|---|---|
| All stays | 5.0 | 13.9 | 36.1% |
| Heart failure | 7.4 | 23.2 | 32% |
| COPD | 6.1 | 20.1 | 30.5% |
| Sepsis | 6.7 | 18.5 | 36.0% |
| Heart attack | 6.1 | 14.2 | 43.0% |

HCUP SB 230 [O], US, 27.7 million stays, 2014, planned and unplanned; still 13.9 in 2020 (HCUP SB 304 [O]).
Heart failure's 32% is derived. Pneumonia is not in the brief's table. The register's
`readmission_30d_by_condition` (CMS, unplanned, Medicare) stays the 30-day figure by condition; this adds
the 7-day split. **High.**

**Emergency visits without admission:** 97.5 per 1,000 discharges in 30 days, beside 147.6 readmissions;
35.3% of the visits and 31.9% of the readmissions fall within 7 days (Vashi 2013 [O*], 5.0 million stays, three
states, 2008–09). That is about 34 visits and 47 readmissions per 1,000 in 7 days (derived).

### What instability adds (30 days)

| Unstable signs | Death or readmission | Adjusted odds, either | Death | Readmission |
|---|---|---|---|---|
| 0 | 12.8% | 1 | 1 | 1 |
| 1 | 16.9% | 1.3 (1.2–1.4) | 2.1 (1.7–2.6) | 1.2 (1.1–1.4) |
| 2 | 21.2% | 1.7 (1.4–2.0) | 3.3 (2.3–4.9) | 1.4 (1.2–1.7) |
| 3+ | 26.0% | 1.7 (1.0–2.8) | 3.9 (1.7–9.1) | 1.4 (0.8–2.3) |

Nguyen 2017 [O*], retrospective cohort. Rates are crude, odds adjusted.

| Other study | Design | Finding |
|---|---|---|
| Halm 2002 [OA] | prospective cohort | either outcome 10.5% (none), 13.7% (one), 46.2% (two or more); adjusted OR 1.6 (1.0–2.8) for any, 5.4 (1.6–18.4) for two or more |
| Sharma 2025 [O] | retrospective cohort | either 19.8% (none) against 30.5% (any), OR 1.73 (1.42–2.09); death OR 3.70 (2.73–5.00); **readmission OR 1.16 (0.93–1.44), not significant** |
| Capelastegui 2008 [OA] | prospective cohort, 870 pneumonia | weighted score of 2 or more: death hazard 5.8 (2.5–13.1) |
| Robinson 2019 [O*] | retrospective cohort | readmitted 24.9% (none) against 30.3% (any), p = 0.08 (rates derived); C statistic 0.52, **no useful prediction** |

What the build may and may not say:

- Most of the unstable do **not** die or return: even with two or more signs only 21.7% do (likelihood
  ratio 1.8).
- Nearly all returns are of stable patients. By Nguyen's crude rates the excess over the stable rate is
  about 6.5% of all deaths and readmissions (derived), about 0.9 per 100 discharges.
- None shows that waiting would have prevented the event; Nguyen says this outright. Making a held patient
  safer by holding is an **assumption**.
- The 7-day effect is **not found**. Proposed: the 30-day adjusted odds applied to 7 days, marked Assumed.

### "Too soon" as judged by people

- 822 readmissions, ten US academic hospitals: judged discharged too soon in 16.3% of those back within 7
  days (301) and 3.7% of those back on days 8–30 (521) (Graham 2018 [O*]). Derived: 8.3% of all, 72% of
  them within 7 days. Reviewers knew the timing, which inflates the contrast.
- 1,000 readmissions, twelve US academic hospitals: too soon in 81 (8.1%, summed from the two groups);
  26.9% of all readmissions judged preventable (Auerbach 2016 [O*]). The two draw on the same collaboration
  and overlapping cases: count them as one source.
- At 13.9 per 100 this is about 1.1 readmissions per 100 discharges (derived), close to the 0.9 above by a
  different route.

### Time to return

| Share of 30-day readmissions by | day 3 | day 7 | day 15 | median |
|---|---|---|---|---|
| Heart failure (329,308) | 13.4% | 31.7% | 61.0% | 12 d |
| Heart attack (108,992) | 19.1% | 40.1% | 67.6% | 10 d |
| Pneumonia (214,239) | 15.3% | 33.6% | 62.6% | 12 d |
| The three together | 15.0% | 33.7% | 62.6% | – |

Dharmarajan 2013 [O*], US Medicare 2007–09; days 0–15 and medians are the paper's, the rest derived from
its counts. The daily risk is highest on day 2 or 3 and falls slowly, not in a spike: heart failure 1.17% on
day 7, 0.92% on day 15, 0.67% on day 30; pneumonia 0.86%, 0.65%, 0.44% (Dharmarajan 2015 [O]). **High** for
over-65s.

**Proposed:** ordinary returns drawn from cumulative 0.15 (day 3), 0.36 (day 7, all stays), 0.63 (day 15), 1
(day 30). Too-soon returns: 0.72 by day 7. A run shorter than 30 days sees only part of either.

## Q4. Discharge before noon

The register's `discharge_before_noon_rate` (13%, 5–20%) stands: 16.9% at one US academic centre (Rajkomar
2016 [OA], 38,365 stays) and 19.0% between 8:00 and 12:00 in seven Ontario hospitals (Kirubarajan 2021 [OA],
189,781) sit inside it. A bundle on two New York wards took it from 11% to 38% (Wertheimer 2014 [OA]).

| Effect | Finding |
|---|---|
| On stay | none in Ontario (ratio 1.000, 0.996–1.000); longer stay in two single centres (adjusted OR 1.04 (1.00–1.09), and 1.26 (1.18–1.35) for medical patients; Rajkomar; Rachoin 2020 [OA]), shorter for surgical patients (0.78) in the second; observed-to-expected 1.06 to 0.96 in New York, before and after a bundle |
| On emergency stay | none in Ontario (0.999, 0.997–1.000) |
| On readmission | none in Ontario; 14.3% to 13.1%, not significant, in New York |

The largest and only multi-hospital study finds nothing; benefits come from before-and-after bundles, as a
2024 review argues (Dunn 2024 [O]). **The build should give an early hour no benefit of its own**: only the
freed bed counts. A target on the hour can also be met by keeping someone overnight.

## Q5. What coordinating a discharge costs

- Trainee doctors, 32 discharges, two Toronto hospitals: 69.2 minutes (SD 41.2) of work each, spread over 3.7
  hours; 32.8 on documents, 13.5 with the patient, 10.8 with other staff, 6.5 arranging follow-up, 5.7
  walking and waiting; interrupted 5.5 times, 8.7 task switches (Sharma A 2017 [OA]). **Medium**; a US
  hospitalist without trainees may be quicker.
- Ward nurses, 36 US units: 86 minutes of a 10-hour shift on care coordination of every kind (Hendrich 2008
  [O*]). Discharge is not separated out.

## Verdict

**Part-sourced.**
- Sourced: the rule, the share leaving unstable, 30-day outcomes, returns at 7 and 30 days, time to return,
  the order's lateness, recording, the expected date, the effect of an early hour.
- Not sourced: the 7-day effect of instability, whether holding prevents harm, holds nobody chases, what
  rounds find.

A real record separates the stable from the unstable only weakly as to who comes back.

## Not found

- **Return within 7 days by stability at discharge.** Searched PubMed, Europe PMC and the web for vital signs
  or early-warning score at discharge with 7-day outcomes; only 30-day ward studies and intensive-care ones.
- **Hours from being clinically fit to anyone seeing it**, in adults.
- **The share of holds nobody chases, and how often rounds find one.** Searched rounds with barriers.
- **Expected date right the day before**, or how often wrong early against late.
- **Nurse or case-manager minutes per discharge.**
- **A validated rule for sepsis, heart failure, hip fracture or appendicitis.** Only consensus was seen;
  hip fracture and appendicitis were not searched one by one.
- **Could not open:** the European abstract on keeping to COPD discharge criteria (403), so its figures, seen
  only in a search extract, are not used; full text of Halm 1998 and 2002 and the noon studies.

## Assumptions it would need

1. The adjusted 30-day odds hold at 7 days.
2. Holding an unstable patient until stable brings the risk down to the stable patient's (the most generous
   reading; range from no effect to all of it).
3. The rule, tested in pneumonia and general medicine, applies to surgical patients with bowel function, pain
   control and movement added.
4. The 24 h window; and that a patient's documented usual state, where there is one, replaces a limit.

## Where restricted data would help

MIMIC-IV would give signs at discharge against return by day, hence the 7-day odds, and hours from the last
unstable reading to the order. Its readmissions are to one hospital only.

## Sources opened

| Source | Read |
|---|---|
| Halm 2002, Arch Intern Med, https://pubmed.ncbi.nlm.nih.gov/12038946/ | [OA] |
| Halm 1998, JAMA, https://pubmed.ncbi.nlm.nih.gov/9600479/ | [OA] |
| Nguyen 2017, J Gen Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC5215152/ | [O*]; abstract read directly |
| Sharma Y 2025, J Clin Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC12347774/ | [O] |
| Robinson 2019, Clin Med Res, https://pmc.ncbi.nlm.nih.gov/articles/PMC6886897/ | [O*]; abstract read directly |
| Capelastegui 2008, Chest, https://pubmed.ncbi.nlm.nih.gov/18490403/ | [OA] |
| Metlay 2019, ATS/IDSA guideline, https://pmc.ncbi.nlm.nih.gov/articles/PMC6812437/ | [O], the passages on stability |
| Cai 2014, AECOPD consensus, https://pmc.ncbi.nlm.nih.gov/articles/PMC4008287/ | [O], the discharge section |
| Fiore 2012, Dis Colon Rectum, https://pubmed.ncbi.nlm.nih.gov/22426265/ | [OA] |
| Salah 2026, J Card Fail, https://pubmed.ncbi.nlm.nih.gov/41027508/ | [OA] |
| HCUP SB 230, https://hcup-us.ahrq.gov/reports/statbriefs/sb230-7-Day-Versus-30-Day-Readmissions.jsp | [O] |
| HCUP SB 304, https://hcup-us.ahrq.gov/reports/statbriefs/sb304-readmissions-2016-2020.jsp | [O], findings |
| Vashi 2013, JAMA, https://pmc.ncbi.nlm.nih.gov/articles/PMC3598620/ | [O*]; abstract read directly |
| Dharmarajan 2013, JAMA, https://pmc.ncbi.nlm.nih.gov/articles/PMC3688083/ | [O*]; abstract read directly |
| Dharmarajan 2015, BMJ, https://pmc.ncbi.nlm.nih.gov/articles/PMC4353309/ | [O], results |
| Graham 2018, Ann Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC6247894/ | [O*]; abstract read directly |
| Auerbach 2016, JAMA Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC6900926/ | [O*]; abstract read directly |
| Zoucha 2018, J Hosp Med, https://cdn.mdedge.com/files/s3fs-public/issues/articles/jhm013120816_0.pdf | [O] |
| Burden 2023, J Hosp Med, https://pubmed.ncbi.nlm.nih.gov/36797598/ | [OA] |
| Lucas 2025, BMC Health Serv Res, https://pmc.ncbi.nlm.nih.gov/articles/PMC12699839/ | [O] |
| Hendy 2012, https://pmc.ncbi.nlm.nih.gov/articles/PMC4952118/ | [O*] |
| Ready-date study, https://pmc.ncbi.nlm.nih.gov/articles/PMC13660290/ | [O*], table 1 |
| Bana 2026, Am J Med Qual, https://pubmed.ncbi.nlm.nih.gov/42554249/ | [OA] |
| Piniella 2023, J Med Syst, https://pmc.ncbi.nlm.nih.gov/articles/PMC10175905/ | [O] |
| Henry 2021, J Med Syst, https://pmc.ncbi.nlm.nih.gov/articles/PMC8696264/ | [O*]; abstract read directly |
| Wertheimer 2014, https://pubmed.ncbi.nlm.nih.gov/24446232/ | [OA] |
| Rajkomar 2016, https://pubmed.ncbi.nlm.nih.gov/26717556/ | [OA] |
| Rachoin 2020, https://pubmed.ncbi.nlm.nih.gov/32835466/ | [OA] |
| Kirubarajan 2021, https://pubmed.ncbi.nlm.nih.gov/34129483/ | [OA] |
| Dunn 2024, https://pmc.ncbi.nlm.nih.gov/articles/PMC11613578/ | [O] |
| Sharma A 2017, Intern Emerg Med, https://pubmed.ncbi.nlm.nih.gov/28349373/ | [OA] |
| Hendrich 2008, https://pmc.ncbi.nlm.nih.gov/articles/PMC3037121/ | [O*] |
