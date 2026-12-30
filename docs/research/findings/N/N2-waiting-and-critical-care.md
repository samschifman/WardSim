# N2 — What makes a free bed unusable, waiting for a ward bed, and critical care

Track N2 of part 6, stage C, under `../M/M0-protocol.md`. Questions b, d and e. Proposed numbers are in
`N2-register-rows.csv` (Pass `N2`, names `p6c_`).

## The answer in a paragraph

**Isolation is the best sourced reason a free bed does not fit**: about a fifth of US adult inpatients or
bed requests (18% and 23%, one hospital each), in hospitals where on average 63% of rooms are private.
At one large US hospital with mostly shared rooms, 15.1 beds stood empty at any hour while patients queued: 11.7
for isolation and 3.4 for want of staff. An isolation need added about 1 to 2 hours to the wait.
**Nobody was found to have measured what sex matching costs.** Waiting in the emergency department
steps up at **85% occupancy** (median 2.4 h below, 6.6 h above). Long waits go with more deaths and longer stays,
but the studies are observational and a systematic review calls the evidence for deaths not strong. A boarder takes about **4.9 nurse-hours a
day**, and a department short of beds because of boarding loses about 1.6 to 2.1 points more of its
patients unseen. Delay into intensive care from the ward raises the odds of death by about **3% an hour**;
from the emergency department the studies conflict. US intensive care occupancy is about **65%**
in community or urban hospitals. **No source says when a ward bed is given up on transfer to intensive care.**

Marks: **[O]** full text retrieved and the relevant methods, results and tables read, not always every page;
**[OA]** abstract only.

## (b) What makes a free bed unusable

| Finding | Value | Source |
|---|---|---|
| Adult inpatients in contact precautions on one day | 18% (65 of 353); similar in and out of intensive care | [Rush, Chicago, 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9752431/) [OA] (a conference abstract; there is no full paper) |
| Medicine bed requests from the ED with an isolation order | 23% of 22,291 | [WestJEM 2025, one US hospital of about 1,000 beds](https://pmc.ncbi.nlm.nih.gov/articles/PMC12698171/) [O] |
| Of the same requests: telemetry / one-to-one observer | 9% / 1% | the same [O] |
| Admissions carrying an MRSA or VRE flag | 10% (7,760 of 81,288) | [Mass. General, 2010–11](https://pmc.ncbi.nlm.nih.gov/articles/PMC4920697/) [O] |
| Rooms that are private, mean of US hospitals | 62.7% (95% CI 59.0–66.5); a third below 62%, a third above 82% | [PLoS One 2020, 340 hospitals, 2015–16](https://pmc.ncbi.nlm.nih.gov/articles/PMC7347222/) [O] |
| Beds empty while patients queue, per hour | 15.1: 11.7 for MRSA/VRE, 3.4 for staffing | [Mass. General, observed values in a simulation paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC5711633/) [O] |
| The same hospital modelled with only private rooms | 0 idle beds; time to bed 5.8 against 6.7 h | the same, modelled [O] |
| Extra wait for a bed: any isolation | +112 min (95% CI 83–141), on a mean of 21 h | WestJEM 2025 [O] |
| Extra wait: MRSA/VRE flag | +62 min (9.63 against 8.60 h) | Mass. General 2016 [O] |
| Extra wait: telemetry or observer | +50 min (11–90) | WestJEM 2025 [O] |
| Odds of waiting 12 h or more, Toronto medicine patients | isolation 1.9 (1.7–2.2); telemetry 2.1 (1.9–2.4) | [CJEM 2018](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/9CBA04E199A7E755B69E5A1C74A8803D/S1481803518000180a.pdf/emergency_department_boarding_a_descriptive_analysis_and_measurement_of_impact_on_outcomes.pdf) [O] |
| Patient-days on telemetry | 24.4% (most doctors) to 51.6% (heavy users) | [JAHA 2024, one US system](https://pmc.ncbi.nlm.nih.gov/articles/PMC11179861/) [O] |
| Wait by ward nurse staffing: 5 or more patients a nurse against fewer | 128 against 108 min | [335 US hospitals, 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC13425940/) [O] |

**Using them.**
- **Rooms are not beds.** If every room that is not private holds two, 62.7% of rooms is **46% of beds** (derived:
  0.627 / (0.627 + 2 × 0.373)). Mass. General had 31% of its beds outside intensive care in single rooms, so its
  11.7 blocked beds is towards the high end. Against its 782 adult beds, that is 1.5% for isolation and
  0.4% for staffing (derived; the bed count is from the 2016 paper on the same hospital).
- **Isolation of any kind is not the MRSA/VRE flag.** 10% had the flag, 18 to 23% some precaution. The
  23% period includes COVID-19, and its abstract and methods give different study dates (2020–23; 2022–23).
- **The rule for sharing.** Two US hospitals describe it alike: in a shared room, sex and precautions must match; an
  infection that cannot be cohorted needs a private room. In the model, **let blocked beds emerge from
  the rule**, and use the idle-bed counts as a check.
- **Disagreement.** A Boston hospital that stopped precautions for MRSA and VRE gained available beds, but
  waits in the emergency department **did not change** ([BMJ Qual Saf 2020](https://pubmed.ncbi.nlm.nih.gov/31320496/) [OA]).
- **The nurse staffing link** is between hospitals and is not shown to be cause.
  `p6_` rows in track M3 already hold how often a shift is short.

**No source found:** the wait or the beds lost to sex matching alone (searched: sex or gender, shared
or semi-private rooms, bed assignment, simulation, wait). WestJEM found no significant link between a patient's own
sex and the wait, which is a different question. Also none for a split of all placement delays by cause, or for the share of US community-hospital
beds shut for want of a nurse.

## (d) Waiting in the emergency department for a ward bed

### How long, against occupancy

| Finding | Value | Source |
|---|---|---|
| Median wait, hospital-months below / above 85% occupancy | 2.42 / 6.58 h | [Janke 2022, 1,289–1,769 US hospitals](https://pmc.ncbi.nlm.nih.gov/articles/PMC9526134/) [O] |
| Hospital-months above 85% with a median wait over 4 h | 88.9% | the same [O] |
| Median wait across hospitals, January 2020 / December 2021 | 2.00 h (5th–95th 0.93–7.88) / 3.42 h (1.27–9.14) | the same [O] |
| National peak, January 2022 | 40.1% waited over 4 h; 6.3% over 24 h | [Health Affairs 2025, 46.2 million stays](https://pubmed.ncbi.nlm.nih.gov/40456033/) [OA] |
| Each further boarder already waiting | +25 min (23–26) | WestJEM 2025 [O] |

This confirms `boarding_vs_occupancy`, now read in full. It is **a comparison across one cut, chosen beforehand
from other work**, not a fitted curve or a found breakpoint. No slope per point of occupancy was found. The 25 min
comes from a hospital with about 40 boarders at a time: **do not carry it to 172 beds**.
`boarding_time` (median 63 min, national survey) sits below these medians: the hospitals and the definitions differ.

### What it costs the patient

| Finding | Value | Source |
|---|---|---|
| Death in hospital by wait, against under 2 h, adjusted | 2–6 h 0.91 (0.80–1.05); 6–12 h 1.24 (1.00–1.54); 12–24 h 1.43 (1.13–1.82); over 24 h 1.23 (0.73–2.09) | Singer 2011, one US hospital, 41,256 admissions; odds as tabulated in [the review](https://pmc.ncbi.nlm.nih.gov/articles/PMC7159217/) [O], [abstract](https://pubmed.ncbi.nlm.nih.gov/22168198/) [OA] |
| The same, unadjusted | 2.5% under 2 h; 4.5% at 12 h or more | Singer [OA] |
| Stay in hospital | 5.6 days under 2 h; 8.7 days over 24 h (unadjusted) | Singer [OA] |
| Stay, wait of 12 h or more, adjusted | 9.2 against 8.3 days | CJEM 2018 [O] |
| Extra deaths within 30 days | 1 per 82 patients delayed beyond 6–8 h **from arrival** | [Jones 2022, England, 5.2 million](https://pubmed.ncbi.nlm.nih.gov/35042695/) [OA] |
| A night in the department, aged 75 or over | deaths 15.7% against 11.1%, risk ratio 1.39 (1.07–1.81) | [Roussel 2023, 97 French departments](https://pmc.ncbi.nlm.nih.gov/articles/PMC10628833/) [OA] |
| Home medicines late, per unit of boarding time | odds 1.07 (1.05–1.10) | [Liu 2011, two US hospitals](https://pubmed.ncbi.nlm.nih.gov/21692902/) [OA] |

**The sources disagree.** Of 12 studies in the review, six found a link with death, five none, and one was mixed;
its authors conclude there is no strong evidence, only a tendency. The Toronto study found no more deaths (odds 0.9). Liu found **no**
delay to antibiotics, no more medication errors and no more adverse events. Its abstract does not state the unit of
time for 1.07. **Use no harm below 6 h**, and treat what lies above as an association.

### What it costs the department

| Finding | Value | Source |
|---|---|---|
| ED nurse time per ward-level boarder | 293 min a day (ward nurse for the like patient: 313) | [Canellas 2024, one US centre, stroke patients](https://pubmed.ncbi.nlm.nih.gov/38795079/) [OA] |
| ED nurse time per intensive-care boarder | 419 min a day (intensive care nurse: 787) | the same [OA] |
| Leaving unseen, days in the lowest third of free ED capacity against the highest, adjusted | +1.59 points on a median of 6.0%; community site +2.06 | [WestJEM 2025, three US departments](https://pmc.ncbi.nlm.nih.gov/articles/PMC12698166/) [O] |
| The same, by the capacity when each patient arrives | 91% higher (lowest third), 40% higher (middle) | the same [O] |

At the community site the lowest third means **41 to 75% of ED beds not held by boarders**, the highest 87% or more. Its
base rate (6.0%) is over three times `lwbs_rate` (1.8%), so carry the ratio, not the points. Our department should
produce this through its own queue (`lwbs_wait_curve`): use it as a check, or it is counted twice.

## (e) Intensive care

### Delay in

| Finding | Value | Source |
|---|---|---|
| Ward to intensive care: odds of death per hour | +3% (p < 0.001), linear to 24 h | [Churpek 2016, five US hospitals](https://pmc.ncbi.nlm.nih.gov/articles/PMC5119525/) [O] |
| The same: wait from critical score to transfer | median 5.4 h (IQR 2–14), mean 8 h | the same [O] |
| The same: deaths, over 6 h against under | 33.2% against 24.5% | the same [O] |
| Waiting because no bed was free: hazard of death in the unit, per hour | 1.015 (1.006–1.023) | [Cardoso 2011, one Brazilian hospital](https://pmc.ncbi.nlm.nih.gov/articles/PMC3222064/) [O] |
| ED to intensive care, 6 h or more: deaths | 17.4% against 12.9%; odds of survival 0.709 (0.561–0.895) | [Chalfin 2007, US, 50,322 patients](https://pubmed.ncbi.nlm.nih.gov/17440421/) [OA] |
| The same, counting patients stepped down while waiting | 13.4% against 18.9%: **no harm shown** | [Gardner 2022, one US hospital, 1,862 patients](https://pmc.ncbi.nlm.nih.gov/articles/PMC8795207/) [O] |
| Share still in the ED 6 h after the order for intensive care | 2.1% (Chalfin, 2000–03, derived); 32.9% (Gardner, 2015–19) | as above |
| Of those, stepped down and never sent | 48.4% | Gardner [O] |
| Each intensive care bed fewer free: odds of return to intensive care | 1.06 (1.00–1.12) | [Town 2014, one US centre](https://pmc.ncbi.nlm.nih.gov/articles/PMC4134732/) [O] |
| Each medical intensive care bed fewer: odds of a ward arrest | 1.26 (1.06–1.49); all units 1.06, not significant | the same [O] |

Churpek's clock starts at a score, not at a request for a bed, so **the 3% covers noticing and deciding as well as the bed**. Cardoso
is the only one about beds alone, and it is not from the US. Gardner explains the conflict in the
emergency department figures: those who improve while waiting are left out of the other studies.

### Delay out

| Finding | Value | Source |
|---|---|---|
| Wait to leave after being cleared | mean 15.1 h | [Long & Mathews 2018, two US academic centres](https://pmc.ncbi.nlm.nih.gov/articles/PMC6927680/) [O] |
| By ward occupancy, lowest to highest quarter | 10.4, 13.9, 16.6, 19.2 h | the same [O] |
| The same, adjusted, against the lowest quarter | +27%, +48%, +67% | the same [O] |
| Intensive care in its fullest quarter (over 95–100%) | 67% shorter wait to leave | the same [O] |
| Both full | 22% longer, net | the same [O] |

This is US support beside `m2_icu_discharge_delay` (Canada, median 7.2 h among the delayed); one is a mean, the other a median. The paper finds the time
under treatment does not change with occupancy: only the wait does.

### Who gets the bed

- **Written plans put moving patients out first.** Vanderbilt's plan, when the intended unit is full: first move a patient with
  transfer-out orders to a floor bed, then help a discharge home, then place such a patient in another unit.
  They are "a high priority" for a floor bed, and the goal is a bed empty within 60 minutes
  ([VUMC 2013](https://www.vumc.org/trauma-and-scc/sites/vumc.org.trauma-and-scc/files/public_files/Manual/VUMC%20High%20Census%20Plan_ICU%20High%20Census%20rev6.pdf) [O]).
  McGill makes transfers out a priority to keep one intensive care bed free, balanced against access for the emergency department
  ([MUHC 2025, Canada](https://muhc.ca/sites/default/files/docs/2025-08/Overcapacity-Plan_adult-sites_VE_May2025.pdf); the passages on flow and critical care read).
- **Practice differs.** Long & Mathews saw staff at both hospitals favour patients from the emergency department and
  elsewhere over transfers out as the wards filled. The 67% above fits a rule in which a transfer out
  **gains priority only when intensive care is full or nearly so**.
- In ordinary running, one US hospital goes by **time since the request, then fit** (WestJEM 2025 [O]).
- No study found gives the share of times each kind of patient wins the bed.

### When the ward bed is given up

**No source found**, neither a policy nor a study. Searched four ways: bed hold, bed held or released, transfer to intensive care or a higher level of
care, patient placement and bed control policies. What came back was nursing-home bed-hold law, which does not apply.
A Toledo hospital's 2026 bed-assignment guideline says nothing on it
([UTMC](https://www.utoledo.edu/policies/utmc/nursing/guidelines/general/pdfs/Guideline%20General%20-%20Patient%20bed%20assignment%20.pdf) [O]).
The model needs a value, so the CSV has **one Assumed row: given up when the patient leaves the ward**, then cleaned like any other.
It fits, but is not shown by, patients leaving intensive care having to wait for a ward bed.

### Occupancy

| Finding | Value | Source |
|---|---|---|
| All units, mean of hourly occupancy | 68.2% (SD 21.3); median 74.6% (IQR 53.4–86.1) | [Wunsch 2013, US, 2005–07](https://pmc.ncbi.nlm.nih.gov/articles/PMC3840149/) [O] |
| Community not-for-profit / academic | 65.3% (SD 21.3) / 78.7% (15.9) | the same [O] |
| Units of 5–14 beds / 20 or more | 75.8% (16.5) / 60.9% (22.1) | the same [O] |
| Mixed medical-surgical units | 62.9% (21.9) | the same [O] |
| Urban / rural hospitals, 2018 | 65% / 45% | [Sheps Center](https://www.shepscenter.unc.edu/download/19926) [O] |

**The two readings of a 12-bed community unit conflict**: small units ran fuller (76%), community and mixed ones emptier (63 to 65%).
No figure crosses size with type. Take **65%, range 60 to 76%**: about 8 of 12 beds. The Wunsch units chose to take part, and the data are old.
The federal facility-level file, which could settle it for 2023–24, was not usable: its old address is retired and queries were refused.

## Verdict

- **b: part-sourced.** Isolation, private rooms, telemetry and staffing yes; sex matching has the rule but no measured cost.
- **d: sourced**, with the harm to patients uncertain and no slope for occupancy.
- **e: part-sourced.** Delays, their cost and occupancy yes; priority from two plans and one observation; giving up the ward bed not at all.
