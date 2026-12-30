# N6 — Trouble only the laboratory shows, what delay costs, what the record already knew, and sign-out

Track N6 of part 6, stage D (H130). Questions h, i and j. Proposed numbers are in `N6-register-rows.csv`
(Pass `N6`, names `p6d_`). How often tests are drawn, are critical and are answered is in `N4`.

## The answer in a paragraph

New kidney injury is common in hospital (about **8 to 10 per 100 admissions**) and mostly mild. High
potassium (6.0 or more at any time) is about **1.3 per 100**, a major bleed **0.6** and any clinically relevant
bleed **2.4 to 3.9**. **No source was found that gives, by kind, how many hours the laboratory leads the vital
signs.** The nearest facts are the 10.7 h (mean) between a potassium peak and the test before it, and
11.9 h between tests and an emergency-team call. **An hourly cost of delay exists for sepsis only**, and
mostly from emergency departments; for bleeding there is one three-hour cut, for potassium a comparison of corrected with not
corrected, and for kidney injury alerts alone did nothing. Chronic kidney disease moves potassium by about 0.4 mmol/L
and haemoglobin by much more. **A rate of wrong statements in sign-out does exist, for medicines**:
about **7 to 8% of the medicines written on a sign-out are not in the chart**. Half of printed sign-outs are out of
date in **6 hours** at night.

**How this was read.** **[O]** full text was served; **[OA]** abstract only. Pages were read
through a fetch tool that answers questions about a page, not line by line, so table values should get
an independent check before a decision rests on them. Several search lists were cut off, so "not found" means not found in what was
searched. Percentages marked *derived* are ours.

## (h1) How often it develops

| Kind | Figure | Denominator and place | Source |
|---|---|---|---|
| Kidney injury arising in hospital | 55.9% of 6,477 episodes, so **8.3 per 100** *(derived)* | 43,791 admissions, one Melbourne hospital, 2018–19 | [Bendall 2023](https://pubmed.ncbi.nlm.nih.gov/35491485/) [OA] |
| The same | 10.1 per 100 | 34,570 patients, University of Minnesota authors | [Zhang 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8861756/) [OA] |
| Any kidney injury, on arrival or later | 13.4 per 100 | US veterans' admissions | [Tomašev 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6722431/) [O] |
| Audit of general wards, new injury | 222 of 32,381, 0.7 per 100 *(derived)*; median day 2 (IQR 1–3); stage 1 in 92% | admissions with two or more creatinines, one Australian hospital | [Tso 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9159216/) [O] |
| Stages, all episodes | 1: 77%; 2: 15%; 3: 8% | arrival and hospital together | Bendall [OA] |
| Highest potassium 6.0 or more | **1.3 per 100** | 47,018 US county hospital admissions, no dialysis patients | [Wetmore 2021](https://pubmed.ncbi.nlm.nih.gov/34293294/) [OA] |
| Potassium over 6.5 / 6.0–6.5, emergency tests of those admitted | 1.5 / 1.8 per 100 *(derived)* | 49,011 tests, London | [Logan Ellis 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11322248/) [O] |
| Major bleed in hospital | **0.58 per 100** (268) | 46,314 medical admissions, 10 US hospitals | [Mittman 2024](https://pubmed.ncbi.nlm.nih.gov/39002732/) [OA] |
| Any clinically relevant bleed after day 1 | **3.9** and **2.4 per 100**; gut 1.3 and 0.6 | 153,707 and 137,460 US medical admissions, some in intensive care | [Zakai 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC12329860/) [O] |
| Haemoglobin fall with no bleed needed | mean 0.79 g/dL (SD 1.26) in a stay | 404 medical stays, Toronto | [Thavendiranathan 2005](https://pubmed.ncbi.nlm.nih.gov/15987327/) [OA] |
| New anaemia in hospital | a third of medical discharges (mild 21.6, moderate 10.1, severe 1.4%) | 11,309, six US hospitals | [Makam 2017](https://pubmed.ncbi.nlm.nih.gov/28459899/) [OA] |
| The same, any time in the stay | 74%; of these 30% to 9.0 g/dL or less | 188,447 not anaemic on arrival, Cleveland Clinic system | [Koch 2013](https://pubmed.ncbi.nlm.nih.gov/23873739/) [OA] |
| Hospital-onset sepsis | 0.5 to 0.9 per 100 | already `p5_hospital_onset_sepsis_per_admission` | register |
| Lactate in ward patients with a blood culture sent | under 2: 59%; **2.0–3.9: 24.5%; 4 or more: 3.6%**; not measured 13% | 10,716 admitted from a Miami emergency department | [Lactate cohort, 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7958552/) [O] |

**They disagree on kidney injury by more than tenfold** (0.7 against 8 to 10). The ward audit reviewed 553 cases
by hand; the others apply the definition to every creatinine. **Use 8 per 100 for "the laboratory rule is met"**, not for
"someone is ill": three quarters are stage 1. Spread over all days this is about 14 per 1,000 patient-days
*(derived from Bendall's lengths of stay, taking them as means)*.

### On to intensive care

| Patients | To intensive care | Source |
|---|---|---|
| Blood culture sent, lactate under 2 / 2.0–3.9 / 4 or more | 6.8% / 9.5% / **14.4%** | lactate cohort [O] |
| Severe sepsis on a ward | 23.5% in 48 h; lactate 4 or more, odds 2.0 | already `p5_sepsis_ward_icu_48h` |
| Kidney injury arising in hospital | 935 of about 3,620, 26% *(derived)* | Bendall [OA] |
| Potassium over 6.5, emergency admissions | 8% (6–10) in Table 5; the discussion prints another figure | Logan Ellis [O] |
| Bleeds arising on a ward | **not found** | |

**Trap: Bendall's printed "19.3% of hospital-acquired" is not what it seems.** 1,100, 935 and 2,815 sum to
4,850, and 1,100 is 22.7% and 935 is 19.3% of that. So those two are shares **of intensive care patients**, while the 7.5% beside them is
a share of patients without kidney injury. The 26% also counts injury that began in intensive care and planned
stays. **Do not use it as a ward transfer rate.**

A cross-check from the register: about 24 per 1,000 go unplanned in the first 24 h, which is 34% of such
transfers in another study, so roughly 70 per 1,000 in all. Kidney or electrolyte trouble leads 6% of them and bleeding 7%:
**1.5 to 4 and 1.7 to 5 per 1,000 admissions**. Against 83 kidney injuries per 1,000 that is **2 to 5%**;
against 24 to 39 relevant bleeds, **4 to 20%** *(all derived, Low)*.

## (h2) How long before

| What | Figure | Source |
|---|---|---|
| From the last potassium to the peak of 6.0 or more | mean **10.7 h** (SD 14.9); rise 1.5 mmol/L (SD 1.1) from 5.0 (SD 1.0) | Wetmore [OA] |
| Routine tests to an emergency-team call | mean **11.9 h**; AUROC 0.69 for a call, 0.82 for intensive care, 0.90 for death | [Loekito 2013](https://pubmed.ncbi.nlm.nih.gov/23560963/), 71,453 Australian emergency patients [OA] |
| The day before a team call: those then moved to intensive care against those not | lactate 2.9 v 2.1 (not significant), then 4.0 v 3.0 at the call; creatinine 1.88 to 1.96 mg/dL; potassium 4.02 to 4.23; **haemoglobin no signal** | [Daegu 2026](https://www.mdpi.com/2077-0383/15/10/3722), 549 calls [O] |
| Which readings matter, by cause | haemoglobin, platelets, potassium and calcium for bleeding; sodium with blood pressure for heart failure; breathing rate for respiratory failure | [Blackwell 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7259568/), 8,111 US ward admissions, 457 transfers [O] |
| Kidney injury foreseen by a model | 55.8% of episodes up to 48 h ahead, 2 false alerts to 1 true | Tomašev [O] |

- The 10.7 h is **an interval between tests, not the time potassium takes to rise**. It does say that a patient tested daily
  can go from 5.0 to 6.5 between two draws. If lognormal, the median is about 6 h *(derived)*.
- **Lead of the laboratory over vital signs, by kind: not found** for any of the four. Searched: laboratory
  or named test with lead time, hours before, ward, transfer, arrest, emergency team; kidney injury before arrest.
- The size of the silence is sourced (`p5_news_low_share_by_kind`: 0.76 kidney, 0.68 bleeding, 0.17 sepsis); its length is not.
  **For sepsis the evidence does not support a long lead**: a day before the call lactate did not separate
  the groups.
- Haemoglobin may also **lag** a brisk bleed. A search result said so, but no source was opened, so nothing rests on it.

## (h3) What delay costs

| Kind | Effect | Source |
|---|---|---|
| Sepsis, antibiotics, from an emergency department | odds of death ×1.09 an hour (1.05–1.13); +0.3 points an hour for sepsis, +1.8 for shock | [Liu 2017](https://pubmed.ncbi.nlm.nih.gov/28345952/), 35,000 [OA] |
| The same, first 6 h only, fully adjusted | shock ×1.07 (1.04–1.11); **sepsis without shock ×1.03 (0.98–1.09)**; infection alone ×0.99; without shock only delays over 6 h did harm | [2023, 104,248 patients](https://pubmed.ncbi.nlm.nih.gov/37531612/) [OA] |
| The same, any infection | order ×1.04 an hour (1.03–1.05), delivery ×1.05 (1.02–1.08) | [2021, 60,817 US admissions](https://pubmed.ncbi.nlm.nih.gov/33938715/) [OA] |
| Lactate drawn late, wards included, first lactate over 2 | **×1.02 an hour (1.0003–1.05)**; drawn on time in 32% on wards, 79% in the emergency department | [Han 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6113629/) [OA] |
| Antibiotic timing, septic shock from wards and emergency | no link with death; median 4.8 h on wards, 2.0 h in the emergency department | [Vattanavanit 2018](https://pubmed.ncbi.nlm.nih.gov/29403294/), only 150 [OA] |
| Onset to antibiotic, sepsis arising on US wards | median 4.1 h (IQR 0.4–22.3) | [Ginestra 2022](https://pubmed.ncbi.nlm.nih.gov/35312462/), 1,672 [OA] |
| Bleeding: transfusion over 3 h after haemoglobin 7.0 or less | death ×2.38 (1.41–4.02); rebleeding ×1.56; intensive care ×3.34 | [Lian 2026](https://pubmed.ncbi.nlm.nih.gov/42167587/), 859 in China, upper gut [OA] |
| Potassium brought to normal in the emergency department against not | death 6.3% v 12.7%, ×0.47 (0.28–0.80) | [2020, 884 patients](https://pubmed.ncbi.nlm.nih.gov/31884025/) [OA] |
| Potassium 6.0 or more, at all | death ×4.9 adjusted (3.7–6.4) | Wetmore [OA] |
| Kidney injury, alert alone | no effect, ×1.02 (0.93–1.13); **worse in two non-teaching hospitals, ×1.49 (1.12–1.98)** | [Wilson 2021](https://pubmed.ncbi.nlm.nih.gov/33461986/), trial of 6,030 [OA] |
| Kidney injury, care bundle done within 24 h | death ×0.76 (0.62–0.92); worse stage 4.2% v 6.7% | [Kolhe 2016](https://pubmed.ncbi.nlm.nih.gov/27190331/), matched, UK [OA] |

- **Hourly effect on ordinary wards of late antibiotics: not found.** Of the sepsis figures only Han includes wards, and it is
  about late lactate. `p5_trigger_to_icu_hours` has 1.02–1.03 an hour for late intensive care: the same size.
- **Hourly effect for bleeding, high potassium and kidney injury: not found.** The rows for them are cuts or comparisons.
  Do not divide them by hours.
- All but Wilson are observational. Patients whose potassium does not come down are also sicker.
- These are odds of **death**. The simulator needs how fast a hidden dimension moves. That link is Assumed.

## (i) What the record holds that says "we knew"

**How often it was already known.** In a survey of 623 laboratories by the US pathologists' college, over 13,000 critical values, **more than 45% were
unexpected**, so up to 55% were not; 65% changed treatment ([Howanitz 2002](https://pubmed.ncbi.nlm.nih.gov/12033953/)
[OA]). Padua found over 40% unexpected ([Piva 2014](https://pubmed.ncbi.nlm.nih.gov/24886769/) [OA]). They agree. `N4` holds the two
related facts: half of critical values are not the patient's first, and in about a third treatment had already begun.
**Three different things**: expected, repeated, being treated.

**What chronic illness does at rest**

| | Figure | Source |
|---|---|---|
| Potassium, median by kidney function (eGFR): 91–105 / 46–60 / 31–45 / 16–30 / 15 or less | 3.98 / 4.07 / 4.22 / 4.38 / 4.43 mmol/L | [Gasparini 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6735645/), Stockholm, 831,760 [O] |
| The same, 97.5th percentile | 4.59 / 4.91 / 5.27 / 5.57 / 5.65 | the same |
| Potassium by stage 3 / 4 / 5, mean (SD) | 4.36 (0.49) / 4.50 (0.55) / 4.69 (0.73) | [Hsieh 2011](https://pubmed.ncbi.nlm.nih.gov/21880197/), Taiwan, 531 [OA] |
| Anaemic: no kidney disease / stage 1 / 2 / 3 / 4 / 5 | 6.3 / 8.4 / 12.2 / 17.4 / **50.3 / 53.4%** | [Stauffer 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3879360/), US survey [O] |
| Haemoglobin, mean (SD), stage 4 / 5 | 11.4 (2.1) / 11.2 (1.8) g/dL | [Sofue 2020](https://pubmed.ncbi.nlm.nih.gov/32687544/), Japan [OA] |
| Admitted with heart failure | haemoglobin 12.0 (1.8); creatinine 1.7 (1.1) mg/dL, over 1.5 in 48% | [Wexler 2004](https://pubmed.ncbi.nlm.nih.gov/15203265/), 338 [OA] |
| Creatinine up by 0.3 mg/dL in a heart failure stay | **27%** and 29% | [Forman 2004](https://pubmed.ncbi.nlm.nih.gov/14715185/), 1,004; [Cowie 2006](https://pubmed.ncbi.nlm.nih.gov/16624834/), 248 [OA] |
| Diabetes, at kidney stage 3: potassium over 5 | 28.6% v 17.5% without | [Loutradis 2015](https://pubmed.ncbi.nlm.nih.gov/26599956/), Greece, 360 [OA] |
| Diabetes, at stage 3: anaemic | 53.5% v 33.1% | [Loutradis 2016](https://pubmed.ncbi.nlm.nih.gov/27458564/), 368 [OA] |
| Known kidney disease among potassium 5–5.5 / over 6.5 | 21% / **54%**; heart failure 29 / 48% | Logan Ellis [O] |

Published mean creatinine by stage, haemoglobin at stage 3, and potassium means for heart failure or diabetes: not found.
A stage is defined by creatinine, age and sex, so creatinine should be worked back from it.

**Ordinary movement within one person** ([biological variation table, 2014](https://westgard.com/biodatabase1.htm) [O])

| | Within person | Allowed analytical | Together | Change that is probably real *(derived, 95%)* |
|---|---|---|---|---|
| Potassium | 4.6% | 2.3% | 5.1% | 14%, about 0.6 mmol/L at 4.2 |
| Creatinine | 5.95% (newer: 4.4%) | 2.98% (measured: 1.1%) | 6.7% (4.5%) | 18% (13%) |
| Haemoglobin | 2.85% | 1.43% | 3.2% | 9%, about 1.2 g/dL at 13.5 |
| Lactate | 27.2% | 13.6% | 30% | 84% |

- The newer creatinine figures are from [91 healthy people sampled weekly](https://pubmed.ncbi.nlm.nih.gov/28720681/) [OA]. An earlier
  haemoglobin study gives 2.8%, which agrees. "Allowed" is the table's quality goal (half the within-person figure), not a measurement.
- In chronic kidney disease the real-change limit for creatinine was 17%
  ([Carter 2016](https://pubmed.ncbi.nlm.nih.gov/27026288/), 80 patients [OA]): **sick kidneys do not make it noisier in proportion**, but
  17% of 3 mg/dL is 0.5, which meets the 0.3 rule by chance.
- These are healthy or stable people. Inpatients vary more; no inpatient number was found in what could be opened.
- With the Toronto mean and SD, about **1 medical stay in 6 loses 2 g/dL or more** *(derived, if normal)*, many without a bleed.

## (j) Sign-out

**What it carries.** Rows 451–453 stand. New detail, share of patients:

| | Yale 2006, written / said ([Horwitz 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2722040/) [O]) | Yale 2012, written, medical residents / hospitalists ([2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3865166/) [O]) |
|---|---|---|
| Current condition | 39% / 50% | 60% / 55% |
| Task stated, "nothing to do" counted | 99% / 70% | – |
| A real task | – | 30% / 17% |
| What to do if | – | 39% / **7%** |
| Updated within 24 h | – | 97% / 99% |

A missing task cannot be read from these: they do not say how many patients had one. Observed directly: **care
tasks left out in 10%** and no plan for what might happen in 31% of 38 handoffs, but among **children's** doctors
([2024, US](https://pmc.ncbi.nlm.nih.gov/articles/PMC11625514/) [OA]).
**Pending results at sign-out: no counted rate found.** 24 sign-out problems were verified over 12 days of 88 sessions and 503 patients;
five delayed care and one led to intensive care ([Horwitz 2008](https://pubmed.ncbi.nlm.nih.gov/18779462/) [OA]).

**Wrong, not missing: yes, there is a rate.**

| What was wrong | Rate | Source |
|---|---|---|
| Medicine on the sign-out, not in the chart | 386 of 1,876 discrepancies; **about 7% of medicines written** *(derived: 386 of 5,452 to 5,838)*. 38% of first errors could do severe harm (missing: 11%); 53% were still there next day | [Arora 2007](https://pubmed.ncbi.nlm.nih.gov/17963009/), 165 US patients [OA] |
| The same | **8%** (83 of 992 regular; 11 of 136 as-needed) | [Olson 2006](https://shmabstracts.org/abstract/accuracy-of-written-signouts-of-internal-medicine-housestaff/), UCSF, 72 patients (a meeting abstract) [OA] |
| Other fields wrong | code status 4%; allergies 6%; room 19% | the same |
| Printed sign-out no longer true | **half the patients in 6 h at night, 3.3 h by day**; 12 of 20 by morning; 90% of changes are medicines | [Rosenbluth 2016](https://pubmed.ncbi.nlm.nih.gov/26558826/), 100 US inpatients [OA] |
| Something told wrongly | 26% of 38 observed handoffs, children's doctors | the 2024 study [OA] |
| A fact found in no source | 14 in 180 simulated sign-outs, 8% | [Geneva 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC5977643/) [O] |

- Two US hospitals, by the same method, agree on 7 to 8%. Both are from 2006, before sign-outs filled medicines in from the
  record. Where they now do so, this kind of error should be rarer; no later figure was found.
- **No rate was found of a wrong diagnosis, result or plan in a real sign-out.** The medicine rate must not be
  carried over to "the potassium was normal". A wrong clinical statement is supported only by the simulation.
- **Out of date is the better-supported fault**, and a simulator gets it for free: a sign-out is what was true
  when written. The decay is not exponential: 10 of 20 by 6 h but only 12 by 12 h.
- Row 452's 22% mixes left out with changed; the paper does not split them.

**A pending result missed at sign-out or at a move between wards: no rate found.** The nearest:

- 87% of 175 US residents recalled harm from poor communication between intensive care and ward, and over 60% said notes left out
  or garbled **pending results at least twice a month** ([2019](https://pubmed.ncbi.nlm.nih.gov/30636201/) [OA]). Recall, not a count.
- Inpatient results with no follow-up: 20 to 62% across very different studies; critical values with no sign of
  awareness in 19 of 124 charts ([Callen 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3038104/) [O]). Rows `m2_result_not_followed_up` and `N4`'s
  `p6d_critical_not_known` hold these. The top of the range is results back **after discharge**.
- Of 132 Canadian doctors, 98% of trainees and 81% of attendings had in two months a result they wished they had known sooner; 41% track results on a
  sign-out list ([Bodley 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6318178/) [O]).

## Verdict

| Question | Verdict |
|---|---|
| h1 how often | **Sourced** for kidney injury, potassium, bleeding; **part** for sepsis with raised lactate (from arrival, not ward onset); intensive care share **derived, Low** |
| h2 lead time | **Not sourced by kind.** Interval for potassium only |
| h3 cost of delay | **Part**: hourly for sepsis; cuts for bleeding and potassium; kidney injury, response not timing |
| i context | **Sourced**, but for creatinine by stage and variation in inpatients |
| j missing | **Sourced**; pending results at sign-out **not** |
| j wrong | **Part**: medicines and decay. Not for clinical statements |

## Not opened

Two Springer and BMJ full texts (Arora 2007, Rosenbluth 2016) stood behind a cookie check or refused; PubMed Central gave Arora, Han, Ginestra,
Collins and Zhang as abstracts only. The Townsville potassium paper (99,047 admissions) could be read only as an abstract, and its cut is 5.1.
