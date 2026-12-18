# L5 — Backgrounds (long-term conditions)

Track L5 of phase H87 (`docs/history/plans/DEVELOPMENT_PLAN_PART5.md`), under the protocol in
`L0-protocol.md`. Proposed numbers are in `L5-register-rows.csv` (Pass `L5`, names `p5_`).
Not clinically reviewed.

**The answer in a paragraph.** Long-term conditions are the rule among US adult inpatients.
84% of adult stays carry at least one Elixhauser comorbidity and 50% carry three or more. The
share with three or more rises from 8% at ages 18–24 to 73% at 85 and over (HCUP Statistical
Brief #303, 2019).

Among all adult stays:

| Condition | Share of adult stays |
|---|---|
| Hypertension | 53% |
| Diabetes | 26% |
| Chronic lung disease | 21% |
| Obesity (as coded) | 17% |
| Kidney disease (stage 3 or worse, or unspecified) | 16% |
| Heart failure | 14% |
| Dementia | 6% |

Atrial fibrillation and ischaemic heart disease are not Elixhauser measures. Atrial fibrillation
can be derived: about 1% of stays at 18–44, 7% at 45–64, and roughly 15–30% at 65 and over.
Ischaemic heart disease was not found as a share of all stays.

Each admitting condition shifts these shares a great deal:

| Admitting condition | Shifts found |
|---|---|
| Heart failure | diabetes 48%, atrial fibrillation 42%, COPD 36% |
| Hip fracture | dementia 25% |
| Sepsis | diabetes 36%, kidney disease 27% |
| Appendicitis | diabetes 4% |

The conditions cluster. In hospital, people with diabetes have hypertension 69% of the time
against 30% without, kidney failure 18% against 6%, and heart failure 13% against 5% (HCUP #93).

No openly usable US table of latent classes for inpatients was found. I propose a five-class
mixture whose class shares change with age and are tilted by the reason for admission:

- few conditions
- cardiometabolic
- cardiac
- frail and cognitive
- respiratory

The per-class probabilities are **Assumed**. They are fitted so that the mixture reproduces the
sourced all-stay shares, the diabetes age gradient, and the published shares for each admitting
condition, mostly within a few points. The effects of each condition on vital signs were not
found as numbers; that is left to L3 or assumed. Some effects on risk were found and are
sourced, with odds ratios:

- diabetes and inpatient hypoglycaemia, by treatment
- chronic kidney disease and acute kidney failure needing dialysis
- dementia and delirium
- new atrial fibrillation in sepsis
- surgical-site infection
- the cardiac and pulmonary risk scores

The PMC and PubMed sites were closed to the fetch tool by a browser check, and that was not
worked around. Abstracts were read through the Europe PMC API, and full texts through publisher
and government sites. Some of the reading was done by two subagents under the same rules; their
sources are listed and were opened by them.

---

## Q1. How common each condition is among adult inpatients, by age and by reason for admission

### Q1a. All adult inpatient stays (US)

**HCUP Statistical Brief #303.** National Inpatient Sample 2019; 30.2 million adult stays;
Elixhauser Comorbidity Software Refined v2023.1. Measures come from secondary diagnoses only,
present on admission where required, so the principal diagnosis is not counted.
<https://hcup-us.ahrq.gov/reports/statbriefs/sb303-Comorbidities-Adult-Hospitalizations-2019.jsp> [O]

| Condition (Elixhauser) | All adult stays | General medical | Surgical | Injury |
|---|---|---|---|---|
| Hypertension (uncomplicated + complicated) | 53.2 | 62.4 | 63.4 | 57.1 |
| Diabetes (with + without complications) | 26.4 | 33.2 | 26.6 | 21.4 |
| Chronic lung disease (COPD, asthma, other) | 20.5 | 25.5 | 18.7 | 17.7 |
| Obesity (coded) | 17.0 | 17.9 | 21.8 | 10.2 |
| Kidney disease: moderate (stage 3 or unspecified) / severe (stage 5, ESRD) | 16.3 (about 11 / 5.6) | 15.1 / 7.7 | 9.4 / 5.1 | 9.3 / 3.5 |
| Heart failure | 14.2 | 19.5 | 13.2 | 11.7 |
| Dementia | 6.2 | 9.1 | 2.6 | 12.5 |
| Valvular disease | 6.5 | — | — | — |
| Peripheral vascular disease | 5.5 | 6.6 | 7.1 | 5.1 |
| Cancer (any) | 7.3 | — | — | — |

The first column is all adult stays, 2019; the other three are service lines.

Number of Elixhauser comorbidities per stay, by age (% of stays):

| Age | 0 | 1–2 | 3+ |
|---|---|---|---|
| 18–24 | 52.2 | 40.1 | 7.7 |
| 25–34 | 48.4 | 39.1 | 12.5 |
| 35–44 | 28.4 | 42.5 | 29.0 |
| 45–54 | 11.6 | 38.8 | 49.6 |
| 55–64 | 7.4 | 33.9 | 58.7 |
| 65–84 | 4.2 | 28.9 | 66.9 |
| 85+ | 2.5 | 24.8 | 72.7 |

Men: 9.5 / 34.5 / 56.0. Women: 20.8 / 33.0 / 46.2. Women's figures include maternal stays.

**How sure: High** for the coded prevalence among US stays. Two cautions:

- **Coding undercounts.** Coded obesity (17%) is far below measured obesity: 40.3% of US adults
  have a BMI of 30 or more, and 46.4% at ages 40–59 (NCHS Data Brief 508, NHANES 2021–23,
  <https://www.cdc.gov/nchs/products/databriefs/db508.htm> [O]). Coded kidney disease includes
  "unspecified".
- **The brief gives no age breakdown for any single condition.**

**By age, derived:**

- **Diabetes, from HCUP Statistical Brief #279** (2018, stays involving type 1 or type 2
  diabetes; <https://hcup-us.ahrq.gov/reports/statbriefs/sb279-Diabetes-Inpatient-Stays-2018.jsp>
  [O]). The brief gives each group's age distribution and counts: 377,900 type 1, 7.84 million
  type 2, and 19.28 million without diabetes. From these the share of stays involving diabetes is:

  | Age | Share of stays involving diabetes |
  |---|---|
  | 18–34 | 10.3% |
  | 35–49 | 22.6% |
  | 50–64 | 33.9% |
  | 65–84 | 38.1% |
  | 85+ | 26.9% |

  The 18–34 figure includes maternal stays. Type 1 is 5% of diabetes stays, falling from 50% at
  18–34 to about 1% at 65 and over (derived). Medium confidence, because it rests on arithmetic
  from rounded percentages.
- **Atrial fibrillation, from HCUP Statistical Brief #236** (stays with any-listed AF per 100,000
  adults, 2014: 54 at 18–44, 760 at 45–64, 5,397 at 65–84, 16,309 at 85+;
  <https://hcup-us.ahrq.gov/reports/statbriefs/sb236-Atrial-Fibrillation-Hospital-Stays-Trends.pdf>
  [O]). These are divided by the 2014 stay rates from HCUP Statistical Brief #225 (7,546 at 18–44,
  10,426 at 45–64, 19,511 at 65–74, 36,167 at 75+ per 100,000;
  <https://hcup-us.ahrq.gov/reports/statbriefs/sb225-Inpatient-US-Stays-Trends.jsp> [O]). The
  result:
  - 0.7% of stays at 18–44
  - 7.3% at 45–64
  - between 15% and 28% at 65–84, bounded because the age bands do not line up
  - at most 45% at 85+

  Low–Medium confidence.
- **Ischaemic heart disease, as a share of all stays:** not found (see Not found).

**Insulin and sulfonylurea.** No US inpatient figure was found. The sources that were found:

- **US adults with diagnosed diabetes, in the community** (NHANES 2015–March 2020, n=2,042):
  insulin 26.6% (24.1–29.1), sulfonylurea 23.7% (20.7–26.9), metformin 55.6%. McDaniel et al.,
  Front Med 2023, CC BY 4.0, <https://www.frontiersin.org/articles/10.3389/fmed.2023.1158454>
  [O]. High confidence for the community, Medium as a stand-in for inpatients.
- **England's inpatient diabetes audit** (NaDIA 2019, 15,479 inpatients with diabetes): 18% of
  beds are occupied by a person with diabetes. Type 1 is 7% of inpatients with diabetes. The
  audit splits type 2 into insulin, non-insulin and diet-only groups but does not print their
  sizes in the text.
  <https://www.hqip.org.uk/wp-content/uploads/2020/11/REF165a_NaDIA2019_Full-Report-v1.0_snapshot_FINAL-13-11-2020.pdf>
  [O].
- **Proposed value, Assumed:** among inpatients with diabetes, 35% take insulin (type 1 included),
  20% a sulfonylurea without insulin, and 45% neither. The insulin share is raised from 27%
  because inpatients are older and sicker; that step is not sourced.

### Q1b. By reason for admission

The values in this section were opened by subagent B unless marked otherwise. Definitions differ
between cohorts, so read each as "about".

**Hip fracture**

- **Neuman et al., JAMA 2014** (New York State, 2004–11, n=56,729, mean age about 82, about 74%
  female; <https://jamanetwork.com/journals/jama/fullarticle/1883020> [O]):
  - dementia 25.5%
  - diabetes 20–22%
  - heart failure 16–17%
  - hypertension 66–67%
  - chronic lung disease 16–20%
  - any prior arrhythmia 21–23%
  - prior myocardial infarction 6%

  Its kidney-failure row does not match its own counts, so it is not used.
- **NSQIP, age 65 and over, 2015–19, n=114,359, median age 84** (JAMA Netw Open 2025,
  <https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2834554> [O]): diabetes 17.9%,
  hypertension 68.1%. Medium confidence.

**Possible ACS (NSTEMI)**

- **NRMI-4, US 2000–02, n=132,551, median age 75, 46% female** (Rogers et al., Arch Intern Med
  2007, <https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/486657> [O]):
  - diabetes 34.0%
  - hypertension 64.3%
  - previous heart failure 24.3%
  - renal insufficiency 14.9%
  - previous MI 27.8%

  COPD, AF, dementia and obesity are not given. Medium confidence, because the data are old. No
  chest-pain observation cohort was found. Most patients on the possible-ACS journey are not
  NSTEMI, so these figures are an upper bound for that journey.

**Sepsis**

- **Rhee et al., JAMA 2017** (409 US hospitals, 2014, n=173,690, mean age 66.5, 42% female;
  <https://jamanetwork.com/journals/jama/fullarticle/2654187> [O]):
  - diabetes 35.7%
  - chronic lung disease 30.9%
  - renal disease 26.8%
  - heart failure 25.4%
  - cancer 19.7%
  - dementia or cerebrovascular disease 10.3%
- **Mass General Brigham, 2020–22, n=30,604** (JAMA Netw Open 2023,
  <https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2809966> [O]): diabetes 32.7%,
  kidney disease 25.5%, lung disease 26.1%, heart failure 28.7%. This agrees with Rhee. High
  confidence.

**Heart failure**

- **GWTG-HF, 2014–21, n=774,419, median age 73, 47% female** (JAMA Cardiol 2023,
  <https://jamanetwork.com/journals/jamacardiology/fullarticle/2801899> [O]):
  - hypertension 86.7%
  - coronary artery disease 48.5%
  - diabetes 48.1%
  - AF or flutter 41.7%
  - COPD or asthma 36.4%
  - CKD 27.1%
  - median BMI 30.0, so about half are obese (inferred)
- **ADHERE 2001–04** (abstract via Europe PMC, PMID 15846257 [OA]): hypertension 73%, coronary
  artery disease 57%, diabetes 44%.
- High confidence. Dementia was not found for this group.

**COPD exacerbation**

- **HCUP Statistical Brief #106** (NIS 2008, age 40 and over, mean age 68.7;
  <https://hcup-us.ahrq.gov/reports/statbriefs/sb106.jsp> [O]):
  - essential hypertension 50.6%
  - coronary atherosclerosis 29.9%
  - diabetes without complication 25.2%
  - heart failure 23.9%
  - dysrhythmia 20.7%
  - tobacco use 46.2%
- **NIS 2016–20** (J Clin Med 2025, <https://www.mdpi.com/2077-0383/14/15/5393/html> [O]):
  hypertension 74%, diabetes 30%, coronary artery disease 29%, CKD stage 3–4 10% (it excludes
  stage 5 and heart failure).
- Medium–High confidence.

**Pneumonia**

- **CDC EPIC study** (Jain et al., NEJM 2015; five US hospitals, 2010–12, n=2,320, median age 57;
  author manuscript <https://stacks.cdc.gov/view/cdc/37803/cdc_37803_DS1.pdf> [O], Table 1):
  - any underlying condition 78%
  - chronic lung disease 42%
  - chronic heart disease 35%
  - immunosuppression 30%
  - diabetes 26%
  - ages 18–49 30%, 50–64 34%, 65–79 22%, 80+ 14%
- EPIC excluded nursing-home residents who depend on others and anyone recently in hospital, so
  it understates frailty. Medium–High confidence.

**Appendicitis**

- **ACS NSQIP 2005–08, n=32,782, mean age about 38** (Ingraham et al., JAMA Surg 2010,
  <https://jamanetwork.com/journals/jamasurgery/fullarticle/406271> [O]; shares derived from
  group counts):
  - diabetes 4.0%
  - hypertension on medication 15.2%
  - COPD 0.9%
  - heart failure, CKD, AF, dementia and ischaemic heart disease not reported, and near zero
- Medium confidence.

**Elective hip or knee replacement**

- **NSQIP 2011–12, US** (JAMA Surg 2015, <https://jamanetwork.com/journals/jamasurgery/fullarticle/2426412> [O]):

  | | Hip replacement | Knee replacement |
  |---|---|---|
  | Diabetes | 11.3% | 17.7% |
  | Hypertension | 58.2% | 67.3% |
  | COPD | 4.2% | 3.6% |
  | Heart failure (as the registry defines it) | 6.2% | 7.6% |
  | Mean BMI | 30.1 | 32.8 |

- **England, National Joint Registry linked to Hospital Episode Statistics, 2018** (Bone Joint J
  2022 [OA]): diabetes 10% for hips and 14% for knees; Charlson chronic pulmonary disease 16–17%,
  which includes asthma.
- High confidence for the US figures.

### Q1c. What is missing for the age by reason grid

No source gives prevalence by age band within a reason for admission. The proposed scheme (Q2)
gets age effects from class shares by age and reason effects from the tilts.

## Q2. How the conditions occur together

**Pairs among inpatients.** HCUP Statistical Brief #93 (NIS 2008, all ages, stays with diabetes
against stays without; <https://hcup-us.ahrq.gov/reports/statbriefs/sb93.jsp> [O]):

| Condition | With diabetes | Without diabetes | Crude odds ratio (derived) |
|---|---|---|---|
| Hypertension | 68.8 | 30.2 | 5.1 |
| Renal failure | 18.3 | 5.8 | 3.6 |
| Obesity (coded) | 15.8 | 4.9 | 3.6 |
| Heart failure | 12.8 | 4.7 | 3.0 |
| Chronic lung disease | 20.8 | 12.6 | 1.8 |

These odds ratios are crude and not adjusted for age, and the stays without diabetes include
children and maternal stays. They overstate the association within an age band. Medium
confidence as targets.

**Heart failure and atrial fibrillation.** About 41% of US heart-failure admissions carry AF (NIS
2008–17, abstract via Europe PMC, PMC8483517 [OA]; GWTG-HF 41.7%). Among all stays of people aged
65 and over the AF share is about 15–30%, so AF is roughly two to four times as likely when heart
failure is present.

**Counts per patient:** see the HCUP #303 table in Q1a (Elixhauser count by age).

**Published latent classes.** Juul-Larsen et al., Clin Epidemiol 2020
(<https://www.dovepress.com/patterns-of-multimorbidity-and-differences-in-healthcare-utilization-a-peer-reviewed-fulltext-article-CLEP>
[O], licence CC BY-NC 3.0):

- **Cohort:** 129,900 Danish acute medical admissions aged 65 and over.
- **Classes:** eight latent classes for each sex, among them minimal, cardiovascular,
  neurological and vascular, degenerative and pulmonary, metabolic and cardiovascular,
  neuropsychiatric and functional, and complex.
- **Class size:** "minimal" holds 23–25% of patients.
- **Conditions per patient:** the expected number runs from 2.2 to 7.4 across classes.
- **Why it is not used:** the per-class prevalences are in tables published as images, and the
  full text through Europe PMC returned errors. The licence is non-commercial. It supports the
  form of the scheme, not its numbers.

The CMS Medicare chronic-conditions dyads and the classes in an arXiv preprint were seen only in
search extracts [X] and are not used.

### The proposed drawing scheme

This is content; the engine only needs a general "draw a background from a mixture" plug-in (see
the engine section below).

1. **Draw age from the journey, not from the population.** Today `patient-age-bands` (emergency
   visits: 18–24 16.0, 25–44 30.7, 45–64 27.7, 65–74 12.0, 75+ 13.5) is drawn the same way for
   every journey, and for the record only. Backgrounds need age to depend on the journey. The
   proposed age mixes for each journey are in the table after step 3.
2. **Draw a class** from the age band's shares, multiplied by the journey's tilt and normalised.
   For the heart-failure and COPD journeys, condition on the admitting condition being present:
   multiply each class share by that class's probability of the condition, then normalise.
3. **Draw each condition** independently within the class, with the class probabilities. Force
   the admitting condition where the journey is that condition. Then draw the sub-attributes:
   - diabetes treatment: insulin 35%, sulfonylurea 20%, neither 45% (Assumed; community 26.6 /
     23.7, McDaniel 2023)
   - CKD stage: of those drawn with CKD, about two-thirds moderate and one-third severe (HCUP
     #303 general medical, 15.1 against 7.7)
   - BMI: from the obesity draw

**Classes and their per-condition probabilities (Assumed; fitted, see the check below):**

| Class | HTN | DM | BMI≥30 | CKD 3+ | COPD | HF | IHD | AF | Dementia |
|---|---|---|---|---|---|---|---|---|---|
| A few conditions | .20 | .06 | .25 | .02 | .03 | .01 | .02 | .005 | .01 |
| B cardiometabolic | .85 | .55 | .55 | .22 | .08 | .06 | .25 | .05 | .03 |
| C cardiac | .88 | .50 | .40 | .38 | .25 | .60 | .55 | .45 | .06 |
| D frail and cognitive | .72 | .20 | .10 | .35 | .15 | .22 | .25 | .30 | .60 |
| E respiratory | .62 | .22 | .30 | .12 | .85 | .15 | .25 | .12 | .05 |

**Class shares by age band (Assumed):**

| Age | A | B | C | D | E |
|---|---|---|---|---|---|
| 18–44 | .83 | .12 | .02 | .01 | .02 |
| 45–64 | .45 | .30 | .12 | .03 | .10 |
| 65–74 | .25 | .30 | .22 | .08 | .15 |
| 75+ | .14 | .22 | .28 | .24 | .12 |

**Journey tilts** (multipliers on A–E, fitted to the Q1b figures; Assumed) **and journey age mixes**
(18–44 / 45–64 / 65–74 / 75+; Assumed, set from the cohorts' mean or median ages, except
pneumonia, which is re-banded from EPIC):

| Journey | Tilt A, B, C, D, E | Age mix |
|---|---|---|
| hip-fracture | 1.46, 0.80, 0.51, 2.38, 0.69 | .02/.08/.15/.75 |
| possible-acs | 0.98, 0.95, 1.38, 0.69, 1.12 | .05/.30/.25/.40 |
| sepsis | 0.44, 0.90, 1.85, 0.85, 1.59 | .12/.28/.25/.35 |
| heart-failure (condition on HF) | 0.73, 0.73, 1.77, 0.53, 2.02 | .04/.22/.25/.49 |
| copd (condition on COPD) | 1.33, 0.78, 0.91, 0.99, 1.09 | .02/.33/.33/.32 |
| pneumonia | 0.56, 0.68, 0.87, 0.88, 3.35 | .25/.37/.20/.18 |
| appendicitis | 6.57, 0.45, 0.59, 0.83, 0.69 | .65/.25/.06/.04 |
| elective joint | 2.27, 2.68, 0.47, 0.64, 0.48 | .03/.37/.35/.25 |
| other journeys | 1 (no tilt) | admitted-stay mix, 2014: .29/.29/.17/.24 (HCUP #225) |

**The check.** The mixture was computed by hand-written arithmetic in a scratch script; nothing
was installed or run in the project. Model value first, sourced target in brackets.

- **All adult stays, weighted by the 2014 age mix:**

  | Condition | Model | Target |
  |---|---|---|
  | Hypertension | 52.9 | 53.2 |
  | Diabetes | 26.2 | 26.4 |
  | CKD | 15.5 | 16.3 |
  | Heart failure | 13.8 | 14.2 |
  | Dementia | 7.5 | 6.2 |
  | COPD | 15.7 | chronic lung disease, including asthma, 20.5 |
  | BMI≥30 | 33.2 | measured 40% in the community; coded 17% |

- **Diabetes by age:** 13 / 28 / 34 / 34 (derived 10–23 / 34 / 38 / 27–38).
- **AF by age:** 2.5 / 9.2 / 16 / 22 (derived 0.7 / 7.3 / 15–28 / at most 45). The model is a
  little high for the young and low for the old. That is acceptable for now.
- **Heart-failure journey:**

  | Condition | Model | Target |
  |---|---|---|
  | Hypertension | 83 | 87 |
  | Diabetes | 45 | 48 |
  | AF | 38 | 42 |
  | COPD | 31 | 36 |
  | CKD | 33 | 27 |
  | IHD | 48 | 48 |

- **COPD journey:**

  | Condition | Model | Target |
  |---|---|---|
  | Hypertension | 68 | 65 |
  | Diabetes | 30 | 30 |
  | Heart failure | 24 | 24 |
  | IHD | 30 | 30 |
  | AF | 19 | 20 |

- **Sepsis:**

  | Condition | Model | Target |
  |---|---|---|
  | Diabetes | 36 | 36 |
  | Chronic lung disease | 26 | 28 |
  | CKD | 23 | 27 |
  | Heart failure | 26 | 25 |
  | Dementia | 9 | 8 |

- **Hip fracture:**

  | Condition | Model | Target |
  |---|---|---|
  | Dementia | 26 | 25 |
  | Hypertension | 62 | 66 |
  | Heart failure | 18 | 16 |
  | Diabetes | 26 | 20 |

- **Possible ACS:**

  | Condition | Model | Target |
  |---|---|---|
  | Hypertension | 64 | 64 |
  | Diabetes | 33 | 34 |
  | Heart failure | 22 | 24 |
  | CKD | 21 | 15 |

- **Pneumonia:** diabetes 26 (26), COPD 33 (42 for all chronic lung disease).
- **Poor fits:**
  - **Appendicitis:** diabetes 8 (4), hypertension 24 (15).
  - **Elective joint:** diabetes 32 (11–18), BMI≥30 39 (about 50–55), COPD 10 (4).

  For these two journeys, use **condition-level overrides**: an odds multiplier on that condition
  within every class. They are Assumed:

  | Journey | Diabetes | Hypertension | BMI≥30 | COPD |
  |---|---|---|---|---|
  | Appendicitis | ×0.45 | ×0.55 | — | — |
  | Elective joint | ×0.4 | — | ×2.0 | ×0.4 |

- **Implied pairs** (all ages): odds ratios with diabetes of 4.1 for hypertension, 2.3 for CKD,
  2.4 for heart failure, 1.8 for obesity and 1.3 for COPD. These sit below the crude HCUP #93
  ratios (5.1 / 3.6 / 3.0 / 3.6 / 1.8), as they should when age is held. HF and AF: odds ratio
  6.1, P(AF given HF) 0.34.

The class tables are small enough to replace when restricted data or a published, openly
licensed class table becomes available (see Where restricted data would help).

## Q3. What each condition does

The values in this section were opened by subagent D unless marked otherwise.

**Effects on resting readings (a link to L3).** No sourced number was found for any condition.
L3 owns resting readings. Until it finds them, these are **Assumed** offsets to apply on top of
L3's age-based baselines:

- **COPD:** resting SpO2 lower. Assumed 92–95% for most and 88–92% for about a fifth. No source
  was opened for the share or for the target range: the British Thoracic Society's 88–92% target
  was not opened.
- **Heart failure:** no fixed offset; ankle oedema and weight are not NEWS2 readings.
- **Atrial fibrillation:** pulse irregular. Assumed mean rate 80–90 when controlled.
- **Hypertension:** systolic about +10 to +15 mmHg (Assumed). GWTG-HF admission systolic means of
  141–148 mmHg were seen (JAMA Cardiol 2022, Segar et al., [O]), but these are heart-failure
  admissions.
- **Obesity:** no offset.
- **Dementia:** consciousness alert at baseline, but a higher chance of a new-confusion reading
  (see delirium below).

**Effects on the risk of an episode** (links to L2 and L2b):

| Condition | Effect | Value | Source | Confidence |
|---|---|---|---|---|
| Diabetes | ≥1 severe hypoglycaemia (<3.0 mmol/L) in the last 7 days of stay | all with diabetes 6.8%; type 1 27.0%; type 2 on insulin about 12%; type 2 on tablets about 2.4%; diet only about 1.5% | NaDIA 2019 (England) [O] | High overall; Medium for type 2 groups (read from chart labels) |
| Diabetes | hypoglycaemia needing injectable rescue, last 7 days | 1.4% | NaDIA 2019 [O] | High |
| Diabetes | DKA arising in hospital (type 1); HHS arising in hospital (type 2) | 3.6%; 0.2% | NaDIA 2019 [O] | High |
| Diabetes | glucose <4 / <3 mmol/L per admission; insulin vs none OR; sulfonylurea without insulin OR | 8.8% / 2.1%; OR 5.2 (4.8–5.6) / 9.0 (7.7–10.6); OR 2.05 (1.79–2.34) / 1.93 (1.48–2.47) | Cheung, Intern Med J 2026, 32,319 admissions, Australia, Europe PMC [OA] | Medium |
| Diabetes | surgical-site infection | pooled OR 1.53 (prediction interval 1.11–2.12) | Martin, ICHE 2016, doi 10.1017/ice.2015.249 [OA] | High |
| Diabetes on insulin | perioperative major cardiac event | 1 RCRI point | RCRI review, <https://mdcalc.scholasticahq.com/article/154409-updated-review-of-revised-cardiac-risk-index> [O] | High |
| CKD | acute kidney failure needing dialysis in hospital, vs stage 1–2 | stage 3 aOR 1.95, rising to 40 at stage 5 | Hsu, Kidney Int 2008, doi 10.1038/ki.2008.107 [OA] | High |
| CKD | hypoglycaemia in diabetes | aOR about 4 (stage 3a or worse) | Tan, Curr Med Res Opin 2026 [OA] | Low |
| CKD (creatinine >2 mg/dL) | perioperative cardiac event | 1 RCRI point | as above [O] | High |
| COPD / low SpO2 | postoperative pulmonary complications | ARISCAT points: SpO2 91–95% = 8, ≤90% = 24 (≥45 high risk); COPD itself is not an item and is a "minor" factor | <https://www.mdcalc.com/calc/10022/ariscat-score-postoperative-pulmonary-complications> [O]; Smetana, CCJM 2009 [O] | High for weights; no OR for COPD |
| Heart failure | perioperative cardiac event; VTE | 1 RCRI point; 1 Padua point | as above [O] | High |
| Heart failure | sepsis fluid: share receiving 30 mL/kg; effect on mortality | 25% vs 37%, aOR 0.63; mortality aOR 0.92 (0.69–1.24), no interaction with fluid volume | Powell, JAMA Netw Open 2022 [OA] | High |
| Heart failure | fluid overload or pulmonary oedema after a bolus | not found; ventilation OR 0.99 (0.93–1.05) after ≥30 mL/kg | Acharya, PLoS One 2021 [OA] | Medium |
| Ischaemic heart disease | perioperative MI, arrest or death at 30 days by RCRI 0 / 1 / 2 / ≥3 | 1.6 / 4.0 / 7.9 / 12.9% (VISION) | RCRI review [O] | High |
| Atrial fibrillation | new AF in sepsis / severe sepsis / septic shock | 8 / 10 / 23% | Kuipers, Crit Care 2014 [OA] | High |
| Atrial fibrillation | new AF in sepsis: in-hospital stroke; death | aOR 2.70 (2.05–3.57); aRR 1.07 | Walkey, JAMA 2011 [OA] | High |
| Obesity | surgical-site infection vs normal weight | aOR 1.1 to 4.4 by operation | Thelwall, Clin Microbiol Infect 2015 [OA] | Medium |
| Obesity | VTE in medical inpatients | 1 Padua point; Padua ≥4 untreated VTE 11.0% vs 0.3% | <https://www.mdcalc.com>, Padua; Barbar 2010 [O]/[OA] | High |
| Obesity | postoperative pulmonary complications | not a risk factor ("good evidence against") | Smetana 2009 [O] | High |
| Dementia | incident delirium on acute medical wards | pooled OR 6.62 (4.30–10.19) | Ahmed, Age Ageing 2014 [OA] | High |
| Comorbidity count | in-hospital deaths per 10,000 stays, general medical, 0 / 1–2 / 3+ Elixhauser | 258 / 188 / 388 | HCUP #303 [O] | High (not adjusted) |

**On how a treatment works.** These were found as rules, not as numbers:

- insulin and sulfonylureas cause hypoglycaemia (above)
- creatinine clearance below 30 changes dosing (Padua notes [O])
- heart failure lowers the fluid given in sepsis (above)

Nothing quantitative on drug response was found.

## Q4. What the project already holds

- **The population** (`content/populations/community-adults/`):
  - It draws `patient-age-bands` and `patient-sex` (female 55.8%) once, for the record only, and
    the same way for every journey.
  - Those shares are for emergency *visits* (register `ed_visits_by_age_sex`), not admissions.
    Admitted stays are older: 2014 US stays were 29% at 18–44, 29% at 45–64, 17% at 65–74 and 24%
    at 75+ (HCUP #225).
  - Backgrounds therefore need **an age that depends on the journey**. That changes what age
    means in the population (it becomes the engine's business), so it needs a decision and a
    `CHANGES_NEEDED.md` entry.
- **The register:**
  - It has no comorbidity rows.
  - Related rows: `readmission_30d_by_condition` and `journey_g9_branches` (diabetes clinic).
  - `ward_arrivals_not_via_ed` cites Owens and Elixhauser.
- **`docs/DOMAIN.md`:** no long-term-condition content was found.
- **`content/populations/community-adults-conditions/`:** the part 2.5 conditions population
  repeats the same age and sex draw.

**What is content and what is engine (rule 7).** All of the following is content:

- the class tables
- the tilts
- the forced conditions
- the sub-attributes (diabetes treatment, CKD stage, BMI)
- the effect tables (offsets to readings, multipliers on hazards)

The engine needs one general plug-in: draw a set of named flags from a mixture, given a key
(journey, age band). It also needs a way for later draws to read flags by name through content
(a reading offset, a hazard multiplier). The engine names no condition.

## Not found

- **Ischaemic heart disease as a share of all adult inpatients, or by age.** Tried: Elixhauser
  (it has no such measure), HCUP briefs, and searches for Charlson MI prevalence. The only figures
  are for single admitting conditions (heart failure 48%, COPD 30%, NSTEMI prior MI 28%).
- **Any single condition by age among inpatients**, other than the derived diabetes and AF.
- **Inpatient shares on insulin or sulfonylurea in the US.** NaDIA prints its treatment-group
  sizes only in charts.
- **A published latent-class or pair table for US inpatients, open and usable.** The Danish table
  was unreadable (images; Europe PMC full text 503), and an arXiv preprint and the CMS dyads were
  snippet-only.
- **Dementia** for heart failure, COPD, NSTEMI and arthroplasty.
- **AF** for NSTEMI, sepsis, hip fracture and arthroplasty (only "any arrhythmia" about 21% for
  hip fracture and COPD).
- **Obesity measured as BMI≥30** for any admitting condition; only means and medians were found.
- **COPD, AF and dementia for possible ACS**, and any cohort of patients admitted with chest pain
  but not ACS.
- **Resting vital signs by condition** (COPD SpO2 distribution, HR in AF, SBP in hypertension).
- **Risks not found:**
  - fluid overload after IV fluids in heart failure
  - an odds ratio for diabetes and hospital-acquired infection
  - hyperkalaemia in CKD
  - falls, aspiration and pressure injury with dementia
  - type 2 MI in sepsis
  - the Elixhauser (van Walraven) and Charlson weights, and the comorbidity terms of eCART and the
    Kaiser models (none opened)
- **The full text of the ADHERE and GWTG trend papers** (ahajournals.org 403; PMC browser check).

## Assumptions it would need

All are marked *Assumed* in `L5-register-rows.csv`:

- the five classes, their per-condition probabilities, and their shares by age
- the journey tilts and condition overrides
- the age mixes for each journey (except pneumonia, re-banded from EPIC)
- the inpatient diabetes treatment mix of 35 / 20 / 45
- the CKD moderate-to-severe split (from HCUP #303 general medical; Medium)
- the reading offsets in Q3

## Where restricted data would help

- **HCUP NIS or the state inpatient databases** (purchase, not open) would give exact prevalence
  of every Elixhauser measure by age and by principal diagnosis, with pairwise tables. A latent
  class could then be fitted directly. This would replace every Assumed number in the scheme.
- **MIMIC-IV / eICU** (credentialed; not used, decision 415) would give resting vital signs by
  condition and episode rates by condition, which would fill Q3's readings.
- **NaDIA microdata** would give the inpatient insulin and sulfonylurea shares.

## Sources opened

By me:

- HCUP SB #303 (Elixhauser prevalence, counts by age, service lines) [O]
- HCUP SB #279 (diabetes stays by age, type) [O]
- HCUP SB #93 (comorbidities with and without diabetes) [O]
- HCUP SB #236 (AF stay rates by age; PDF read with pdftotext) [O]
- HCUP SB #225 (stay rates and counts by age, 2014) [O]
- CDC EPIC, Jain et al. 2015 author manuscript (Table 1) [O]
- NaDIA 2019 full report (prevalence, hypoglycaemia, DKA/HHS) [O]
- McDaniel et al., Front Med 2023 (NHANES medication use) [O]
- NCHS Data Brief 508 (obesity by age, sex) [O]
- Juul-Larsen et al., Clin Epidemiol 2020 (classes; tables were images) [O, partial]
- ADHERE abstract via Europe PMC [OA]
- GWTG-HF ML paper, JAMA Cardiol 2022 (Table 1 by race) [O]
- CDC diabetes data page (counts only) [O]

By subagent B (reasons for admission):

- Neuman, JAMA 2014
- NSQIP hip fracture, JAMA Netw Open 2025
- Danish hip fracture registry, Europe PMC PMC12339634 (judged unreliable)
- Rogers, Arch Intern Med 2007
- Rhee, JAMA 2017
- MGB sepsis, JAMA Netw Open 2023
- GWTG-HF rural/urban, JAMA Cardiol 2023
- HCUP SB #106
- J Clin Med 2025 (NIS AECOPD)
- Ingraham, JAMA Surg 2010
- NSQIP arthroplasty, JAMA Surg 2015
- NJR/HES, Bone Joint J 2022 [OA]

By subagent D (effects):

- NaDIA 2019 [O]
- Cheung 2026, Tan 2026, Dharma 2024, Pratiwi 2022 [OA]
- Martin 2016 [OA]
- Hsu 2008 [OA]
- RCRI review on mdcalc/Scholastica [O]
- ARISCAT on mdcalc [O], Canet 2010 [OA]
- Smetana, CCJM 2009 [O]
- Powell 2022, Acharya 2021, Wiss 2023 [OA]
- Thelwall 2015 [OA]
- Padua on mdcalc [O], Barbar 2010 [OA]
- Kuipers 2014, Klein Klouwenberg 2017, Walkey 2011/2013/2016 [OA]
- Ahmed, Age Ageing 2014 [OA]
