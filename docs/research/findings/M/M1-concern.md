# M1 — A nurse's concern, and other words

Track M1 of phase H104 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`), under `M0-protocol.md`.
Request row **a**. Proposed numbers are in `M1-register-rows.csv` (Pass `M1`, names `p6_`).

## The answer in a paragraph

The best source by far is one US study in which ward nurses scored their worry about every patient
at the start of each 8-hour shift and again whenever it changed (Romero-Brufau 2019: 31,159
patient-shifts, four adult medical and surgical units). Nurses thought the patient was deteriorating
at the start of **2.3%** of shifts, and worry rose during **3.7%** of shifts, so at most **5.9%** of
patient-shifts held any real worry. For patients about to go to intensive care no source we could
open prints the share; working back from published accuracy gives **roughly 0.6 to 0.9** in the last
24 hours (our derivation, Low). When strong worry was checked by reviewers, **77%** was judged true
deterioration, yet only **2.6% per patient-day** were followed by an intensive care transfer. **No
source gives hours from concern to event, or from concern to the score's rise**: what exists is
"within 24 hours", and a model of charting patterns that is as informative at 48 hours as MEWS or
NEWS is at 6. **Concern is best modelled as a judgement one nurse holds about one patient for a shift,
revised when the patient changes, not as a fresh draw at each look.** That is how the two studies
that measured it collected it, and accuracy differs by nurse; but no study tested persistence, so the
structure is supported, not proven. All these rates are of worry **asked for on a form**. How often
nurses write concern unprompted was not found: in one US hospital half of ward patients who arrested
had no free-text flowsheet comment of any kind in the 48 hours before. **Verdict: part-sourced.**

Source marks: **[O]** full text opened; **[OA]** abstract only. "Derived" marks our arithmetic.

## Q1. How often concern is recorded

**Asked for, every shift** (Romero-Brufau 2019 [O]; a tertiary US centre, two medical and two surgical
units, 100 beds; 8-hour shifts; 93% of expected forms returned; 0 to 4 scale, where 2 or more means
"deteriorating"):

| Measure | Count | Share | Confidence |
|---|---|---|---|
| Start of shift, worry 0 | 23,252 of 30,586 scored | 76.0% (derived) | High |
| Start of shift, worry 1 (not deteriorating) | 6,639 | 21.7% (derived) | High |
| Start of shift, worry 2 or more | 695 (613 + 70 + 12) | **2.3%** (derived) | High |
| Start of shift, worry 3 or 4 | 82 | 0.27% (derived) | High |
| Shifts with one or more rises in worry | 1,141 of 31,159 | **3.7%** (paper prints 3.6%) | High |
| Shifts with worry 2 or more at any time | at most 1,836 | **at most 5.9%** (derived: the two groups may overlap) | Medium |
| Rises to 2, 3 and 4 during a shift | 1,025, 313, 92 | 1,430 rises | High |
| Possible deteriorations (3 or 4, or 2 with a request to come) | 492 | 1.6% (derived; paper prints 1%) | High |
| Nurse called the provider | 1,314 | 1 in 23 patient-shifts | High |

About two thirds of worry begins during a shift, not at its start (1,430 rises to 2 or more, against
695 already there; derived).

**Asked for, every shift, Dutch surgical wards.** Vital signs were normal in 18,727 of 46,571
measurements, and worry was expressed in 605 of those: **3.2%** (derived; the abstract prints 3%).
62 of the 605 (10.2%) led to a call to the physician, and more than half of those calls to an
intervention thought necessary (Douw 2018 [OA]). High for the count, Medium for our setting.

**In patients who go on to an event.** Not printed in anything we could open. Two derivations:

- *Dutch wards.* Worry alone had an AUROC of 0.81 for unplanned intensive or high-dependency care or
  unexpected death (102 of 3,522 patients, 2.9%; Douw 2016 [OA]). **If** worry was scored yes or no,
  sensitivity plus specificity is 1.62, so each is at least 0.62. The abstract does not say so.
- *US units.* An AUROC of 0.92 with three levels (0–1, 2, 3 or more) and about 6% of shifts at 2 or
  more implies worry of 2 or more before about 0.86 to 0.90 of transfers in the next 24 hours. This
  assumes the shares per shift hold for the 24-hour intervals the paper used, which it does not show.

We propose **0.75 (0.60–0.90), Low**, for a shift inside the last 24 hours before an event, against
**0.05 (0.02–0.06), Medium**, for other shifts. The rate for other shifts carries the few pre-event
shifts within it; they are too few to matter.

**Written unprompted.** The studies say worry is not routinely captured in the record. The nearest
figures, all of optional free text of any kind, not of concern:

- 71 of 145 ward patients (**49%**) had at least one flowsheet comment in the 48 h before a cardiac
  arrest; 51% had none (Collins 2012 [O], one New York hospital, 2008–09). High for what it says.
- In 15,000 ward patients, those who died had on average 1.7 to 2.6 comments in the first 48 h and
  those who lived 0.6 to 1.0, by comorbidity band; the difference was significant in four of six
  bands. About 95% of patients without an arrest had five or fewer, against 85% of those with one
  (Collins 2013 [O]). **The two groups overlap heavily.**
- In 208 US hospitals' intensive care data, the number of nursing **notes** did not differ between
  patients who died or arrested and the rest (1.3 and 1.3, p = 0.1), though observations did (Wan 2026
  [O]). Intensive care, not wards.

## Q2. How long before the event, and before the score rises

- **Median hours from first concern to event: not found.** Studies test a fixed window of 24 hours.
- **CONCERN** (charting patterns plus a small part from note text) had, 48 h after a high-risk score,
  about the likelihood of an event that MEWS or NEWS had 6 h after theirs: the "42 hours" (Rossetti
  2021 [O]). **This is not that nurses worry 42 hours sooner.** It compares two likelihood ratios for a
  model chiefly of how often things are charted. It must not be used as a lead time for a note.
- **Nurses' pages to doctors** (US, 136,778 hospitalisations, 6,214 with an event): a text model found
  62% of events from pages sent up to 3 h before, 59% up to 6 h and 47% up to 12 h, at a positive
  predictive value of 19 to 20% (Steitz 2024 [O]). So the words sharpen near the event, but nearly half
  the signal is there 12 h before. Medium.
- **Before the score rises:** 7 of 18 studies in a systematic review reported worry before vital signs
  worsened, with no hours (Douw 2015 [O]). Patients with an event but only slightly changed vital signs
  had more worry than controls (Douw 2017 [OA]).
- **Against that:** mean MEWS 6 h before a team call was as low when vital signs triggered the call
  (2.3) as when worry alone did (2.4) (Gentil 2025 [O], Brazil, 4,634 calls). A low score earlier is no
  mark of worry calls.

Proposed: concern begins at a time drawn inside the run-up the register already has
(`p5_prodrome_duration_hours`, median 12 h), so before the calling score in some patients and with or
after it in others. **The lead itself is Assumed.** It has no source.

## Q3. What it is about

The systematic review reduced 170 signs to 37 in ten groups. Shares are of **studies naming the group**
(18 studies), not of worries (Douw 2015 [O]):

| Group | Studies of 18 | Group | Studies of 18 |
|---|---|---|---|
| Subjective observation ("does not look right") | 11 | Change in mentation | 9 |
| Knowing without a rationale | 11 | Pain, new or increasing | 8 |
| Agitation | 10 | Unexpected trajectory, no progress | 7 |
| Change in breathing | 9 | Temperature, rigors | 3 |
| Change in circulation (colour, clammy, cold) | 9 | Patient says they feel unwell | 2 |

The Dutch score uses nine of these (it drops "knowing without a rationale"). Breathing rises fastest
in frequency as vital signs worsen (Douw 2018 [OA]). **The share of individual worries by group was not
found.** Reasons with no matching abnormal sign are as commonly described as those with one, so some
notes should be vague because real ones are.

What unprompted comments say, in 388 comments before 201 arrests, 21% of them intensive care patients
(Collins 2012 [O]; a comment may have several codes): an intervention 59.5%, provider told 36.9%, more
on the reading 17.5%, equipment 6.9%, plan 4.9%. Attached to: oxygen saturation 168 (43%), blood
pressure 105 (27%), glucose 77 (20%). Saturation comments went with a **normal** value twice as often as
an abnormal one (112 to 56), mostly stating the oxygen given.

Phrases in notes that go with a later team call, in 61,740 US encounters (1.7% with a call): patient
decision or refusal HR 1.68 (1.28–2.20), cough 1.47 (1.32–1.65), emotional support 1.44 (1.27–1.63);
"MD made aware" 1.21 (1.02–1.43) did not survive correction for many tests (Korach 2020 [O]). **These
are weak**: a real chart's words shift the odds, they do not mark the patient.

## Q4. How often it is wrong

| Measure | Value | Source | Confidence |
|---|---|---|---|
| Strong worry judged true deterioration by 2 of 3 reviewers | 380 of 492, **77%** (so 23% not) | Romero-Brufau 2019 [O] | High |
| ICU transfer per patient-day: baseline; worry 3–4; worry 4 | 0.15%; **2.6%**; 5.8% | same | Medium |
| Likelihood ratio, ICU transfer in 24 h: worry 3–4; worry 4 | 17.8 (15.2–20.9); 40.4 (27.1–60.1) | same | Medium |
| Team call in 24 h: worry 2+; 3+; 4 | 16%; 37%; 63% | same | Low |
| AUROC, ICU transfer in 24 h | 0.92 (three levels), 0.96 (five) | same | Medium |
| AUROC, worry; Dutch score; EWS; all three | 0.81; 0.85; 0.86; 0.91 | Douw 2016 [OA] | High |
| Nurse intuition scale at 5+: sensitivity, specificity | 0.90, 0.93 (NEWS 0.30, 0.97); 10 events in 313 patients | Haegdorens 2024 [OA] | Low |
| The same, positive predictive value | about 0.29 (derived) | same | Low |
| Worry-only team calls ending in ICU | 40%, against 50% when vital signs alone triggered | Gentil 2025 [O] | Medium |

Cautions on the first study:

- Its discussion gives the ratio of 40.4 to "3 or more"; the results and abstract give it to 4 alone.
  We use the results.
- Its counts do not reconcile: 37% of the 405 rises to 3 or 4 is about 150, but there were only 86 team
  calls. Either several rises precede one call (worry repeats in the same patient) or the base differs.
  The same goes for 76 transfers and a baseline of 0.15% per patient-day. So the per-day figures are
  Medium at best and the call figures Low.
- Reviewers saw only cases a nurse had flagged, so 77% is a predictive value, not a sensitivity.

"Wrong" therefore depends on the yardstick: about a quarter of strong worry is not deterioration, but
well over nine tenths is not followed by an intensive care transfer within a day.

The register's quarter of calls triggered by worry (`p5_rrt_worry_call_share`) stands. Elsewhere it is
27% worry alone, and 66% worry with or without vital signs (Gentil 2025 [O]), and 11% (258 of 2,359;
Forcey 2022 [OA], Melbourne).

## Q5. Does concern belong to the nurse and shift, or to each look?

**What supports nurse, patient and shift:**

- Both studies that measured worry on wards took it once a shift and again on change (Romero-Brufau
  2019 [O]; Douw 2016 [OA]). No study we opened tested it as a fresh judgement at each look.
- It depends on the nurse: strong worry was confirmed in 68% for nurses with under a year's experience
  and 79% for the rest (p = 0.04; Romero-Brufau 2019 [O]). Five Korean response-team nurses rating called
  patients had AUROCs from 0.78 to 0.91 (Kim 2019 [O]).
- Two clinicians on one patient agree only moderately: weighted kappa 0.32 to 0.43 between doctors
  (Edelson 2011 [O]).

**What it does not settle:**

- Bedside and charge nurses agreed on "deteriorating or not" in 93% of 611 patient-shifts, and on the
  exact level in 70% (Romero-Brufau 2019 [O]). No kappa is given. If both flag 2 to 6% of patients,
  chance alone gives 89 to 96% (derived), so 93% is **not** evidence of strong agreement.
- Whether worry carries over to the next nurse, how long it lasts, or how often it is withdrawn:
  **not found.**

**For the build:** draw once per patient, nurse and shift, from the patient's true state and the nurse;
let it begin in mid-shift when the state changes (about two thirds do); hold it until the shift ends or
the state changes; let the next nurse judge afresh. An extra look must not redraw it. The present
0.15 per look when worsening and 0.002 otherwise has the wrong shape, and its 75-to-1 ratio is steeper
than the roughly 15 to 1 proposed here (0.75 to 0.05, Low).

## Q6. Doctors' notes, pages and handover

**Doctors' judgement carries less than nurses' in the studies we have, though in different hospitals:**

- US interns asked daily: AUROC 0.70 (0.62–0.79) for a team call or ICU transfer in 24 h (35 events in
  1,874 patient-days), against 0.73 for the automated score and 0.78 for both together. Of those they
  called high-risk, 13 of 222 (5.9%) had an event (Arnold 2019 [O]). High.
- US doctors, 1 to 7 scale: AUROC 0.82 (0.77–0.87), 74 events in 3,419 patient-days; 5 or more had
  sensitivity 62%, specificity 85% and predictive value 8.2% (46 of 561, derived) (Edelson 2011 [O]).
- What doctors' **written notes** carry for ward deterioration: not found.

**Nurses' pages to doctors carry more than the scores:** AUROC 0.856 against 0.781 for the best score at
6 h, specificity 0.90 (Steitz 2024 [O]). The model read all text, not concern alone.

**Handover loses things:**

| What was lost | Share | Source | Confidence |
|---|---|---|---|
| Patient's current condition, not said aloud at doctors' sign-out | 254 of 503, **50.5%** | Horwitz 2009 [O], US | High |
| The same, neither said nor written | 99 of 299, **33%** | same | High |
| Something important left out or misstated at the second sign-out in a row | 46 of 211, **22%** | same | High |
| Recorded low oxygen, not mentioned at emergency department handover | 116 of 156, **74%** | Venkatesh 2015 [OA], US | High |
| Recorded low blood pressure, not mentioned | 66 of 117, 56% (derived; the abstract prints 42%) | same | Low |
| Handovers with either omission, of all | 166 of 1,163, 14% | same | High |

The 42% printed for low blood pressure does not follow from its own counts (66 of 117 is 56%; 66 of 156
is 42%); it needs the full text. These are doctors' handovers. For nurses, a meta-analysis pools six
studies at 88% with an "error" (95% prediction interval 26–100%); it mixes definitions and self-report
and is **not usable as a rate** (Yeom 2026 [O]). On one Australian medical ward 84.6% of what nurses
said was of a kind the record already holds and 5.9% could be recorded nowhere (Sexton 2004 [OA]), so
**handover words add little that is not in the chart.**

The register's `m2_handover_item_omitted` (0.35, Assumed, "could not be opened") can now rest on
Horwitz: 0.33, or 0.22 per second handover. We propose a row rather than change that one.

## Verdict on row a: part-sourced

- **Sourced:** how often worry is felt when asked, per patient-shift; how often strong worry is right;
  the categories; that nurses differ; doctors' judgement; what sign-out loses.
- **Part:** the rate in patients who deteriorate (derived, Low); concern as a state of the nurse and
  shift (from how it was measured, not tested).
- **Not sourced:** hours of lead; shares of worries by category; how often concern is written down.
- **Notes by other staff:** not supported. No source shows that doctors' notes or spoken handover add a
  signal a chart would carry. Nurses' pages do, as a channel, but only through a text model.

**Where the record does not separate patients:** most worry (at most 1,836 shifts, against 169 outcome
events) is about patients who have no event; free-text comments overlap heavily between those who die
and those who live; half of ward arrests had none. A note of concern should raise the odds, not
identify the patient.

## Not found

- Median or distribution of hours from first concern to event, or to the score's rise. Tried: Europe
  PMC searches on worry, concern, antecedents and lead time; one web search; papers citing
  Romero-Brufau 2019 and Douw 2016.
- Worry in event and control patients at each early-warning score. It is in the full text of Douw 2016
  and 2017. The Southampton repository copy was behind a bot check and CORE refused (403); not pursued.
- Share of ward nursing notes that state concern, in any patients. The CONCERN papers list "general
  concern" as a feature but print no frequency (Rossetti 2021 [O]; the lexicon paper, Kang 2020
  <https://pmc.ncbi.nlm.nih.gov/articles/PMC6957124/> [O], gives none either).
- Persistence of worry across shifts or nurses; how often it is withdrawn.
- Observed omission rates for nurses' shift handover. Carroll 2012 (BMJ Quality & Safety) returned 403
  and its abstract gives none.
- Any of this for a US community hospital. The US ward figures are from academic centres.

## Assumptions it would need

1. Chance that a concerned nurse **writes** it: Assumed 0.5 (0.3–0.8). The 49% of ward arrests with any
   comment is the only anchor, and it is of comments, not concern.
2. When concern begins: Assumed, a time within the run-up; no lead over the score is claimed.
3. Rates per 8-hour shift carried to 12-hour shifts by exposure (0.05 becomes about 0.07): Assumed.
4. Mix of categories: by the studies' counts, conditioned on what is wrong: Assumed as shares.
5. The next nurse judges afresh: Assumed.

## Where restricted data would help

Ward nursing notes and flowsheet comments with their times, as the CONCERN sites hold, would settle the
writing rate and the lead. Whether MIMIC-IV has ward nursing notes was not checked.

## Sources opened

Full texts were read as PubMed Central's own XML, abstracts as PubMed's.

| Source | Read | Used for |
|---|---|---|
| Romero-Brufau 2019, JAMIA Open <https://pmc.ncbi.nlm.nih.gov/articles/PMC6994008/> | [O] | Q1, Q4, Q5 |
| Douw 2015, Crit Care (systematic review) <https://pmc.ncbi.nlm.nih.gov/articles/PMC4461986/> | [O] | Q2, Q3 |
| Douw 2016, Int J Nurs Stud <https://pubmed.ncbi.nlm.nih.gov/27222458/> | [OA] | Q1, Q4, Q5 |
| Douw 2017, J Clin Nurs <https://pubmed.ncbi.nlm.nih.gov/27865003/> | [OA] | Q2 |
| Douw 2018, Int J Nurs Stud <https://pubmed.ncbi.nlm.nih.gov/29870923/> | [OA] | Q1, Q3 |
| Haegdorens 2024, Intensive Crit Care Nurs <https://pubmed.ncbi.nlm.nih.gov/38244252/> | [OA] | Q4 |
| Gentil 2025, BMC Nurs <https://pmc.ncbi.nlm.nih.gov/articles/PMC11727266/> | [O] | Q2, Q4 |
| Forcey 2022, Aust Health Rev <https://pubmed.ncbi.nlm.nih.gov/36198474/> | [OA] | Q4 |
| Rossetti 2021, JAMIA (CONCERN model) <https://pmc.ncbi.nlm.nih.gov/articles/PMC8200261/> | [O] | Q2 |
| Collins 2012, Appl Nurs Res <https://pmc.ncbi.nlm.nih.gov/articles/PMC3288795/> | [O] | Q1, Q3 |
| Collins 2013, Am J Crit Care <https://pmc.ncbi.nlm.nih.gov/articles/PMC3771321/> | [O] | Q1 |
| Korach 2020, Int J Med Inform <https://pmc.ncbi.nlm.nih.gov/articles/PMC7103062/> | [O] | Q3 |
| Wan 2026, JAMIA Open <https://pmc.ncbi.nlm.nih.gov/articles/PMC13188989/> | [O] | Q1 |
| Steitz 2024, J Gen Intern Med <https://pmc.ncbi.nlm.nih.gov/articles/PMC10817885/> | [O] | Q2, Q6 |
| Edelson 2011, J Hosp Med <https://pmc.ncbi.nlm.nih.gov/articles/PMC3494297/> | [O] | Q5, Q6 |
| Arnold 2019, BMJ Open <https://pmc.ncbi.nlm.nih.gov/articles/PMC6797436/> | [O] | Q6 |
| Kim 2019, PLoS One <https://pmc.ncbi.nlm.nih.gov/articles/PMC6855430/> | [O] | Q5 |
| Horwitz 2009, Qual Saf Health Care <https://pmc.ncbi.nlm.nih.gov/articles/PMC2722040/> | [O] | Q6 |
| Venkatesh 2015, Ann Emerg Med <https://pubmed.ncbi.nlm.nih.gov/25805116/> | [OA] | Q6 |
| Yeom 2026, BMC Nurs <https://pmc.ncbi.nlm.nih.gov/articles/PMC13081617/> | [O] | Q6 |
| Sexton 2004, J Nurs Manag <https://pubmed.ncbi.nlm.nih.gov/15101454/> | [OA] | Q6 |

Also read and not used for a value: the CONCERN trial, Rossetti 2025, Nat Med
<https://pmc.ncbi.nlm.nih.gov/articles/PMC12818231/> [O]. It tests showing the score to staff, not how
often nurses are concerned. It has a published correction (April 2026) whose content was not seen.
