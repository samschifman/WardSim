# N4 — Ward tests, critical values, and how a result reaches someone who can act

Track N4 of part 6, stage D (H130), under `../M/M0-protocol.md`. Questions a, b, c, d and k. Proposed numbers are in
`N4-register-rows.csv` (Pass `N4`, names `p6d_`).

## The answer in a paragraph

A US community ward patient has about **one blood count and one chemistry panel a day**, and blood is taken on about
**four days in five**. Between 30% and 40% of all draws fall between 04:00 and 07:00, but hospitals range from 7% to 69%. About **1%
of inpatient results are critical** at one US academic hospital with broad limits; a US community hospital of 529 beds
handles some 600 to 700 critical values a month, about **0.04 a bed-day**. The laboratory telephones, usually a **nurse** (65%),
within a **median of 5 minutes**; 1.6 to 3.4% take over an hour, and about 5% of calls were given up in 2002, mostly
for outpatients. Treatment is **ordered a median of 1.8 hours** after a telephoned critical potassium, sodium or
glucose. **No source times the step from nurse to doctor.** The 18.1 hours in M6 is real but is **not** about all
results, nor critical ones: it is out-of-range results in an Australian women's hospital.

Marks: **[O]** full text retrieved and the relevant parts read; **[OA]** abstract only. Pages were read through a
fetch tool that extracts what is asked for, not by eye. Abstracts marked [OA] were mostly read in the Europe PMC
record; the PubMed link is given because it opens for a reader.

## (a) Tests on the ward

| Finding | Value | Source |
|---|---|---|
| Blood counts per patient-day | 1.06 (SD 0.76) | [Corson 2015, four US community hospitals, hospitalist patients](https://cdn.mdedge.com/files/s3fs-public/pdfs/journals/jhm2354.pdf) [O] |
| Chemistry panels per patient-day | basic 0.68, with magnesium and phosphate 0.06, comprehensive 0.27: 1.01 in all (derived) | the same |
| All of these together | 2.06 (SD 1.40); 1.76 after a campaign | the same |
| Community teaching service, Florida, 2024 | count about 0.95; chemistry about 1 | [2026](https://pubmed.ncbi.nlm.nih.gov/43125536/) [OA] |
| Internal medicine, 982 patients | count 1.46; basic panel 0.91 | [Thakkar 2015](https://pubmed.ncbi.nlm.nih.gov/25696797/) [OA] |
| Toronto general medicine | count 0.39; electrolytes 0.36; creatinine 0.43 | [2020](https://cdn.mdedge.com/files/s3fs-public/issues/articles/jcom02706261.pdf) [O] |
| Hospital days with a haemoglobin test | 80.0% (one 66.0%, two 9.4%, three or more 4.7%) | [Rajkomar, UCSF, 86,859 days](https://escholarship.org/uc/item/5sh5b2j7) [O] |
| Draws per day of stay | median 0.8 (IQR 0.5–1.0); 4 per stay (2–8) | [GEMINI, 18 Ontario hospitals](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2846213) [O] |
| Any common test in the last 24 h / 48 h before discharge | 50.1% / 77.6% | [Tsega 2018, New York](https://cdn.mdedge.com/files/s3fs-public/Document/December-2017/jhm013010038.pdf) [O] |
| Draws taken 04:00–07:00 | 30.3%; hospitals 6.9–69.4% | GEMINI [O] |
| The same, non-urgent draws | "nearly four in 10" | [Yale news page](https://medicine.yale.edu/internal-medicine/cardio/news-article/inpatient-blood-draws-are-often-performed-during-sleep-hours-yale-study-finds/); the paper could not be opened |
| Non-ICU morning results ready by 07:00 | 36% before a redesign, 80% after | [Advocate Good Shepherd, 186 staffed beds](https://www.aha.org/system/files/hpoe/Case_Studies/AdvocateGoodShepard_LabTurnaround.pdf) [O] |
| Morning tests reported by the hospital's own deadline | 88.9% | [Novis 2000, 367 institutions](https://pubmed.ncbi.nlm.nih.gov/10747303/) [OA] |
| Orders per 1,000 encounters, tests ordered alone | prothrombin time 2,244; lactate 1,230; troponin 534 | [Xu 2019, Stanford](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2749559) [O] |
| Imaging per inpatient-day, veterans hospitals 1993–96 | national 0.19–0.21; two hospitals 0.26 rising to 0.36 and 0.48 | [Reiner 2000](https://pubmed.ncbi.nlm.nih.gov/10751482/) [OA] |
| CT per inpatient-day | 0.09–0.16 by age | [Boone 2008, UC Davis](https://pubmed.ncbi.nlm.nih.gov/18242530/) [OA] |

**Using them.**
- **The sources disagree by country, not by chance**: Toronto draws less than half what US wards do. Use the US community figures.
- A panel is one order and seven or more results. Keep the two counts apart.
- The rate falls towards discharge, so a flat daily chance puts too many tests on the last day.
- The hour of the round is a **hospital's custom**. No source gives its distribution, only a window's share: the hour is an assumption.
- Stanford's counts include intensive care and a tertiary case mix; do not carry them to our wards. Ward lactate and
  coagulation rates are assumptions.
- The register already holds the laboratory's own times (`lab_turnaround_by_test`, `lab_analysis_time`), and inpatient
  imaging's (`imaging_turnaround_inpatient`). The 07:00 share is a check on what they produce together.

## (b) How often results are abnormal or critical

### Critical

| Finding | Value | Source |
|---|---|---|
| Inpatient chemistry and haematology results that are critical | 0.96% (1,938 of 201,037); 0.44 per patient-day | [Kuperman 1998, a 726-bed Boston hospital](https://pmc.ncbi.nlm.nih.gov/articles/PMC61280) [O] |
| All results, another Boston hospital | about 0.25% | [CAP Today 2006](https://www.captodayonline.com/Archives/cover_stories/0906Critical_Values.html) [O] |
| Median of 121 laboratories | 2% | [CAP Today 2008](https://www.captodayonline.com/Archives/feature_stories/0208_Qprobe_sidebar.html) [O] |
| 11 tests, China, in- and outpatients | 0.96% | [Zhejiang 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3597596) [O] |
| US community hospital, 529 beds, 86 adult ICU beds | 600–700 critical values a month: 0.04 a bed-day (derived) | [Eight-hospital system, 2025](https://academic.oup.com/ajcp/article/163/1/97/7739679) [O] |
| Haemoglobin and potassium among critical results | 25.6% and 24.0% | [Siriraj, Thailand](https://pubmed.ncbi.nlm.nih.gov/40489494/) [OA] |

Per 1,000 patient-days at the first hospital: platelets under 40, 45.6; white cells under 1.5, 39.4; glucose over 400,
14.2; **potassium over 6.0, 10.6; under 2.5, 1.4**; sodium over 160, 1.0; under 115, none.

**Traps.**
- **0.44 a day is not a ward figure.** It includes intensive care and cancer care, and 601 of the 1,938 are blood gases. The community
  hospital's 0.04 is ten times lower, with narrower limits and most repeats not called. We propose 0.05 for wards, as an **assumption** and only as a check on what the
  patient model produces.
- The table's rates imply 5,200 patient-days; the text's census (340 for 13 days) gives 4,420. The potassium rate may be 12.4, not 10.6.
- The 2025 paper gives beds and volume in separate places and does not link them outright, nor say which patients are counted.

### Repeats

In the Chinese study 30,400 critical values came from 14,444 patient-and-test pairs. So **52% were not the first**
(derived): potassium 35%, sodium 55%, platelets 63%, white cells 69%, glucose 19%. The paper's own "repeat rate" (36.6% overall, 29.1%
for potassium) is something else: the share of pairs that repeat. The median gap for potassium was 17 hours. At
Boston 23% of alerts (131 of 560) were left out as repeats ([Kuperman 1999](https://pmc.ncbi.nlm.nih.gov/articles/PMC61393/) [O]).

Most of 15 North American laboratories limit calls for repeats. One that does not call again within 24 hours would make **11 to
155% more** calls, by test, if it did ([2021](https://pubmed.ncbi.nlm.nih.gov/33582795/) [OA]). In 2002, 71.4% had no policy.

### Limits US hospitals use

Medians of 50 US hospitals' lists, 2024 ([Shah 2025](https://www.mdpi.com/2075-4418/15/5/604/html) [O]):

| Test | Low (range) | High (range) | On how many lists |
|---|---|---|---|
| Potassium, mmol/L | 2.8 (2.5–3.0) | 6.0 (5.9–7.0) | 96% |
| Sodium, mmol/L | 120 (119–125) | 160 (153–165) | 98% |
| Haemoglobin, g/dL | 6.0 (5.0–7.0) | 20.0 (19.0–22.5) | 96% |
| Lactate, mmol/L | – | 4.0 (2.0–8.0) | 62% |
| Creatinine, mg/dL | – | 7.5 (2.0–10.0) | **12%** |
| Glucose, mg/dL | 50 (39–60) | 500 (399–1000) | 100% |
| Platelets, ×10⁹/L | 20 (10–50) | 1000 (600–1000) | 96% |
| White cells, ×10⁹/L | 1.4 (0.5–2.0) | 50 (25–150) | 84% |

**Most hospitals do not telephone a high creatinine at all.** A fall in haemoglobin that stays above 6 is not telephoned either.

### Abnormal

| Test | Outside the range | Source |
|---|---|---|
| Sodium on admission | low 17%, high 1.4% | [Mayo, 60,944 adults](https://pubmed.ncbi.nlm.nih.gov/31219584/) [OA] |
| Haemoglobin, first of the day | median 10.7 (IQR 9.4–12.1): about three in four below 12 (derived) | UCSF [O] |
| Anaemic on admission | 33% New Zealand; 67% Lisbon, older | [2012](https://pubmed.ncbi.nlm.nih.gov/21790925/), [2017](https://pubmed.ncbi.nlm.nih.gov/28885736/) [OA] |
| Not anaemic on admission, then became so | 74% of 188,447 | [Koch 2013, ten US hospitals](https://pubmed.ncbi.nlm.nih.gov/23873739/) [OA] |
| Tests ordered alone | lactate 71%, troponin 67%, sodium 43%, potassium 88% (derived) | Xu 2019 [O] |

The last row is for tests somebody suspected; a potassium ordered alone is usually a recheck. **Not for panels.** For potassium, creatinine, glucose, white cells and
platelets on routine ward panels nothing usable was read: the row is assumed.

## (c) Who is told, and how fast

| Finding | Value | Source |
|---|---|---|
| Result known to someone told, inpatients and ED | median 5 min; laboratories' IQR 1.5–8; 56.5 min from the sample | [Valenstein 2008, 121 laboratories, 3,545 calls](https://pubmed.ncbi.nlm.nih.gov/19061281/) [OA] |
| The same | about 6 min inpatients, 14 min outpatients | [Howanitz 2002, 623 institutions, over 13,000 values](https://pubmed.ncbi.nlm.nih.gov/12033953/) [OA] |
| One 1,100-bed US hospital, inpatients | median 12 min (IQR 6–22), later 10 (5–18) | [JALM 2021](https://academic.oup.com/jalm/article/6/4/985/6255453) [O] |
| One 480-bed US hospital, bands | ≤10 min 74.8%; –20 11.5%; –30 8.9%; –60 3.3%; over 60 1.6% | [Augusta 2020](https://academic.oup.com/labmed/article/51/1/e6/5550244) [O] |
| Over 60 min | 3.4% of all; 2.5% of inpatient calls (derived); after a redesign 1.3% of all | JALM 2021 [O] |
| Inpatient calls taken by a nurse | 65% | Howanitz [OA] |
| First reached a licensed caregiver; read back | 89%; 96% | CAP Today 2008 [O] |
| **Calls given up** | slightly over 5%, the largest share for outpatients | Howanitz [OA] |
| No sign in the chart that anyone knew | 13% (13 of 99) and 15% (19 of 124) | Kuperman 1998 [O]; [LDS Hospital 1993](https://pubmed.ncbi.nlm.nih.gov/8130460/) [OA] |
| Median delay to a note in the chart | 2.6 h (IQR 0.9–6.3) | Kuperman 1998 [O] |

**Using them.** The Q-Probes leads were found, but only as abstracts and trade reports; no paper was open. CAP Today prints 4 minutes and
the abstract 5. **Told is not acted on**: these clocks stop when the ward, or the doctor where policy says so, takes the
call. The nurse-to-doctor step is an assumption (median 10 min). Not every hospital rings the ward: at the 1,100-bed
hospital the doctor is tried first and the nurse after two tries or 30 minutes. The Q-Tracks abstract ([2007](https://pubmed.ncbi.nlm.nih.gov/17227122/)) gives
no rate of undocumented calls; those fell where clerks could not take them.

## (d) The 18.1 hours

**The full paper was opened and read**: [Georgiou 2014, JAMIA](https://pmc.ncbi.nlm.nih.gov/articles/PMC4215041) [O].

- **It is a median**, from report available to acknowledged in the system. The mean is 1 day 15 h.
- **It is not all results.** Numeric results in the normal range acknowledged themselves and were left out. It covers 26,675
  inpatient laboratory results. For 679 imaging results the median is 1 day 18 h.
- **It is not critical results.** Dangerous ones are still telephoned.
- **The setting is a 249-bed women's hospital in Brisbane**, mostly obstetric, in the system's first years (August 2011 to August 2012).
- 60% were acknowledged within 24 h; 19.2% took over 3 days (18.8% in another of its tables); 1.1% over 10 days. Friday's were worst: 34.4% over 3 days.
- First **seen** after a median of 3 h (mean 19.1 h); seen to acknowledged, median 7 minutes, mean 20.1 h.
- The paper's counts do not quite add up (28,077 less 728 is not 27,354).

**Advice.** M6 calls it "laboratory results"; that needs "out of range, women's hospital". It can stand as context, or as the slow
end for results nobody telephones. For our wards prefer **3 h to first seen** over 18.1 h to acknowledged: the latter is
partly paperwork. Do not use either for a critical value.

## (k) When nobody answers

| Step | Time | Where |
|---|---|---|
| Second try | 15 min | JALM 2021 [O] |
| Passed to a second line, which tries for 2 h | 15 min | Eight-hospital system [O] |
| Nurse or back-up instead of the doctor | 30 min, or two failed tries | JALM 2021 [O] |
| Paged alert: the ward's screen turns red; then an operator rings the ward | 15 min; 30 min | Boston trial, in [the CDC-sponsored review](https://pmc.ncbi.nlm.nih.gov/articles/PMC4518392/) [O] |
| On-call laboratory doctor | 60 min; or after two tries; or after the 2 h | JALM 2021; Augusta; eight-hospital system [O] |
| Attending pathologist, then service chief, then chief medical officer | rarely | Augusta [O] |

**How often.** About **10%** of calls in seven hospitals of one system were not completed in 15 minutes; 25% in an eighth, a community
hospital, which fell to 9–14% once each unit had one telephone for it. Teaching the staff helped only briefly (18%). Of
calls that took over an hour elsewhere, 48% were because the escalation was not used, 26% because no one could be found, and 15%
because the first call was late.

**When the result is not critical**, Brisbane's system waits 3 days, then goes to the unit's doctor (day 4), unit
support (5), unit director (7) and divisional director (10) [O].

These are the laboratory's escalations. **How often a ward nurse goes up her own line after telling a doctor was not found here**; tracks M2 and L3 cover it
for a worsening patient. `m2_alert_unacknowledged`, `m2_alert_no_followup` and `m2_alert_dual_recipient_or` (US veterans hospital) already hold what happens to electronic alerts.

## Result to treatment

| Finding | Value | Source |
|---|---|---|
| Telephoned critical sodium, potassium, glucose, to **order** | median 1.8 h (IQR 0.5–4.0); over 5 h 17.9% | Kuperman 1998, 56 results [O] |
| Worrying but not telephoned | median 2.8 h (0.8–6.1); over 5 h 39.5% | the same, 43 results [O] |
| Trial, usual care | median 1.6 h, mean 4.6 h; telephoned only 1.1 h | Kuperman 1999 [O] |
| Trial, doctor paged as well | median 1.0 h, mean 4.1 h | the same [O] |
| Toronto medicine wards, usual care / paged | 39.5 min (IQR 7–104.5) / 16 min (2–141); p = 0.33 | [Etchells 2010](https://pubmed.ncbi.nlm.nih.gov/20351157/) [OA] |
| High potassium to first treatment | mean 2.1 h at 6.5 or more; 2.8 h below | [Acker 1998](https://pubmed.ncbi.nlm.nih.gov/9570179/) [OA] |
| Treatment had begun before the result | 32% (47 of 146) | Kuperman 1998 [O] |
| Red cells ordered to started | mean 135 min | [India 2018](https://pubmed.ncbi.nlm.nih.gov/30662219/) [OA] |

**Traps.** The clock stops at the order, not the dose. Repeats, spurious results, patients already treated and those not
for resuscitation were left out, so these are times for **new** problems. The main sources are from the 1990s. A lognormal through 1.8 h and its quartiles
(sigma 1.54) puts 25% beyond 5 hours where 18% was seen. The 1.8 against 2.8 h is p = 0.07, not proof that telephoning works.
For lactate no time from result was found; for ward sepsis to antibiotics see `m2_night_response_effect` (2.7 h by day, 8.3 h by night).

## Not found

- Time from the nurse being told to the doctor being told, or to a named person's acknowledgement on an adult ward in the US.
- Critical results on wards alone. A search extract gave a Boston split between intensive care and other beds
  (Am J Clin Pathol 2006); the full paper is behind a paywall, so nothing is taken from it.
- Critical shares per test (as a share of that test's results) for any test here.
- Abnormal shares on routine panels for potassium, creatinine, glucose, white cells and platelets.
- Tests on admission; the hour-by-hour curve of ward draws; ward rates of lactate, coagulation and troponin.
- Imaging per ward patient-day in this century.
- Haemoglobin result to transfusion order; lactate result to treatment.
- An inpatient share of abandoned calls.

Searched: Q-Probes and Q-Tracks, critical and panic values, repeat critical, escalation, acknowledgement, time to treatment (hyperkalaemia, transfusion,
sepsis), tests and imaging per patient-day, morning draw and results, share abnormal. PubMed, Springer, Thieme and later in the session PubMed Central showed bot checks or refused; these were not worked round.
PubMed Central papers cited as [O] were read before that; second looks at two of them (Kuperman 1998, Georgiou 2014) were refused.

## Assumptions the model needs

Rows starting `ASSUMPTION:`: the hour of the morning round and its share of routine tests; tests at admission; ward lactate and
coagulation rates; the ward's critical rate (a check); abnormal shares for five tests; nurse to doctor. Two more are inside sourced rows:
the spread of the call time, and 1% of ward calls given up.
