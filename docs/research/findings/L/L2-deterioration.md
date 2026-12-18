# L2 — How ward patients get worse

Track L2 of phase H87 (`L0-protocol.md`). Desk research, 17 December 2026. Not clinically
reviewed. Builds on the register rows `m2_ward_deterioration_share`, `m2_criteria_to_call_delayed`
and `m2_night_call_dip`. Proposed numbers are in `L2-register-rows.csv` (names prefixed `p5_`).

Marks: **[O]** the full text was opened and read; **[OA]** only the abstract was opened (from
PubMed); **[X]** seen only in a search extract, not used as a value.

## The answer in a paragraph

On general wards an event worth modelling (unplanned intensive care, cardiac arrest, death) comes
to about 4–6 in every 100 admissions in US teaching and community hospitals, and about 2 in 100
in a Norwegian hospital (5.4 unplanned intensive-care transfers per 1,000 patient-days). Ward
cardiac arrests are rarer, about 1.6 per 1,000 admissions, and twice as common at 65 and over.
**Respiratory failure is the largest kind** (about 27–28% of unplanned transfers in two
independent cohorts), then **sepsis** (9–16% of transfers; about a quarter of rapid-response
calls), then a group of cardiac, bleeding, conscious-level, kidney and electrolyte causes of 5–10%
each. After an operation the mix shifts to cardiac (31%), low blood pressure (27%) and
respiratory (22%) calls, most within 24 hours of the operation. About half of all deteriorations
are the admitting illness getting worse, and four in ten are a new problem. **Two shapes are
needed.** About two-thirds of events have abnormal vital signs in the preceding 8–24 hours,
building over hours. Respiratory rate is the most telling sign, and in infection the
inflammatory criteria are met about 17 hours before the event. The other **third shows no
warning in the routine vital signs** (38% of transfers had NEWS under 5 in the 24 hours before;
41% of arrests had no abnormal sign in the 1–4 hours before). That third is mostly bleeding,
arrhythmia, acute coronary syndrome, and kidney or electrolyte trouble. Once a sustained high
score is recorded, intensive care follows after a median of about 4–6 hours, with a long right
tail (IQR roughly 2–14 hours). Raised scores are common and mostly settle without an event.
About one ward admission in five has a NEWS of 5 or more at some point, yet only about 2% of
patient-days that cross the threshold lead to a transfer, and only 5–11% of single raised
observations are followed by death within 24 hours. Older patients arrest more often but show
it less: their heart rate and score are lower before an arrest, and the score separates them
less well. How fast a raised score falls back, and the full shapes by kind, were not found in
open sources. Restricted data (MIMIC-IV, eICU) would tighten them.

---

## Q1. Kinds of deterioration and their shares

### Medical and mixed wards: what led to the unplanned transfer

Two independent chart-review cohorts agree closely on the head of the distribution.

| Kind | Torvik 2025, Norway, 264 ward-to-ICU transfers [O] | Bapoje 2011, US medicine, 152 transfers [O] |
|---|---|---|
| Respiratory failure | 28.4% | 27% (cardiogenic and non-cardiogenic) |
| Sepsis | 15.5% | 9% (+ hypotension 9%) |
| Arrhythmia | 9.5% | 6% (tachyarrhythmia) |
| Heart failure | 8.3% | — (within respiratory failure) |
| Internal bleeding | 7.2% | 8% (gastrointestinal) |
| Change in conscious level | 6.8% | — |
| Kidney or electrolyte disease | 6.4% | 3% (critical laboratory values) |
| Acute coronary syndrome | 5.7% | 5% |
| Acute abdomen | 3.0% | — |
| Cardiac arrest | 1.1% | 5% |
| Hypertensive emergency | — | 5% |
| Other / care | 8.0% | about 26% not itemised |

- Torvik et al. 2025, *Scand J Trauma Resusc Emerg Med*, table 2. Single 200-bed hospital,
  2019, adults; ICU and intermediate care. https://pmc.ncbi.nlm.nih.gov/articles/PMC12164093/
- Bapoje et al. 2011, *J Hosp Med* 6:68–72, table 4. Denver Health medicine service, 2005–06.
  https://cdn.mdedge.com/files/s3fs-public/pdfs/journals/812_ftp.pdf

**Where deterioration comes from (Bapoje, table 5).** 48% were the admitting condition getting
worse, almost all of it "spontaneous": 45%, with 3% due to delayed or wrong treatment. 39% were
a new problem: 33% spontaneous, 6% caused by care. Of the nine caused by care, three were opioid
or benzodiazepine overdose, two volume overload, one insulin hypoglycaemia, one antibiotic
reaction, one beta-blocker overdose and one over-diuresis. 10% were mis-triaged from the
emergency department and met ICU criteria on arrival. 3% were for critical laboratory values.
Only 6 of the 41 respiratory-failure transfers could be traced to fluids, opioids or
anxiolytics. A third (34%) of transfers came within 24 hours of admission. The rest came on days
2 to 15, with a median length of stay before transfer of 46 hours (IQR 89).

**Rapid-response calls (a broader net than transfers).**
- Jones et al. 2006 (Austin Hospital, 400 calls) [O]: calls were triggered by hypoxia 41%, low
  blood pressure 28%, altered consciousness 23%, fast heart rate 19%, fast breathing 14% and
  low urine output 8%. Infection, cardiogenic shock or pulmonary oedema, and arrhythmia
  explained 125, 104 and 51 of the 531 triggers (53% together).
  https://pmc.ncbi.nlm.nih.gov/articles/PMC1550805/
- Soh et al. 2026, meta-analysis of 26 studies and 139,076 rapid-response events [OA]: sepsis was present in **23.7% of calls (95% CI 15.5–34.6%)**. Of
  those, 23.3% went to ICU. https://pmc.ncbi.nlm.nih.gov/articles/PMC12955560/
- Cross et al. 2015 (Alfred Hospital, 358 calls) [OA]: 44.4% met sepsis criteria; 27.1% had sepsis
  with no other cause of the inflammatory response. Sites: respiratory 86, abdominal 38,
  urinary 26, bloodstream 26. 57% of infections were acquired in hospital.
  https://pubmed.ncbi.nlm.nih.gov/25735684/

### After an operation

Hardman et al. 2020 (Mayo Clinic) [O] looked at 797 emergency-team calls within 48 hours of
general anaesthesia, among 105,345 ward patients: **7.6 per 1,000 anaesthetics (95% CI
7.1–8.1)**. The causes were cardiac (ischaemia, dysrhythmia, severe hypertension) 30.7%, low
blood pressure (hypovolaemia, septic shock, bleeding, vasovagal) 27.1%, pulmonary (low
saturation, slow breathing, fast breathing) 21.6%, neurological or psychiatric 10.4%, and other
10.2%. 34% of calls came within 12 hours and 59% within 24 hours. Naloxone was given in 4.9% of
calls (16.3% of the pulmonary ones), blood in 6.8% (19.9% of the hypotension ones), and 43%
moved to a monitored unit. Orthopaedic patients made up 30% of the calls.
https://pmc.ncbi.nlm.nih.gov/articles/PMC10692491/

Lee et al. 2015, closed claims on opioid respiratory depression [OA]: 88% of events came
within 24 h of surgery, and somnolence was noted beforehand in 62%. In 42% the patient was found
within 2 h of the last nursing check. https://pubmed.ncbi.nlm.nih.gov/25536092/

### By admitting condition

Delgado et al. 2013 [O] studied 178,315 emergency admissions to the ward in 13 Kaiser community
hospitals. Unplanned ICU transfer **within 24 h** of reaching the ward came to 24 per 1,000
overall (2.4%). The rates by condition:
- **Sepsis 59 per 1,000** (1 in 17), the highest.
- Pneumonia about 33 per 1,000 (1 in 30).
- COPD about 30 per 1,000 (1 in 33).
- Renal conditions other than acute renal failure 14.3 per 1,000, the lowest.

Adjusted odds ratios: sepsis 2.51, pneumonia 1.50, MI, COPD, stroke, diabetic emergencies and
catastrophic conditions all raised. Respiratory conditions made up 47% of the conditions with
raised risk. From the table 1 shares (derived, approximate): acute MI ≈ 28, heart failure ≈ 23,
GI bleeding ≈ 22 and chest pain ≈ 17 per 1,000.
https://cdn.mdedge.com/files/s3fs-public/pdfs/journals/1979_ftp.pdf

Wardi et al. 2017 [O]: 84 of 358 patients with severe sepsis admitted from the emergency
department to a non-ICU bed (**23.5%**) went to ICU unexpectedly within 48 h. Lactate ≥4
mmol/L (OR 2.0) and night admission (OR 1.9) predicted it.
https://pmc.ncbi.nlm.nih.gov/articles/PMC5508707/

Moss/Blackwell et al. 2020 [O] studied a cardiac medical-surgical ward: 8,111 patients, 457
transferred. The commonest reasons were respiratory instability, infection or suspected sepsis,
and heart failure needing more treatment. Each had a distinct signature: low sodium and mean
arterial pressure for heart failure, a rising respiratory rate for respiratory instability and
infection, and falls in haemoglobin, platelets, potassium and calcium for bleeding. Counts were
in a supplement not opened. https://pmc.ncbi.nlm.nih.gov/articles/PMC7259568/

**By age.** In Torvik, transfers with NEWS ≥5 were older (median 76 vs 71) and more often
respiratory failure or sepsis. Transfers with NEWS <5 were more often bleeding, arrhythmia,
acute coronary syndrome or kidney trouble. Two-thirds of all transfers were 80 or over, frail
(CFS ≥6) or had heavy comorbidity (CCI ≥3).

**How sure:** Medium. Two independent cohorts agree on the top two kinds (about 27–28%
respiratory). The sepsis share depends on the definition (9% to 27%). Shares by age and
admitting condition are partial.

## Q2. How long vital signs are abnormal before the event, and the shape

### Share of events with a visible run-up

| Source | Population | Share with abnormal signs before |
|---|---|---|
| Schein 1990 [OA] | 64 ward arrests | 84% deteriorated or had new complaints within 8 h; 70% respiratory or mental |
| Kause 2004 (ACADEMIA) [OA] | 638 events, 90 hospitals, UK/ANZ | 60% had documented antecedents |
| Hillman 2002 [OA] | 90 ward patients admitted to ICU | 72% had serious antecedents; staff concern noted in 70% |
| Bapoje 2011 [O] | 152 transfers | 70% met a rapid-response trigger in the 12 h before |
| Torvik 2025 [O] | 264 transfers | 62% NEWS ≥5 and 46% NEWS ≥7 in the 24 h before; 38% under 5 |
| Andersen 2016 [O] | 7,851 arrests (GWTG) | 59.4% had ≥1 abnormal sign 1–4 h before; 13.4% severely abnormal |

Taken together, **about 60–70% of events have a vital-sign run-up and 30–40% do not.** In
Andersen, the median signs 1–4 h before arrest were near normal: heart rate 88, respiratory rate
20, systolic 118. The events without warning are concentrated in particular kinds (Torvik, share
of each kind with NEWS <5 in the 24 h before, derived from table 2):

| Kind | Share with NEWS <5 in the 24 h before |
|---|---|
| Acute coronary syndrome | 13 of 15 (87%) |
| Kidney or electrolyte | 13 of 17 (76%) |
| Internal bleeding | 13 of 19 (68%) |
| Arrhythmia | 13 of 25 (52%) |
| Conscious level | 8 of 18 (44%) |
| Heart failure | 8 of 22 (36%) |
| Sepsis | 7 of 41 (17%) |
| Respiratory failure | 11 of 75 (15%) |

### How long the run-up lasts

- **From a sustained high score to ICU** (the response, not the natural course):
  - Whebell et al. 2021, 632 transfers with sustained NEWS ≥7 [O]: **median 6.3 h (IQR
    3.8–10.2)**. Most were admitted within 24 h of onset. The first high NEWS came a median 3.3
    days into the stay; its median value was 8. Each hour of delay carried adjusted OR 1.02 for
    ICU mortality. https://pmc.ncbi.nlm.nih.gov/articles/PMC8243047/
  - Churpek et al. 2016, 3,789 transfers [O]: from the first critical eCART value to ICU,
    **median 5.4 h (IQR 2–14, mean 8)**. 46% waited more than 6 h, with mortality 33.2% vs 24.5%,
    and each hour added 3% to the odds of death.
    https://pmc.ncbi.nlm.nih.gov/articles/PMC5119525/
  - Oglesby et al. 2011, "Score to Door", 177 admissions [O]: **median 4 h 10 min (IQR 1:49–9:10)**.
    That split into 47 min from trigger to call (IQR 0–2:15) and 2 h 45 min from call to ICU.
    https://pmc.ncbi.nlm.nih.gov/articles/PMC3387623/
- **Earlier onset.**
  - Churpek 2012, 88 ward arrests against 352 controls [OA]: the MEWS was already higher in the
    cases **48 h before** the arrest (P = .005), and the gap widened up to the event. Scores on
    admission were the same (2.2 vs 2.0). https://pubmed.ncbi.nlm.nih.gov/22052772/
  - Hillman 2002 [OA]: of 551 ICU admissions, 62 had antecedents only 8–48 h before, and 53 had
    them both within 8 h and 8–48 h before. https://pubmed.ncbi.nlm.nih.gov/12415452/
  - Churpek 2017, 30,677 patients with suspected infection [OA]: most met ≥2 SIRS criteria **17 h**
    before death or ICU transfer, ≥1 qSOFA criterion 17 h before, and ≥2 qSOFA criteria 5 h
    before. https://pubmed.ncbi.nlm.nih.gov/27649072/

### Shape

- **Mostly a plateau or slow drift, rarely a fresh step.** In Torvik, the median change in NEWS
  from the 48–72 h window to the last 24 h was 0, and 53% of changes were zero or negative. Only
  16% of transfers crossed the 5-threshold in the last 24 h (confirmed). Many transferred
  patients had been high for a day or more.
- **Trends carry information.** Churpek et al. 2016, 269,999 admissions [O]: adding trends (slope,
  minimum, variability) raised the AUC from 0.74 to 0.78. Systolic pressure gained most (+0.05).
  The plain change since the last reading did worst (−0.002), which suggests noise between
  readings is large next to the drift. https://pmc.ncbi.nlm.nih.gov/articles/PMC4834231/
- **Steeper when young.** Churpek 2015 [O]: in the 24 h before arrest, respiratory rate and
  pulse-pressure trajectories were steeper in under-65s than in over-65s (P = 0.001 and 0.05).

**How sure:** Medium on the share with a run-up (several independent sources agree on 60–70%).
Medium on response time from a high score (three sources, medians 4–6 h). **Low on how long the
natural drift lasts**: only bounds (8 to 48 h) and one infection figure (17 h) were found.

## Q3. How often abnormal readings settle unaided

- **Patient level** (Torvik [O]): **2,077 of 11,310 adult ward admissions (18.4%) had at least
  one NEWS ≥5**, with large differences between departments. In some wards one observation in
  four was ≥5; in others, fewer than one in twenty. Only about **2% of patient-days on which NEWS
  crossed 5 led to an ICU transfer**. Derived upper bound: at most 164 of the 2,077 (7.9%) went to
  ICU within the next 24 h, so **about 92% (range 88–97%) had no transfer**. Deaths on the ward
  are not counted here.
- **Observation level** (Pimentel et al. 2019, 251,266 admissions, 5 UK hospitals [O]): an
  observation set followed by death within 24 h, for patients not at risk of hypercapnic
  failure:
  - NEWS ≥5: **5.0%**; specificity 93.6%, sensitivity 72%.
  - NEWS ≥7: **11.2%**.
  - So about 89–95% of raised observations are not followed by death within a day.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6995996/
- **Alert level** (Bedoya et al. 2019, Duke, 175,357 NEWS ≥7 alerts [O]): an event followed
  within 12 h after **2.2%** of alerts (academic hospital) and **7.4%** (community hospital).
  Nurses ignored 86% of alerts, and some patients fired more than 100 alerts in 24 h, so raised
  scores often persist without an event. https://pmc.ncbi.nlm.nih.gov/articles/PMC6298839/
- **Abnormal events** (Buist 2004, 6,303 admissions [OA]): 8.9% had a pre-defined clinically
  abnormal event, and 26% of those died (74% did not). Desaturation made up 51% of the events and
  low blood pressure 17.3%. https://pubmed.ncbi.nlm.nih.gov/15294398/
- **Severity gradient** (Bleyer 2011, 42,430 admissions [OA]): one critical sign alone carried
  0.92% mortality; three at once carried 23.6%. Only 25% of triple-critical episodes fell in the
  first 24 h. https://pubmed.ncbi.nlm.nih.gov/21756971/
- **How quickly it falls:** not found. Kellett 2013 [X]: the score changed between the first and
  second readings in only 5.9% of patients, a median of 5 h apart. Not used.

**How sure:** Medium that roughly 90% or more of raised scores pass without an event (patient,
observation and alert levels agree). Not found for the time to settle.

## Q4. Events per 1,000 admissions and per patient-day

| Measure | Value | Source |
|---|---|---|
| Ward-to-ICU transfer, per 1,000 admissions | 48.8 (13,188 of 269,999) | Churpek 2016, 5 US hospitals [O] |
| Same, one academic hospital | 44.2 (2,638 of 59,643) | Churpek 2013 [O] https://pmc.ncbi.nlm.nih.gov/articles/PMC3568438/ |
| Medicine service, after exclusions | 34 (152 of 4,468) | Bapoje 2011 [O] |
| Within 24 h of ward arrival from the ED | 24 | Delgado 2013 [O] |
| Transfer to a higher level of care (ICU or intermediate) | 37 (3.7% of admissions) | Escobar 2011, 19 Kaiser hospitals [OA] https://pubmed.ncbi.nlm.nih.gov/21290579/ |
| Norway, per admission | about 20 (253 of 12,592) | Torvik 2025 [O] |
| Norway, per patient-day | **5.4 per 1,000 patient-days** | Torvik 2025 [O] |
| Composite (arrest, ICU, ward death), per 1,000 admissions | 60.9 (16,452 of 269,999) | Churpek 2016 [O] |
| Ward cardiac arrest, per 1,000 ward admissions | 1.57 (424 of 269,999) | Churpek 2016 [O] |
| In-hospital arrest (team attended), per 1,000 admissions | 1.6 (hospital IQR 1.2–2.2) | Nolan 2014, UK NCAA [OA] https://pubmed.ncbi.nlm.nih.gov/24746785/ |
| Ward deaths, per 1,000 admissions | 10.5 (2,840 of 269,999) | Churpek 2016 [O] |
| Deterioration, per patient-day | about 0.02 (an estimate, not measured) | Romero-Brufau 2015 [O] https://pmc.ncbi.nlm.nih.gov/articles/PMC4535737/ |
| Postoperative emergency calls, first 48 h | 7.6 per 1,000 anaesthetics | Hardman 2020 [O] |

Of the 291 deaths within 24 h of a ward vital sign in Churpek 2013, 54% happened on the ward
without an attempt at resuscitation. In Hillman 2001 [OA], 71% of 778 hospital deaths were
"not for resuscitation". Many ward deaths are expected, and the model should keep them apart
from failures of rescue. The register's `m2_ward_deterioration_share` (0.044) agrees with the
transfer rows above. Community and non-US hospitals run lower (about 20 per 1,000 admissions).

**How sure:** High on the order of magnitude, from several large cohorts. Medium on any one
value, because ICU thresholds differ between hospitals.

## Q5. Which vital signs change first, and by how much

**Respiratory rate is the best single signal.**
- Churpek 2016 [O]: the current respiratory rate was the most accurate single sign (AUC 0.70).
- Churpek 2012 [OA]: the maximum respiratory rate in the 48 h before arrest had AUC 0.72,
  followed by heart rate (0.68).
- Fieselmann 1993, 59 arrests [OA]: one or more respiratory rates above 27 in 72 h had
  sensitivity 0.54, specificity 0.83 and **OR 5.56**. Pulse and blood pressure did not predict
  arrest. https://pubmed.ncbi.nlm.nih.gov/8410395/
- Schein 1990 [OA]: the mean respiratory rate before arrest was **29 ± 1**. The underlying
  disturbance was respiratory in 38%, metabolic 11%, cardiac 9%, neurological 6% and multiple
  27%. https://pubmed.ncbi.nlm.nih.gov/2245680/

**Size of change, within 24 h of each outcome, against controls** (Churpek 2013 [O]):

| Sign | Before death | Controls |
|---|---|---|
| Systolic (mm Hg) | 110 ± 28 | 126 ± 22 |
| Diastolic (mm Hg) | 63 ± 18 | 71 ± 13 |
| Heart rate | 102 ± 23 | 84 ± 16 |
| SpO2, median | 96% | 98% |
| Alert | 44% | 85% |

Heart rate was 97 ± 23 before ICU transfer and 94 ± 19 before arrest. Temperature was 36.6 °C
before transfer and 36.2 °C before arrest. Low oxygen weighed most for ICU transfer, low systolic
pressure and reduced responsiveness for death, and low temperature for arrest.

**By kind** (direction from the sources; magnitudes partly assumed):

| Kind | What moves first, and how |
|---|---|
| Respiratory failure | Respiratory rate and SpO2 first. Hypoxia is the commonest call trigger (41%, Jones) and the commonest abnormal event (51%, Buist); it carries the most weight for ICU transfer. Gradual; NEWS ≥5 in 85% the day before (Torvik). |
| Sepsis | Inflammatory signs (temperature, heart rate, respiratory rate) about 17 h ahead, then low pressure and confusion about 5 h ahead (Churpek 2017). NEWS ≥5 in 83% the day before. |
| Bleeding | Often no signal in the routine score (68% NEWS <5). Laboratory falls (haemoglobin, platelets, potassium, calcium) are the signature (Moss/Blackwell). ATLS overstates the rise in heart rate seen with low pressure (Mutschler 2014 [OA], https://pubmed.ncbi.nlm.nih.gov/25284231/). Step-like. |
| Arrhythmia | About half are silent beforehand (52% NEWS <5). Heart rate jumps as a step. |
| Acute coronary syndrome | Mostly silent in the vital signs (87% NEWS <5). Shows as chest pain, a note or an ECG. |
| Heart failure / fluid overload | Low mean arterial pressure and low sodium (Moss/Blackwell). Rising respiratory rate and falling SpO2. Volume overload is an iatrogenic cause (Bapoje). |
| Over-sedation (opioids) | Somnolence first (62%), then slow breathing and low saturation. 88% within 24 h of surgery (Lee 2015). Naloxone was given in 16% of postoperative pulmonary calls (Hardman). |
| Kidney or electrolyte | Mostly silent in the vital signs (76% NEWS <5). Laboratory-led. |

**Age** (Churpek 2015, 269,956 admissions, 422 arrests [O],
https://pmc.ncbi.nlm.nih.gov/articles/PMC4359655/):
- Arrest rate: **2.2 vs 1.0 per 1,000** ward admissions at 65 and over against under 65.
- Within 4 h of arrest, the over-65s had a lower heart rate (88 vs 99), diastolic pressure
  (60 vs 66 mm Hg), shock index (0.82 vs 0.93), respiratory rate (22 vs 23) and MEWS (median 2
  vs 3).
- The MEWS separated arrests less well in the old: AUC 0.71 vs 0.85.
- Asystole was the first rhythm in 23% vs 14%.
- Mortality rose with age at any given score.
- Oglesby: older age went with a longer score-to-door time.

**How sure:** High that respiratory rate is the best single sign. Medium on the before-event
values (large cohorts). Low on the magnitudes of the individual kinds, which are mostly
direction only.

---

## Not found

- **Natural course without response, by kind** (hours from first abnormal reading to arrest or
  death if nobody acts). Every timing source measures the course with a response in place.
  Searched: Churpek, Hillman, Kause, Buist, "score to door", eCART delay, qSOFA timing.
- **Hour-by-hour vital-sign trajectories for each kind** (for example respiratory rate in sepsis
  against bleeding). The Churpek 2012 full text (figures) and the Moss/Blackwell supplement were
  not reachable as text, and the Rothman Index adult trajectory paper was not found (only the
  paediatric paper turned up).
- **How fast a raised score falls back unaided** (time to settle; share settled by 4, 12 or 24 h).
  Kellett 2013 seen only in an extract.
- **Shares of the kinds by age band**, and for most admitting conditions (only Delgado's 24-h
  rates and Wardi's sepsis figure).
- **Fluid overload as a separate kind**, with a share (only two cases in Bapoje and a
  heart-failure category in Torvik).
- **Ward patient-days for the large US cohorts** (Churpek), so the per-patient-day rate rests on
  Torvik (5.4 per 1,000) and the Romero-Brufau estimate (about 20 per 1,000).
- Kause 2004 and Hillman 2001/2002 full texts (timing tables). Abstracts only.

## Assumptions it would need

Each is marked *Assumed* in the register rows.
1. **Drift duration** for kinds with a run-up (respiratory, sepsis, heart failure,
   over-sedation): lognormal, median 12 h, 5th–95th percentile about 3–48 h. The bounds are from
   Churpek 2012, Hillman 2002 and Churpek 2017. The shape is assumed.
2. **The silent kinds** (bleeding, arrhythmia, acute coronary syndrome, kidney or electrolyte)
   change in a step: the vital signs move within the hour before the event, or not at all.
   Their share of the run-up-free events is in proportion to Torvik's NEWS <5 column.
3. **Raised scores that settle**: about 90% of patients who cross NEWS 5 have no event. How fast
   they settle is assumed: half back under 5 within 12 h.
4. **Age**: the arrest rate is doubled at 65 and over, and the vital-sign response to the same
   episode is blunted (heart rate +11 lower before arrest), as Churpek 2015 found. Other kinds
   are not adjusted by age.
5. **Postoperative surgical wards** use the Hardman mix and timing. Medical wards use the
   Torvik/Bapoje mix.

## Where restricted data would help

- **MIMIC-IV** (the ward data in its hosp module) and **eICU** (mainly ICU, little ward data)
  could give hour-by-hour vital-sign trajectories before ICU transfer. Grouped by ICD-coded
  reason, these would settle the drift duration and slope for each kind, how fast raised scores
  settle, the share of patient-days above each threshold, and ward patient-days as a
  denominator. MIMIC-IV's ward vital signs are charted with gaps, so even it would give
  intermittent, not continuous, signals. Not used (decision 415).

## Engine and content note (rule 7)

The kinds, their shares, their run-up shapes and the sign changes are **content**. The engine
needs only general pieces:
- an episode with a hazard per patient-day that admitting condition and age can change;
- a run-up shape: "drift over a drawn duration" or "step";
- a per-sign effect on each reading, as a set of offsets that change over time;
- a chance that the episode settles unaided.

None of these names a condition or a sign. This finding proposes no clinical codes; those are
L6's to verify.

## Sources opened

- Bapoje 2011, *J Hosp Med* — full PDF: causes, taxonomy, triggers, timing, mortality.
- Torvik 2025, *SJTREM* — full text: NEWS before transfer, transfer conditions, ward NEWS ≥5
  share, patient-day rate.
- Delgado 2013, *J Hosp Med* — full PDF, pages 2–4: rates of 24-h transfer by diagnosis.
- Churpek 2013, *Resuscitation* (PMC3568438) — full text: counts, vital signs before each outcome.
- Churpek 2016, *Resuscitation* (PMC4834231) — full text: trends, counts.
- Churpek 2016, *J Hosp Med* (PMC5119525) — full text: eCART to ICU timing.
- Churpek 2015, *Crit Care Med* (PMC4359655) — full text: age.
- Churpek 2012, *Chest* (PMC3342781) — abstract only.
- Churpek 2017, *AJRCCM* (PMC5387705) — abstract only.
- Churpek 2014, *AJRCCM* (PMC4214112) — abstract only.
- Whebell 2021, *Crit Care* (PMC8243047) — full text: score to door after NEWS ≥7.
- Oglesby 2011, *Crit Care* (PMC3387623) — full text: score to door.
- Pimentel 2019, *Resuscitation* (PMC6995996) — full text: table 2 positive predictive values.
- Bedoya 2019, *Crit Care Med* (PMC6298839) — full text: NEWS ≥7 alerts.
- Romero-Brufau 2015, *Crit Care* (PMC4535737) — full text: 0.02 per patient-day.
- Jones 2006, *Crit Care* (PMC1550805) — full text: MET triggers and causes.
- Hardman 2020, *Crit Care Resusc* (PMC10692491) — full text: postoperative calls.
- Wardi 2017, *J Intensive Care* (PMC5508707) — full text: severe sepsis transfer.
- Andersen 2016, *Resuscitation* (PMC4715919) — full text: vital signs 1–4 h before arrest.
- Moss/Blackwell 2020, *Crit Care Explor* (PMC7259568) — full text: signatures by reason.
- Soh 2026, *Crit Care Resusc* (PMC12955560) — record and abstract: sepsis in RRT calls.
- van Galen et al. 2016, *PLoS One* (PMC4990328) — full text: root causes of 49 unplanned ICU
  admissions. 46 of 49 had a recalculated MEWS ≥3 in the 48 h before, and 43% of 477
  observation sets were critical. Used for context only.
- Abstracts (PubMed): Schein 1990; Kause 2004; Hillman 2001, 2002; Buist 2004; Bleyer 2011;
  Fieselmann 1993; Escobar 2011; Nolan 2014; Lee 2015; Mutschler 2014; Cross 2015; Naito 2020
  (Japanese registry, PMC6971441, full text, triggers only, not used for values).
