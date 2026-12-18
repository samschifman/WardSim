# L3 — Readings

Track L3 of phase H87 (`L0-protocol.md`). Desk research, 17 December 2026. Not clinically
reviewed. Source marks: **[O]** opened and read in full or in the part cited; **[OA]** abstract
only (read through Europe PMC's record); **[X]** seen only in a search extract, not used as a
value. Numbers marked *Derived* are worked from an opened source; *Assumed* has no source.

## The answer in a paragraph

On a UK general ward, a manually taken set of observations from an adult inpatient most often
reads **pulse about 80 (SD 16), respiratory rate 16–18 (SD 3, but recorded mostly as 16, 18 or
20), SpO2 96% (SD 2.4), systolic 125 mmHg (SD 21), temperature 36.4–36.7 °C (SD 0.5)**, alert,
with **about 18% of sets taken on supplemental oxygen** (two large VitalPAC and SEND databases,
2.2 and 1.8 million sets). About **73% of observation sets score NEWS 0–2, 15% score 3–4, 6%
score 5–6 and 3% score 7 or more** (derived from Smith 2016's specificities); the share at
exactly 0 was not found. What a chart shows is not what the patient is doing: **recorded
respiratory rates cluster at 18 and 20 (72% of recorded values against 13% of true counts)** and
read about 2 breaths/min higher than a true count; validated automated BP devices may differ
from a reference by up to 5 ± 8 mmHg; oximeters are cleared with an RMS error of up to 3%; a
bedside glucose meter may read 15% off in 1 reading in 20. Observations themselves run late:
in one English hospital **31% of observation sets were late by a third of their interval and 17%
by two-thirds**, rising to 54% and 44% in the sickest patients; scheduled observations were taken
**73% of the time in the afternoon but 25% between midnight and 06:00**. When totals are added by
hand, **about one paper score in five is wrong** (18.9–27%), mostly too low; hand-held and
electronic charts cut that to 4–12% in the studies that measured it. Inpatients with diabetes
(18% of beds) average a bedside glucose of about 9.2 mmol/L (166 mg/dL) with 32% of readings
above 10 mmol/L and 3.5% below 3.9 mmol/L, and are checked before meals and at bedtime (four a
day), or every 4–6 h if not eating. Variation between one observation and the next in the same
stable patient was **not found** in any opened source, and is the main assumption this track
leaves.

## 1. Resting values of each NEWS2 parameter

### 1.1 Ward inpatients, all comers

| Reading | Smith 2016, Portsmouth VitalPAC [O] mean (SD), 2,245,778 sets, 103,998 admissions, mean age 62 | Watkinson 2018, Oxford SEND [O] median (IQR) [mean], validation set 1,459,422 sets, median age 68 | Tarassenko 2011, bedside monitors, high-risk [O] mean (SD), 863 patients |
|---|---|---|---|
| Pulse (bpm) | 79.6 (15.8) | 80 (70–92) [82] | 84.2 (17.4) |
| Respiratory rate (/min) | 16.7 (3.0) | 18 (16–18) [17] | 18.6 (5.3) |
| SpO2 (%) | 96.2 (2.4) | 96 (95–98) [96] | 96.0 (3.7) |
| Systolic BP (mmHg) | 126.0 (21.6) | 125 (111–142) [128] | 128.5 (21.4) |
| Temperature (°C) | 36.7 (0.5) | 36.4 (36.0–36.7) [36.4] | — |
| On supplemental O2 | 18.7% of sets | 18.2% of sets | — |
| Consciousness | A 98.6%, V 0.9%, P 0.4%, U 0.1% | — | — |

- **Tails (centiles)** — Watkinson 2018 [O] set its score bands at the 1st/5th/10th and
  90th/95th/99th centiles of the development set (301,644 manual sets), so the band edges are
  the centiles: pulse ≤42 / 49 / 53 and ≥105 / 113 / 128; respiratory rate ≤7 / 11 / 12 and ≥22
  / 24 / 29; systolic ≤83 / 90 / 100 and ≥158 / 168 / 185; temperature 1st ≤35.4, 10th ≤35.9,
  90th ≥37.4, 99th ≥38.4; SpO2 2nd ≤84, 10th ≤90, 20th ≤93 (Table as summarised from Europe PMC
  full text; one RR band edge overlaps in the source table, so the RR 5th/10th edges are ±1).
- Tarassenko 2011 [O] (continuous monitor data) gives respiratory rate centiles 1st ≤7, 5th ≤10,
  10th ≤13, 90th ≤26, 95th ≤29, 99th ≤34. Its RR SD (5.3) is far wider than manual charts (3.0)
  — the clearest sign that manual RR is compressed toward "normal" (§2).
- **US EHR, maximum RR per day** — Badawy 2017 [O], 36,966 medical admissions, 6 US hospitals:
  maximum RR on admission day 22.0 (SD 5.7), median 20 (IQR 20–22); minimum RR 15.9 (2.3),
  median 16 (16–18); day of discharge maximum 19.3 (3.1).
- Heart-rate histogram shows small peaks at 60 and 70 from pacemakers (Tarassenko 2011 [O]).

**How sure:** High for means and spreads in UK ward populations (two databases agree within 1–3
units). These are mixed populations (stable and unwell sets together), so the "stable" centre
is a little tighter and lower in RR and HR than these figures; no source split stable from
unstable sets.

### 1.2 Share of observation sets by NEWS

Smith 2016 [O] gives specificity of NEWS ≥3, ≥4, ≥5, ≥6, ≥7 for the combined outcome (death,
arrest, unanticipated ICU within 24 h; 0.9% of sets are followed by one). Since 99.1% of sets
have no event, the share of all sets at or above each threshold is derived as
0.991 × (1 − specificity) + 0.009 × sensitivity:

| NEWS | Share of observation sets (*Derived*) |
|---|---|
| 0–2 | ≈73% |
| 3 | ≈11% |
| 4 | ≈6% |
| 5–6 | ≈6% |
| ≥7 | ≈3% |

- Per admission, by the **first** NEWS: <3 in 74%, 3–5 in 20%, >5 in 6% (Redfern 2019 [O],
  138,133 admissions, Portsmouth).
- **Share at exactly NEWS 0: not found.** A Nottingham respiratory-ward study (Forster 2018,
  BMJ Open, PMC6067348) appears to report 17.9% of observations at band 0 [X — the full text
  would not open and the extract does not say which score the block refers to]. Respiratory
  patients are sicker than average; the all-comer share is likely higher.
- **How sure:** Medium for the bands (derivation is exact arithmetic but the specificity
  column is for "any outcome", and the data are NEWS, not NEWS2; NEWS2 adds scale 2 which lowers
  scores for a few COPD patients). For the model these are **calibration targets**: NEWS is
  computed from simulated readings, not drawn.

### 1.3 By age

- **Specialty as a proxy:** medical admissions (mean age 67.5) vs surgical (57.4) in Smith 2016
  [O]: RR 17.3 vs 15.9, pulse 80.5 vs 78.3, SpO2 96.0 vs 96.5, systolic 126.6 vs 125.4,
  temperature 36.7 vs 36.8.
- **Respiratory rate:** maximum RR on admission ≥65 y 22.3 (5.9) vs <65 y 21.8 (5.5); medians
  both 20 (Badawy 2017 [O]). Recorded RR barely changes with age, partly because it is barely
  measured (§2).
- **Temperature:** adults ≥60 run on average 0.23 °C lower than adults <60 (Geneva 2019
  systematic review, 36 studies, 7,636 subjects [OA]). Nursing-home residents (mean 82.5 y) had
  morning oral 97.3 ± 0.82 °F (36.3 °C) and **no afternoon rise** (+0.14 °F) against +0.69 °F in
  the young (Gomolin 2007 [OA]); healthy elderly axillary means 35.1–36.4 °C (Güneş 2008 [OA]).
- **SpO2:** over-60s have lower saturations during sleep (median 95.1 ± 2.0% vs 96.5 ± 1.5% for
  all ages; Gries 1996 [OA]); a large wearable study reports a progressive decline in daytime
  SpO2 with age [OA, no per-decade figure in the abstract].
- **Pulse and blood pressure by age in ward inpatients:** not found in an opened source
  (Churpek 2015, Crit Care Med, PMC4359655, has ward controls by age; full text would not open,
  abstract gives only pre-arrest values).
- **How sure:** Low to medium. Direction is clear (older: slightly higher RR, lower temperature,
  slightly lower SpO2); size is small except temperature.

### 1.4 By long-term condition

- **COPD and others at risk of hypercapnia:** target saturation **88–92%** (94–98% for everyone
  else) — BTS 2017 hospital summary [O]. In the Oxford database 48,898 of 251,266 admissions
  (19.5%) were "at risk" of type 2 respiratory failure and 1,394 (0.55%) had it documented;
  even so **77.4% of documented T2RF admissions had at least one SpO2 above 92% on air**
  (98.7% of the not-at-risk), and their SpO2 distribution is bell-shaped (Pimentel 2019 [O],
  figures read through Europe PMC). So a COPD patient's resting SpO2 is best drawn around
  90–94% on air, not pinned at 88–92%.
- **Hypertension:** 78% of 22,834 adults admitted for non-cardiac reasons had at least one
  hypertensive BP reading in hospital (Rastogi 2021, JAMA Intern Med [OA]; threshold not in the
  abstract). Tarassenko 2011 [O]: a systolic of 190 is in the top centile of at-risk inpatients.
- **Atrial fibrillation:** "lenient" control is resting rate <110 (met by 97.7% in RACE II),
  "strict" <80 (met by 67%) (Van Gelder 2010 [OA]). Heart failure with AF: median discharge
  pulse 75 (IQR 69–84) (Xing 2022 [OA], 1,760 patients).
- **Heart failure:** median discharge pulse 76 (IQR 66–86) in HFrEF, 80 (70–89) without a
  beta-blocker; 71% ≥70 (OPTIMIZE-HF, DeVore 2016 [OA]). Ontario discharge pulse distribution:
  40–60 14.7%, 61–70 23.9%, 71–80 28.9%, 81–90 18.7%, >90 13.9% (Habal 2014 [OA], n 9,097;
  shares *Derived* from counts). 46.7% of acute HF patients were in AF (Rosa 2020 [OA]).
- **Diabetes, chronic kidney disease, obesity:** no opened source gives their effect on resting
  vital signs on a ward. Not found.
- **How sure:** Medium for COPD target and HF pulse; Low for hypertension size.

## 2. Measurement noise and artefact

### 2.1 Respiratory rate

- **Preferred digits:** in 368 inpatients on one day across US hospitals, recorded RR median 18
  vs directly counted 16 (median difference 2, p<.001); **71.8% of recorded values were 18 or 20
  against 13.0% of true counts** (Semler 2013, "flash mob" [OA]). In 36,966 admissions the
  maximum daily RR was 18 or 20 on **75% of hospital days**; peaks at 18, 20, 22, 24 and almost
  no odd values (Badawy 2017 [O], Figure 1). Oxford manual RR IQR 16–18 (Watkinson 2018 [O]).
- **Manual vs reference:** triage nurses' RR SD 3.3 against 4.8 for a 60-s criterion count —
  nurses compress the spread (Lovett 2005 [OA]). A 15-s count ×4 has a normalised RMS error of
  15% against a 1-min count, κ 0.59, and tends to overestimate (Takayama 2020 [OA]). On three
  respiratory wards, an automated device read 2.5/min higher than nurses (limits of agreement
  −7.9 to +12.9); manual readings peaked at 20 and 24 (Gonem 2026 [OA]).
- **Not measured at all:** UK point-prevalence surveys found RR recorded in 6.0% of patients in
  2001, rising to 77.9% by 2005 after outreach and an EWS (Odell 2007 [OA]); in a Japanese
  hospital RR was about 3% of all vital-sign measurements before a rapid-response system
  (Hamada 2025 [OA]). Smith & Oakey 2006 [OA]: an EWS could be derived for only 69.7% of 3,739
  sets, mostly because a parameter was missing.
- **For the model:** recorded RR = true RR + bias (+1 to +2), snapped to even numbers, with a
  strong pull to 18 or 20 when the true rate is roughly 14–22. Assumed shape; anchored by the
  72%/13% figures.

### 2.2 Oxygen saturation

- **Device accuracy:** FDA 510(k) guidance [O]: typical specification **Arms ≤3.0%**
  (transmittance), ≤3.5% (ear clip, reflectance), tested over SpO2 70–100%, per ISO
  80601-2-61. FDA safety communication (2021) says cleared devices are typically within 2–3% of
  arterial values and are least accurate below 80% [X — the FDA page would not open; not used].
- **Skin pigmentation:** occult hypoxaemia (SaO2 ≤88% while SpO2 reads 92–96%) in 10.2% of White
  and 21.5% of Black patients before ECMO (Valbuena 2022 [OA]; critically ill, not ward).
- **Artefact share on ward spot checks:** not found. Tarassenko 2011 [O] judged monitor artefact
  "relatively low in number" from smooth distribution curves, with no figure.

### 2.3 Blood pressure

- **Validated automated device vs reference:** AAMI/ESH/ISO universal standard, criterion 1 —
  mean difference ≤5 mmHg with SD ≤8 mmHg over 255 paired readings from ≥85 subjects; criterion
  2 limits the per-subject SD (e.g. 5.49 mmHg at a mean of 4.2) (Stergiou 2019 guidance [O]).
  A device that passes can still be 13 mmHg off in about 1 reading in 6.
- **Manual vs automated in hospital:** manual readings up to 15 mmHg higher in ICU/CCU/ED
  patients (Mirdamadi 2017 [OA]); a Dinamap "consistently under-read" systolic and diastolic
  (Heinemann 2008 [OA], no size in abstract). Reference-observer agreement in validation
  studies must be within 5 mmHg in most pairs (Stergiou 2019 [O]).

### 2.4 Temperature, pulse, consciousness

- **Temperature by site** (mean ± 2 SD, healthy adults): oral 35.73–37.41, tympanic 35.76–37.52,
  axillary 35.01–36.93, rectal 36.32–37.76 °C (Geneva 2019 [OA]). Device error per reading:
  not found.
- **Pulse** error (oximeter or automated cuff vs ECG): not found in an opened source.
- **AVPU/ACVPU** inter-observer error: not found.

### 2.5 Between consecutive observations in the same patient

**Not found.** No opened source reports the SD of change between consecutive observation sets in
a stable ward patient. Badawy 2017 [O] gives only between-patient coefficients of variation for
maximum RR (0.26 on admission, 0.16 on discharge day). The model must assume it (see
Assumptions).

## 3. How often observations are late or missed

- **Late and missed:** 32 wards, 2.86 million complete sets, Portsmouth 2012–15 (Redfern 2019
  [O]): "delayed" = more than 33% past the due time, "missed" = more than 67% past. **31.3% of
  sets delayed and 17.1% missed overall; in high-acuity patients (NEWS >5), 53.5% delayed and
  44% missed.** Ward-to-ward: missed 5.5% (surgical high care) to 45.2% (neuro rehabilitation).
  Protocol: NEWS 0 at least 12-hourly, NEWS 2 at least 6-hourly. Same group: 16% of
  observations missed across 138,133 admissions (Griffiths 2018 [OA]).
- **In hours:** a "missed" 12-hourly observation is more than 20 h after the last; a missed
  hourly one more than 1 h 40 min (*Derived* from the definition). Median delay in hours: not
  found.
- **By hour of day:** scheduled observations were taken **73% of the time between 12:00 and
  17:59 but 25% between 00:00 and 05:59** (p<.001), across all acuity levels (Hands 2013, as
  reported in Hope 2018 [O]). Of patients with ViEWS 7–8 at 20:00–23:59, **47.4% had no
  observation in the next 6 h**; ViEWS ≥9, 31.2% (Hands 2013 [OA], 950,043 sets). This replaces
  the assumed `m2_obs_missed_high_score_night` (0.35) with a sourced 0.31–0.47.
- One trust's target: 80% of observations "on time", where on time is within 133% of the
  interval (Hope 2018 [O]).
- **Grouping:** low-NEWS (<3) observations are bunched to ward activity peaks, so they come
  early or late to fit the round (Noë 2022 [OA], 8 wards, Wales).
- **Ward load:** each RN hour per patient-day and each HCA hour lowers missed observations
  (IRR 0.983 and 0.954; Redfern 2019 [O]). An observation set takes about 5 min (3 min 45 s at
  the bedside; Dall'Ora 2020 preprint [OA]).
- **How sure:** High for the Portsmouth figures (one hospital, electronic system with
  reminders); Medium for transfer to other hospitals.

## 4. Aggregate scores added up wrong

| Setting | Wrong | Source |
|---|---|---|
| Paper EWS, Legionnaires' outbreak, 2,607 scored sets | 21.9% of sets; 24.4% of patients who should have triggered did not | Smith & Oakey 2006 [OA] |
| NEWS, acute medical ward, 370 patients | 18.9% of patients | Kolic 2015 [OA] |
| Paper EWS overnight, ward charts | 21% | Gordon & Beckett 2011 [OA] |
| Paper EWS, ED / acute assessment unit, 102 patients | 27% / 21%, mostly under-scored | Austen 2012 [OA] |
| Classroom, paper vs hand-held (VitalPAC) | 29% vs 10% wrong entries; 14% vs 5% wrong action | Prytherch 2006 [OA] |
| Nurses, paper vs hand-held vs hand-held on the ward at 4 weeks | 42% vs 4% vs 12% wrong | Mohammed 2009 [OA] |
| Paediatric vignettes, paper vs electronic | 44.3% vs 5.4% wrong | Sefton 2017 [OA] |

- Clifton 2015 [OA] (16,795 paper sets, 200 surgical patients) found "errors" were not random:
  sets that should have alerted were more often mis-scored after runs of zero scores, and
  incomplete sets more often hid an alert. Its abstract figures are not used as values (the
  direction of two of them is unclear in the record read).
- **How sure:** Medium that paper totals are wrong about 20% of the time (four settings agree,
  18.9–27%); errors lean toward under-scoring. Electronic charts that compute the total remove
  arithmetic errors; what remains is mis-entry (4–12% in the hand-held studies). Data are
  abstract-only.

## 5. Bedside capillary glucose

- **Values:** 126 US hospitals, 9.6 million non-ICU point-of-care readings (2007):
  patient-day-weighted mean **166 mg/dL (9.2 mmol/L)**; >180 mg/dL (10 mmol/L) in 31.7%; <70
  mg/dL (3.9 mmol/L) in 3.5% (Cook 2009 [OA]). Type 2 inpatients in Austria: median daily BG
  170 mg/dL, fasting 152 (Kopanz 2021 [OA]).
- **Who has diabetes:** 18% of English hospital beds (NaDIA 2019 [O]); severe hypoglycaemia
  (<3.0 mmol/L) in the last 7 days of stay in 7% of inpatients with diabetes (12% in 2010);
  injectable rescue 1.4% (NaDIA 2019 [O]). Hyperglycaemia in 38% of patients in one US hospital
  (26% known diabetes, 12% new) (Diabetes Canada ch. 16 [O], citing Umpierrez).
- **How often checked:** before meals and at bedtime (4 a day) in patients who eat; every 4–6 h
  if nil by mouth or on continuous enteral feed (Diabetes Canada ch. 16 [O]); at least four times
  daily for type 1 (secondary source [X]). Targets: pre-meal 5–8 mmol/L, random <10 (Diabetes
  Canada [O]). Only 43% of surgical inpatients with diabetes had CBG recorded at every
  perioperative stage (NaDIA 2019 [O]). Actual tests per patient-day: not found.
- **Meter error:** ISO 15197:2013 requires ≥95% of results within ±15 mg/dL (0.83 mmol/L) below
  100 mg/dL (5.55 mmol/L) and within ±15% at or above; 14 of 18 current meters met it (Pleus
  2020 [OA]); repeatability CV ≤2.4% (Jendrike 2019 [OA]). Poor perfusion can make capillary
  values misleading (Diabetes Canada [O]).
- **Without diabetes:** resting capillary glucose in non-diabetic inpatients not found in an
  opened source.
- **How sure:** Medium (US 2007 values; UK insulin practice similar in targets).

## Not found

- **Within-patient variation between consecutive observations** for any sign (searched Europe
  PMC for "within-patient", "intra-individual", "consecutive measurements", "short-term
  variability" with ward/inpatient; general web search).
- **Share of sets at NEWS 0** in all-comer ward patients (Forster 2018 full text would not open).
- Pulse and BP by age in ward inpatients (Churpek 2015 full text would not open).
- Effect of diabetes, CKD and obesity on resting vital signs.
- Share of artefactual oximeter readings at ward spot checks; pulse-reading error; AVPU error;
  thermometer error per reading.
- Quantified manual vs automated BP difference in ward inpatients.
- Median delay of a late observation in hours; observations per hour-of-day curve (Noë 2022 and
  Hands 2013 full texts would not open).
- Tests per patient-day of bedside glucose; non-diabetic inpatient glucose values.

## Assumptions it would need

All *Assumed* in the register rows.

1. **Visit-to-visit variation** (true physiology plus measurement) in a stable patient, as SD of
   the difference between consecutive sets: pulse 6 bpm, systolic 10 mmHg, SpO2 1.5%,
   temperature 0.3 °C, true RR 2/min. Basis: each is at or just above the device error (§2) and
   well inside the between-patient SD (§1.1).
2. **Recorded RR rule:** recorded = true + 1, rounded to an even number; when true is 14–22,
   recorded is 18 or 20 with probability 0.6. Anchored to 72%/13% (Semler) and 75% of days
   (Badawy).
3. **Share at NEWS 0** about 35% (range 20–45%) — only as a check on the readings model.
4. **Mis-entry on electronic charts** 5% of sets (range 2–12%), none arithmetic.
5. **Hourly profile of observation taking:** rounds at about 06:00, 10:00, 14:00, 18:00, 22:00,
   with the midnight–06:00 completion of scheduled sets one-third of the afternoon rate (from
   the 73% vs 25%).

## Where restricted data would help

- **MIMIC-IV** (`chartevents` for ICU, `MIMIC-IV-ED vitalsign` for ED) would give
  within-patient SD between consecutive nurse-charted sets, RR digit preference, age gradients
  of every sign, and point-of-care glucose frequency per patient-day (`labevents`). It is ICU
  and ED, not ward, so would need scaling.
- **eICU** `vitalPeriodic` vs `nurseCharting` would separate device noise from charting noise
  for SpO2, pulse and RR.

## Sources opened

- Smith GB et al. Crit Care Med 2016 — MET criteria vs NEWS; Table 1 (vital-sign means, oxygen,
  AVPU) and Table 2 (NEWS sensitivity/specificity). [O]
  https://eprints.whiterose.ac.uk/104932/1/MET_vs_NEWS_CCM_postprint.pdf
- Watkinson PJ et al. Resuscitation 2018;129:55-60 — manual centile EWS; Table 1 and score
  bands. [O] https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6062656/fullTextXML
- Tarassenko L et al. Centile-based EWS, Resuscitation 2011 — Tables 1–3, Figures 1–2. [O]
  https://ora.ox.ac.uk/objects/uuid:7d7e4fad-de10-45a5-ae1b-03585037a0dc/files/m02c8c3cad42a013a226354b47e00f88c
- Badawy J et al. BMJ Qual Saf 2017;26:832-6 — whole paper. [O]
  https://escholarship.org/uc/item/1ds1w1d6
- Redfern OC et al. BMJ Open 2019 — staffing and timeliness of observations; methods, results,
  Table 2. [O] https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6773325/fullTextXML
- Hope J et al. J Clin Nurs 2018 — background figures from Hands 2013; trust target. [O]
  https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6001445/fullTextXML
- Pimentel MAF et al. Resuscitation 2019 — NEWS vs NEWS2; population table, T2RF SpO2. [O]
  https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6995996/fullTextXML
- BTS oxygen guideline 2017, summary for hospital use (web appendix 3). [O]
  https://www.brit-thoracic.org.uk/document-library/guidelines/emergency-oxygen/web-appendix-3-summary-of-guideline-for-hospital-use
- FDA. Pulse Oximeters — Premarket Notification Submissions [510(k)s] guidance (2013), Table 3.
  [O] https://www.fda.gov/regulatory-information/search-fda-guidance-documents/pulse-oximeters-premarket-notification-submissions-510ks-guidance-industry-and-food-and-drug
- Stergiou G et al. Key recommendations for validation studies, AAMI/ESH/ISO universal standard
  (2019) — criteria 1 and 2. [O]
  https://ora.ox.ac.uk/objects/uuid:bfa57abe-b668-4ca9-9a1c-2402e94e4316/files/mcf1cc489ad47ff41dc835aa027a38015
- NHS Digital/HQIP. National Diabetes Inpatient Audit 2019, full report — prevalence, harms,
  surgical CBG. [O]
  https://www.hqip.org.uk/wp-content/uploads/2020/11/REF165a_NaDIA2019_Full-Report-v1.0_snapshot_FINAL-13-11-2020.pdf
- Diabetes Canada Clinical Practice Guidelines, ch. 16 In-hospital management of diabetes —
  recommendation 2, targets, prevalence. [O] https://www.diabetes.ca/chapter-16
- Abstracts read through Europe PMC [OA] (https://www.ebi.ac.uk/europepmc/webservices/rest/search):
  Hands 2013 (PMID 23603474); Smith & Oakey 2006 (16480345); Clifton 2015 (26141302); Kolic 2015
  (25703784); Gordon & Beckett 2011 (21515526); Austen 2012 (22685696); Prytherch 2006
  (16806641); Mohammed 2009 (19127227); Sefton 2017 (27832032); Semler 2013 (23197319); Lovett
  2005 (15635313); Takayama 2020 (32187444); Gonem 2026 (41240250); Odell 2007 (17420083); Hamada
  2025 (40210248); Geneva 2019 (30976605); Gomolin 2007 (17570315); Güneş 2008 (18705705); Gries
  1996 (8989066); Shapiro 2023 (37500721); Rastogi 2021 (33369614); Van Gelder 2010 (20231232);
  Xing 2022 (34982055); DeVore 2016 (26920611); Habal 2014 (24297690); Rosa 2020 (32140546);
  Valbuena 2022 (34592317); Mirdamadi 2017 (28761452); Heinemann 2008 (18715391); Griffiths 2018
  (30516947); Dall'Ora 2019 (30782743); Dall'Ora 2020 preprint (PPR252014); Noë 2022
  (35620181); Cook 2009 (20013863); Kopanz 2021 (32935559); Pleus 2020 (31958308); Jendrike 2019
  (30547683).
