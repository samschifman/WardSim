# L2b — Trouble that begins in hospital

Track L2b of the part 5 research (`L0-protocol.md`). It answers, for each kind of harm that starts
after a patient is admitted, how often it happens, after what exposure, how soon, how it shows in
what a ward measures, and what catches or prevents it.

**The answer in a paragraph.** Two of these are well enough measured to model directly. *Low blood
glucose in inpatients with diabetes* is common and fast: about one admission in five with diabetes
has at least one capillary glucose below 4.0 mmol/L (72 mg/dL) and about one in ten goes below
3.0 mmol/L (54 mg/dL); most episodes fall in the first two days of the stay, cluster a few hours
after meals and overnight, recur in about half the patients who have one, and scale steeply with
treatment — 1.5% of type 2 patients on metformin alone versus 33% on a rapid plus long-acting plus
intravenous insulin combination. Around surgery the published incidence in patients with type 2
diabetes is lower (about 10.7% below 3.9 mmol/L, 1.8% below 3.0) but the drivers are the same:
pre-operative subcutaneous insulin, long diabetes duration, low BMI, and swinging glucose. *Infection
acquired after admission and the sepsis that follows it* is rarer per patient but far more lethal:
on any day about 3.2% of US inpatients have a healthcare-associated infection, pneumonia is the
commonest, about 1 hospitalisation in 200 develops hospital-onset sepsis (defined as starting on
hospital day 3 or later), and those patients die at 33% against 1.6% for patients who never develop
sepsis — a three-fold adjusted hazard. Hospital-onset sepsis comes mostly from the lungs
(non-ventilator pneumonia is 44% of its infectious causes), not from lines and catheters (device
bundles were implicated in only 9% of the preventable cases). Pressure injury, falls with injury and
harm from missed care are measured less consistently; the best numbers are UK audits — 6.6% point
prevalence of pressure ulcers of which about a third were acquired in hospital, 6.63 falls per 1,000
occupied bed days of which 0.19 caused moderate harm or worse, and 16% of scheduled observations
missed overall but 44% missed in the patients scoring NEWS ≥ 6.

Everything here is content, not engine. The engine needs only: a per-exposure hazard that can grow
with time exposed, a delay from onset to first measurable sign, and a rule that writes a reading.
No condition, drug or device name belongs in `engine/`.

---

## 1. How often, per admission or per 1,000 patient-days, and in whom

### 1a. Low blood glucose in inpatients with diabetes (priority)

Oxford University Hospitals, 17,658 inpatients with diabetes across 32,758 admissions, July 2014 to
August 2018, all networked bedside glucose meters linked to electronic prescribing
([Ruan et al., *Diabetologia* 2020](https://europepmc.org/article/MED/32300821)) [O]:

| Measure | Value | Definition |
|---|---|---|
| Level 1 hypoglycaemia, per admission | **21.5%** | any blood glucose < 4.0 mmol/L |
| Level 2 hypoglycaemia, per admission | **9.6%** | any blood glucose < 3.0 mmol/L |
| Level 1, type 1 diabetes | **37%** | vs 18% in type 2 |
| Recurrence (type 2, given ≥ 1 episode) | **51%** level 1, **39%** level 2 | |
| Recurrence (type 1, given ≥ 1 episode) | **55%** level 1, **45%** level 2 | |

Two or more low readings within a 2-hour window counted as one episode. Confidence **High** for the
headline incidences (one very large linked dataset, consistent with the national audit below);
**Medium** for the sub-group splits.

The national audit agrees. NaDIA 2016 (quoted inside the JBDS guideline, below) reported 20% of
inpatients with diabetes having ≥ 1 episode < 4.0 mmol/L and 8.4% having ≥ 1 episode < 3.0 mmol/L in
the seven days before audit day. NaDIA 2017 gave 18.4% and 7.0%.

Severe episodes and rescue, from the
[National Diabetes Inpatient Audit, England 2019 full report](https://www.hqip.org.uk/wp-content/uploads/2020/11/REF165a_NaDIA2019_Full-Report-v1.0_snapshot_FINAL-13-11-2020.pdf)
(15,479 inpatients, 188 of 193 eligible sites, snapshot day, harms counted over the last 7 days of
stay) [O]. A *severe* episode there is < 3.0 mmol/L:

| Group | ≥ 1 severe episode in last 7 days, 2019 |
|---|---|
| Type 1 | **27.0%** (28.0% in 2010 — no significant fall) |
| Type 2 on insulin | **12.0%** |
| Type 2 non-insulin (includes sulfonylurea) | **2.4%** |
| Type 2 diet only | **1.5%** |
| All inpatients with diabetes | **6.8%** (11.8% in 2010) |
| Needed injectable rescue (IV glucose or IM glucagon) | **1.4%** (190 patients; 2.4% in 2010) |

Diabetes prevalence among inpatients was **18.1%** in 2019 (14.5% in 2010), up to 25–31% at eleven
sites. Confidence **High** — near-complete national participation, consistent across audit years.

Other harms in the same audit, useful as background rates: hospital-acquired DKA in **3.6%** of
inpatients with type 1 diabetes (at any point in the stay), hospital-acquired HHS in **0.2%** of
those with type 2, and a new diabetic foot ulcer in **1.1%** of all inpatients with diabetes.
Note the audit's own warning that its continuous sister collection (NaDIA-Harms) ascertains only
6–20% of these cases, so the snapshot figures are the better estimate.

### 1b. Infection acquired after admission, and sepsis from it (priority)

**Point prevalence of all healthcare-associated infection.** US multi-state point-prevalence survey,
12,299 patients at 199 hospitals, 2015
([Magill et al., *NEJM* 2018, CDC author manuscript](https://stacks.cdc.gov/view/cdc/104339/cdc_104339_DS1.pdf)) [O]:
overall **3.2%** of inpatients (95% CI 2.9–3.5), down from 4.0% (3.7–4.4) in 2011. By type, per 100
patients in 2015:

| Infection | Per 100 patients, 2015 (95% CI) | 2011 |
|---|---|---|
| Pneumonia (all) | **0.89** (0.74–1.10) | 0.98 |
| — non-ventilator pneumonia | **0.58** (0.46–0.73) | 0.59 |
| Gastrointestinal (mostly *C. difficile*) | 0.74 (0.60–0.91) | 0.76 |
| Surgical-site infection | **0.56** (0.44–0.71) | 0.97 (fell, p < 0.001) |
| Bloodstream infection | 0.41 (0.31–0.55) | 0.44 |
| — central-line-associated | **0.30** (0.22–0.42) | 0.37 |
| Urinary tract infection | **0.32** (0.23–0.43) | 0.58 (fell, p = 0.003) |
| — catheter-associated | **0.20** (0.13–0.29) | 0.39 |

Of the 346 non-surgical infections with a location recorded, **57.5% were on ordinary wards or
nurseries**, 36.4% in critical care and 6.1% in step-down/mixed acuity. Device prevalence on the day:
urinary catheter **18.7%**, central catheter **16.9%**. Confidence **High**.

**Non-ventilator hospital-acquired pneumonia (NV-HAP)** is the single most useful number for a ward
simulator. 284 US hospitals (VA and HCA), 6,022,185 hospitalisations, electronic surveillance
definition
([Jones et al., *JAMA Netw Open* 2023](https://europepmc.org/article/MED/37200031)) [O]:

- **0.55 events per 100 admissions** (95% CI 0.54–0.55) and **0.96 per 1,000 patient-days**
  (0.95–0.97). Facility rates ranged 0 to 1.44 per 1,000 patient-days.
- **74.9% occurred outside intensive care.**
- Crude inpatient mortality **22.4%** vs 1.9% for all hospitalisations; a further **8.0%** discharged
  to hospice; median length of stay 16 days (IQR 11–26) vs 4 (3–6). NV-HAP may account for about
  **7.3% of all hospital deaths**.
- Patients had a median of 6 comorbidities; heart failure 29.5%, neurological conditions 25.2%,
  chronic lung disease 19.6%, cancer 16.7%.

Confidence **High** for the rate, **Medium** for the mortality attribution (the 7.3% is modelled).

A second, independent and more recent US figure: AHRQ HCUP Statistical Brief #319 (Feb 2026, 38
states, administrative data with present-on-admission flags)
([PDF](https://hcup-us.ahrq.gov/reports/statbriefs/sb319-nonventilator-hospital-acquired-pneumonia.pdf)) [O]
gives NVHAP at **767.2 per 100,000 hospital stays in 2023** (0.77%), peaking at 909.5 in 2021.
Gradient by comorbidity count is steep and directly usable: **188.6** per 100,000 with no comorbid
condition, 368.2 with one, 540.8 with two, 733.7 with three, **1,207.3 with four or more**. By age:
284.8 (18–39), 821.6 (40–64), 1,005.9 (65–74), 955.6 (75+). Male 970.3 vs female 609.4. Confidence
**High** (national, five years), though administrative coding over-counts relative to the clinical
definition above — the two differ by about 40%.

**Hospital-onset sepsis.** 136 US hospitals, 2.2 million hospitalisations, 2009–2015, CDC Adult
Sepsis Event criteria applied to electronic clinical data
([Rhee et al., *Crit Care Med* 2019, CDC author manuscript](https://stacks.cdc.gov/view/cdc/80738/cdc_80738_DS1.pdf)) [O]:

- 95,154 sepsis cases (4.3% of hospitalisations); **11,534 (12.1%) hospital-onset**, which is
  **0.5% of the whole hospitalised cohort** — 1 in 200 admissions.
- Hospital-onset sepsis is defined as blood culture, first antibiotic day *and* organ dysfunction all
  occurring on **hospital day 3 or later** (day 1 = day of admission).
- 42.0% were already in an ICU on the day of onset; 60.7% were admitted to ICU at some point.
- Sources: intra-abdominal 20.6%, urinary 24.1%, pneumonia 23.9%, skin/soft tissue 6.9%; positive
  blood cultures in 18.8%.

A more recent, finer-grained series: 9 hospitals, 558,037 admissions, updated Adult Sepsis Event
criteria requiring onset on **hospital day 4 or later**, with 250 chart reviews
([Manzoor et al., *JAMA Netw Open* 2026](https://europepmc.org/article/MED/41362632)) [O]:
**5,212 of 558,037 (0.9%)** of admissions had hospital-onset sepsis. Of 250 reviewed events, 198
(79%, 95% CI 74–84) were attributable to infection and 52 (21%) to non-infectious causes (bleeding
14%, cardiac ischaemia/arrhythmia 14%, hypovolaemia 12%). Among the infectious ones:

| Source | Share of 198 infection-related events |
|---|---|
| Respiratory | **56%** |
| — of which non-ventilator hospital-acquired pneumonia | **44%** of all |
| Primary bloodstream | 17% |
| Intra-abdominal | 15% |
| Met criteria for a currently reportable HAI (CLABSI/CAUTI/SSI/*C. diff*) | only **13%** |

Confidence **High** for the incidence and source split (two independent clinical-data cohorts agree
within a factor of two); the difference between 0.5% and 0.9% is explained by the day-3 vs day-4
threshold and by case mix.

**Device-associated rates on wards.** NHSN pooled means for 2012, adult inpatient wards (the most
recent published ward-level pooled means; NHSN now reports standardised infection ratios instead)
([Dudeck et al., *AJIC* 2013](https://www.cdc.gov/nhsn/pdfs/datastat/2012-data-summary-nhsn.pdf)) [O]:

| Ward type | CLABSI / 1,000 central-line-days | Central-line utilisation | CAUTI / 1,000 catheter-days | Catheter utilisation |
|---|---|---|---|---|
| Medical | 0.9 | 0.17 | 1.5 | 0.16 |
| Medical/surgical | **0.8** | **0.15** | **1.4** | **0.18** |
| Surgical | 0.8 | 0.17 | 1.7 | 0.22 |
| Orthopaedic | 0.5 | 0.11 | 1.2 | 0.26 |
| Telemetry | 0.9 | 0.13 | 1.4 | 0.19 |

Utilisation is device-days per patient-day, so a medical/surgical ward patient has roughly a 15%
chance of having a central line and an 18% chance of having a urinary catheter on any given day.
Confidence **Medium** — the values are solid but from 2012; both rates have since fallen (NHSN
reports an 8% CLABSI and 8% CAUTI decrease in ward locations between 2022 and 2023 alone).

**Surgical-site infection.** UKHSA Surgical Site Infection Surveillance Service, NHS hospitals in
England, five years to March 2024
([SSISS annual report 2023 to 2024](https://assets.publishing.service.gov.uk/media/67879dc22cca34bdaf58a23e/SSISS-annual-report-2023-to-2024.pdf)) [O]:

| Category | Operations | Inpatient + readmission SSI risk | Inpatient-only incidence density / 1,000 post-op patient-days |
|---|---|---|---|
| Hip replacement | 173,326 | **0.5%** (0.4–0.5) | **0.2** (0.2–0.3) |
| Knee replacement | 172,773 | **0.4%** (0.3–0.4) | **0.1** (0.1–0.1) |
| Repair of neck of femur | 97,439 | 0.7% (0.7–0.8) | 0.3 |
| Reduction of long bone fracture | 16,737 | 0.8% (0.7–0.9) | 0.4 |
| Large bowel | 10,717 | **8.5%** (7.9–9.0) | 7.1 |
| Small bowel | 1,924 | 8.5% (7.3–9.8) | 6.1 |
| Cholecystectomy | 597 | 4.7% (3.1–6.7) | 5.3 |
| Spinal | 29,376 | 1.1% (1.0–1.2) | 0.6 |
| Limb amputation | 694 | 3.7% (2.5–5.4) | 1.7 |

Confidence **High** — mandatory national surveillance with large denominators. The key modelling
caveat is that for short-stay operations like hip and knee replacement, **45.5% to 98.9% of SSIs
were caught on readmission rather than during the index stay**, so the inpatient-only density is the
number a ward simulator should use for the index admission.

### 1c. Pressure injury

UK national pressure ulcer and wound audit, 24 NHS trusts, 121 randomly selected wards, 2,239
patients fully assessed with full skin inspection, 2014
([Smith et al., *J Tissue Viability* 2016, part 1](https://eprints.whiterose.ac.uk/id/eprint/92090/11/1-s2.0-S0965206X15000935-main.pdf)) [O]:

- **160 patients (7.1%)** had an existing pressure ulcer; weighted prevalence **6.6%** (95% CI
  5.3–8.0). A further 14.4% had a non-pressure wound only.
- Of the 184 patients found to have an existing ulcer by audit and/or Safety Thermometer, **67
  (36.4%) had a hospital-acquired ("new") ulcer**; 70.1% had one present on admission.
- **Hospital-acquired is defined as developing 72 hours or more after admission.**
- Reporting is poor: the Safety Thermometer had a weighted sensitivity of **48.2%** (95% CI
  35.4–56.7) and the incident reporting system an unweighted sensitivity of **53.4%** (46.3–60.4);
  under-reporting was **68%** for hospital-acquired ulcers against 56% for present-on-admission ones.

Confidence **High** for the prevalence (direct skin inspection, random ward sample); **Medium** for
the hospital-acquired share (point prevalence, not an incidence denominator). The global
meta-analysis figures often cited — 12.8% pooled prevalence, 8.4% hospital-acquired, 5.4 per 10,000
patient-days, stage I 43.5% and stage II 28.0% (Li, Lin, Thalib and Chaboyer, *Int J Nurs Stud* 2020;
105:103546) — were **seen only in search extracts [X]**: both PubMed and the publisher refused
automated access. They are recorded here as context and are **not** used as values.

### 1d. Falls with injury

National Audit of Inpatient Falls, England and Wales, organisational data for calendar year 2014,
all acute trusts and local health boards
([NAIF 2015 report](https://www.hqip.org.uk/wp-content/uploads/2019/10/National-Audit-of-Inpatient-Falls-Audit-report-2015.pdf)) [O]:

| Measure | Value |
|---|---|
| Reported falls per 1,000 occupied bed days (OBD) | **6.63** mean; range 0.82–19.20; IQR 5.46–7.70 |
| Falls causing moderate harm, severe harm or death, per 1,000 OBD | **0.19** mean; range 0.01–2.00; IQR 0.11–0.21 |
| Earlier NPSA national figures (2005–6) | 5.6 acute, 8.6 community, 3.8 mental health |

That is a harm-causing share of about **2.9%** of reported falls (0.19 / 6.63) at the
moderate-or-worse level — much lower than the "25–50% of falls cause injury" figure usually quoted,
because the NAIF numerator excludes minor injury. More than 240,000 falls are reported each year in
England and Wales and more than 3,000 hip fractures a year follow a fall in hospital. Confidence
**High** for the two per-OBD rates (national, defined denominator), **Medium** for the derived harm
share. US NDNQI figures (3.56 falls and 0.93 injurious falls per 1,000 patient-days; 26.1% of falls
injurious; medical units 4.03, surgical 2.76, medical-surgical 3.62) were **seen only in search
extracts [X]** — PMC served a bot challenge — so they are context, not values.

### 1e. Harm from care given wrongly or missed

**Missed observations.** 32 general wards of one English acute trust, 2 years,
all vital signs taken on an electronic system with a NEWS-driven monitoring protocol
([Griffiths et al., *Health Serv Deliv Res* 2018;6(38)](https://njl-admin.nihr.ac.uk/document/download/2021662)) [O]:

| Measure | Value |
|---|---|
| Observations missed, overall | **16%** |
| Observations missed, high acuity (NEWS ≥ 6) | **44%** |
| Observations missed, low acuity (NEWS ≤ 3) | **9%** |
| Share of all observations taken in low-acuity patients (NEWS ≤ 3) | 71% |
| Share of all observations taken in high-acuity patients (NEWS ≥ 6) | 6% |
| Share of observations recorded as taken by healthcare assistants | 15% (ward range 1–39%) |
| Mean length of stay / in-hospital death | 6.8 days / 4.1% |

An observation counted as missed if it was not taken within the interval the trust's NEWS schedule
required; the denominator is observations *due*. The trust's schedule, which is also the cleanest
published statement of what a ward owes a patient at each score, is in §5 below. Confidence **High**
for the measurement (complete electronic capture), **Medium** for generalising one trust's
compliance.

**Medicine errors.** NaDIA 2019 [O]: **30.4%** of inpatient drug charts had at least one medication
error in the last 7 days (44.5% in 2010); **16.8%** a prescription error; **18.4%** a glucose
management error; **18.2%** an insulin error. By diabetes type, charts with any error: type 1
**37.2%**, type 2 on insulin **40.3%**, type 2 non-insulin 23.4%, type 2 diet only 19.7%. Confidence
**High**.

---

## 2. After what exposure, and how risk grows with time exposed

### 2a. Urinary catheter — the clearest per-day hazard

The CDC's current NHSN manual (January 2026) states it plainly
([NHSN Patient Safety Component manual, chapter 7](https://www.cdc.gov/nhsn/pdfs/pscmanual/7psccauticurrent.pdf)) [O]:

> each day the indwelling urinary catheter remains, a patient has a **3%–7% increased risk** of
> acquiring a catheter-associated urinary tract infection

and that **12%–16% of adult hospital inpatients** will have a catheter at some point in the stay.
The older CDC guideline background page
([CDC CAUTI background](https://www.cdc.gov/infection-control/hcp/cauti/background.html)) [O] frames
the same number as the daily risk of *bacteriuria* (3–10% per day, approaching 100% by 30 days), of
which **75–90% is asymptomatic** and **fewer than 5%** becomes bacteraemic. The honest reading for a
model: the 3–7%/day hazard is for colonisation, and a surveillance-definition CAUTI arises in a small
fraction of those. That reconciles with the NHSN ward rate of 1.4 per 1,000 catheter-days (§1b),
which is 0.14% per catheter-day, roughly 2–5% of the colonisation hazard.

Confidence **High** that this is the published per-day figure; **Medium** on which endpoint it
applies to, because the two CDC pages word it differently. **The surveillance clock is also a
threshold, not a ramp**: NHSN only counts a CAUTI when the catheter has been in place **more than 2
consecutive days**, day of placement being day 1.

A large single-centre cohort (Letica-Kriegel et al., *BMJ Open* 2019, 61,047 catheterisations;
CAUTI-free survival 97.3% at 10 days, 88.2% at 30, 71.8% at 60, rising non-linearly per day, with
cerebrovascular disease HR 1.78 and paraplegia HR 1.40) was **seen only in search extracts [X]** —
the journal returned 403. Its survival curve is the shape a model wants; it should be re-sourced
before use.

### 2b. Central line

Same structure: NHSN ward pooled mean **0.8–0.9 CLABSI per 1,000 central-line-days** (§1b), i.e.
roughly **0.08–0.09% per line-day** on an ordinary adult ward. Utilisation 0.15 line-days per
patient-day. No published per-day escalation curve for ward central lines was found; see **Not
found**.

### 2c. Surgery

The exposure is the operation and the hazard is concentrated in the first weeks after it (§3).
Risk is overwhelmingly determined by the *kind* of operation, not by time on the ward — a 20-fold
spread from knee replacement (0.4%) to large bowel surgery (8.5%). Confidence **High**.

### 2d. Immobility

Pressure injury is the immobility harm, and the UK audit's **72-hour** rule is the only hard
timing number found [O]. No opened source gave a hazard per immobile day. See **Not found**.

### 2e. Fasting, insulin and the operation (priority)

**What the fast does.** UK guidance omits the drugs most likely to cause a low glucose on the day of
surgery
([Dhatariya and Brown, *Diabetes & Primary Care* 2022;24:13–14, summarising Centre for Perioperative
Care 2021](https://diabetesonthenet.com/wp-content/uploads/DPC_24-1_13-14.pdf)) [O]:

- **Sulfonylureas: omit on the day of surgery**; evening dose allowed once eating again.
- **SGLT2 inhibitors**: omit the day before and the day of surgery and while food or fluids are
  restricted.
- **Acarbose, meglitinides**: omit if not eating.
- **Metformin**: continue if once or twice daily; skip the lunchtime dose.
- **Pioglitazone, DPP-4 inhibitors, GLP-1 receptor agonists**: take as normal.

The same source: more than **323,000 operations a year in the UK are on people with diabetes, 15% of
all operations**. NaDIA 2019 [O]: **80.2%** of elective surgical inpatients with diabetes were
prioritised on the list to avoid prolonged starvation — so about one in five was not.

**How much hypoglycaemia follows.** 1,410 inpatients with type 2 diabetes having elective surgery,
Xiangya Hospital, China, July–December 2019
([Han et al., *BMC Surgery* 2022;22:1601](https://europepmc.org/article/MED/35538461)) [O]:
**10.7% level 1** (3.0–3.9 mmol/L, i.e. 54–70 mg/dL) and **1.8% level 2** (< 3.0 mmol/L / < 54 mg/dL)
during the perioperative period. Multivariable odds ratios:

| Factor | OR (95% CI) |
|---|---|
| BMI < 18.5 kg/m² | **5.13** (1.32–20.03) |
| Standard deviation of blood glucose ≥ 3.0 mmol/L | **2.88** (1.63–5.09) |
| Diabetes duration ≥ 10 years | **2.74** (1.51–4.95) |
| Pre-operative subcutaneous insulin (vs oral/other) | **1.82** (1.02–3.26) |

Model AUROC 0.715, Hosmer–Lemeshow p = 0.765. Intra-operative glucose was monitored 2-hourly, or
hourly for patients on insulin or outside the target range.

A second Chinese cohort of 440 diabetic surgical patients
([Liu et al., *Int J Endocrinol* 2023](https://europepmc.org/article/MED/37692566)) [O] found
**24.78%** with post-operative glucose < 3.9 mmol/L, with operation time OR 1.267 (1.021–1.573) and
pre-operative C-peptide OR 2.372 (1.11–5.069) as risks, and BMI OR 0.894 (0.823–0.972) and
pre-operative fasting glucose OR 0.859 (0.748–0.985) protective. Notably, the rate varied with who
managed the glucose: **30.3%** under ward self-management, 26.7% with endocrinology consultation,
**16.4%** under a hospital-wide glucose management service.

Confidence **Medium** for the perioperative numbers: both cohorts are single-centre, retrospective
and Chinese, and the thresholds differ (3.9 vs 3.0 mmol/L). Their *direction* and *relative* effects
are consistent with the UK inpatient data; the absolute level should be calibrated against §1a.
**No US or UK cohort reporting perioperative hypoglycaemia incidence specifically for knee or hip
replacement was found** — see **Not found**.

**How insulin regimen scales the hazard.** The strongest gradient found, from the Oxford cohort [O]:
in type 2 diabetes the level 2 rate ran from **1.5% on metformin alone** to **33% on rapid-acting
analogue + long-acting analogue + intravenous insulin**. Patients on an insulin-analogue plus
intravenous insulin combination had a **50% increased risk** of clinically significant
hypoglycaemia. Sulfonylurea was used by 19.6% of the cohort. Confidence **High** for the endpoints
of the range, **Low** for intermediate regimens (the paper gives them only in a figure).

The JBDS guideline [O] adds the qualitative risk list: strict control, previous severe
hypoglycaemia, long type 1 duration, impaired awareness, severe hepatic dysfunction, **impaired renal
function including renal replacement**, **sepsis**, inadequate treatment of a previous episode,
increasing age, alcohol, and malabsorption. It also records that sulfonylurea risk is "often
underestimated and ... frequently prolonged", that elderly patients and those with renal impairment
are at particular risk, and that the UK Hypoglycaemia Study Group found **equivalent severe
hypoglycaemia in type 2 patients on sulfonylurea and on insulin of under two years' duration**.

---

## 3. How soon after admission or exposure

| Harm | Timing | Source | Conf. |
|---|---|---|---|
| Hypoglycaemia | **Most episodes in the first ~50 hours** of admission; incidence falls sharply thereafter. Corrected for the number still in hospital, the level 2 rate in type 2 diabetes stayed **constant over the first 100 hours** | Ruan 2020 [O] | High |
| Hypoglycaemia, within the day | Two clear spikes **about 3 hours after lunch and after dinner** (after correcting for how many tests are done each hour); separately, episodes < 2.9 mmol/L are most likely **overnight and first thing in the morning**, and nocturnal episodes are commoner on sulfonylurea (75.3%) than insulin (59.3%) | Ruan 2020 [O]; JBDS citing Ulmer 2015 and Rajendran 2014 [O] | High / Medium |
| Hospital-onset sepsis | By definition **day 3 or later** (Rhee) or **day 4 or later** (updated criteria, Manzoor). Median length of stay in affected patients 19–21 days vs 4 days in patients who never develop sepsis | Rhee 2019, Manzoor 2026 [O] | High |
| Surgical-site infection | **Median time to infection 16 days across all categories**: small bowel 7 d, large bowel 8 d, reduction of long bone fracture 18 d, repair of neck of femur 19 d, **hip replacement 22 d (IQR 21 d)**, **knee replacement 25 d (IQR 33 d)**. 95th centiles 103 d (hip) and 262 d (knee) | SSISS 2023–24 [O] | High |
| Pressure injury | Counted as hospital-acquired from **72 hours** after admission | UK PU audit [O] | Medium (a definition, not an onset distribution) |
| NV-HAP | Surveillance requires **2 or more days of stable or improving oxygenation first**, then a sustained deterioration — so earliest detection is around hospital day 3 | Jones 2023 [O] | Medium |

Follow-up windows matter for any SSI model: UKHSA follows non-implant operations for **30 days** and
implant operations for **one year** for deep/organ-space infection (30 days for superficial).

---

## 4. How each first shows in what a ward measures

### 4a. Hypoglycaemia (priority)

The measurement *is* the bedside capillary glucose; there is no vital-sign precursor worth modelling.
From the
[JBDS inpatient hypoglycaemia guideline, 4th edition](https://www.mkuh.nhs.uk/wp-content/uploads/2021/03/JBDS_HypoGuideline_4th_edition_FINAL.pdf) [O]:

| Threshold | Meaning |
|---|---|
| **< 4.0 mmol/L (72 mg/dL)** | "any blood glucose less than 4.0 mmol/L should be treated" in an inpatient — the trigger |
| **3.0–3.9 mmol/L (54–70 mg/dL)** | level 1 / mild |
| **< 3.0 mmol/L (< 54 mg/dL)** | level 2 / severe (NaDIA and Oxford use this) |
| **< 2.9 mmol/L** | the level at which overnight clustering is reported |

Severity in the guideline's treatment algorithm is by *behaviour*, not by number — a distinction a
simulator should keep:

- **Mild**: conscious, orientated, able to swallow.
- **Moderate**: conscious and able to swallow, but confused, disorientated or aggressive.
- **Severe**: unconscious, fitting, very aggressive, or nil by mouth.

Symptoms, from the Edinburgh Hypoglycaemia Scale as reproduced in the guideline: *autonomic* —
sweating, palpitations, shaking, hunger; *neuroglycopenic* — confusion, drowsiness, odd behaviour,
speech difficulty, incoordination; *general malaise* — headache, nausea. The guideline instructs that
hypoglycaemia "must be excluded in any person with diabetes who is acutely unwell, drowsy,
unconscious, unable to co-operate, presenting with aggressive behaviour or seizures". So in NEWS
terms the ward sees it as a **consciousness change**, which is exactly a NEWS "new confusion /
V, P or U" trigger, with tachycardia and sweating as supporting signs. Confidence **High** for the
thresholds and symptom list; **Low** for any quantitative mapping of glucose to pulse or respiratory
rate, which no opened source provided.

**How often it is looked for around surgery.** NaDIA 2019 [O], capillary glucose recorded:

| Stage of the perioperative pathway | Elective | Emergency | Total |
|---|---|---|---|
| Surgical safety checklist sign-in and sign-out | 66.3% | 63.6% | 64.4% |
| Anaesthetic chart during surgery (if > 1 h) | 62.2% | 54.9% | 57.5% |
| Theatre recovery | 72.6% | 68.9% | 70.2% |
| On arrival on the ward | 85.8% | 85.6% | **85.5%** |
| **All four** | 47.0% | 40.6% | **43.0%** |

Confidence **High**. This is the measurement-opportunity model: even in a well-run pathway, roughly
one episode in seven is not looked for on return to the ward, and fewer than half of patients are
covered at every stage.

### 4b. Infection and sepsis

The electronic NV-HAP surveillance definition used by Jones et al. [O] is a usable
"what the ward measures" rule: **a sustained deterioration in oxygenation for 2 or more days in a
non-ventilated patient**, concurrent with **abnormal temperature or white cell count**, plus chest
imaging and 3 or more days of new antibiotics. Importantly, the broad oxygenation trigger alone fired
in **5.1 per 100 admissions / 8.9 per 1,000 hospital days** — about nine times as often as confirmed
NV-HAP. That ratio is a direct estimate of the false-positive burden of oxygenation-based
deterioration detection on a ward, and is probably the single most useful number in this track for
anyone tuning an alerting agent. Confidence **High**.

Organ dysfunction in the Adult Sepsis Event definition, as used by Manzoor [O] — i.e. what a record
must contain for sepsis to be called — is: two systolic blood pressures < 90 mmHg, or mean arterial
pressure < 65, or vasopressor start (cardiovascular); high-flow nasal cannula, non-invasive or
invasive ventilation (respiratory); lactate > 2.0 mmol/L; creatinine rise (kidney); plus bilirubin
and platelet criteria. In Rhee's cohort hospital-onset cases met the criteria more often through
**vasopressors (48.0% vs 30.5%)** and **mechanical ventilation (25.4% vs 21.8%)** and less often
through lactate (31.2% vs 41.5%) and creatinine doubling (26.2% vs 40.1%) than community-onset
cases — they are recognised later, when already in shock. SOFA at onset was median 4 vs 3.

The NHSN symptomatic CAUTI criteria [O] are the bedside signs: an indwelling catheter in place more
than 2 consecutive days, **plus at least one of fever > 38.0 °C, suprapubic tenderness,
costovertebral angle pain or tenderness** (urgency, frequency and dysuria cannot be used while the
catheter is in), **plus a urine culture with ≤ 2 species, at least one bacterium at ≥ 100,000
CFU/mL**. For a simulator this means a catheterised patient's CAUTI most often presents as an
isolated fever — one NEWS point from temperature, two if ≥ 39.1 °C.

### 4c. The others

Pressure injury shows as a skin finding, not a vital sign; the audit's point is that **it shows only
if someone looks** (full skin inspection found 7.1% where the routine prevalence tool found 4.7%).
Falls are events, not readings. Missed care shows as an absent row in the observation record, which
is exactly what the Griffiths work measured.

---

## 5. What prevents or catches it, and by how much

### 5a. Treating hypoglycaemia — the numbers a simulator needs (priority)

From the JBDS guideline [O]:

| Step | Rule |
|---|---|
| Mild | 15–20 g quick-acting carbohydrate (5–7 Dextrosol, 4–5 Glucotabs, 150–200 mL pure fruit juice, or 60 mL Glucojuice) |
| Recheck | **after 15 minutes** (10–15 minutes for moderate and enteral-fed patients) |
| Repeat | **up to 3 times** until glucose > 4.0 mmol/L; if still low, call a doctor and consider IV 10% glucose at 600–800 mL/h or 1 mg IM glucagon |
| Moderate | 2 tubes of 40% glucose gel if not cooperative but able to swallow; 1 mg IM glucagon if ineffective |
| Severe | stop IV insulin, call a doctor urgently, **75 mL 20% glucose or 150 mL 10% glucose IV over 15 minutes**, or 1 mg IM glucagon; recheck after 10 minutes |
| After recovery | 20 g long-acting carbohydrate (40 g if glucagon used); **do not omit subsequent insulin**; continue capillary glucose monitoring for **24 to 48 hours** |
| Glucagon | **may take up to 15 minutes to work**, and may be ineffective in undernourished patients, severe liver disease and repeated hypoglycaemia |

Resolution probabilities, which are what a model actually needs:

- **15 g carbohydrate resolved 32–63%** of episodes after one treatment; **20 g resolved 55–89%**
  (Vindedzis et al., as reported in the guideline).
- Waiting matters: with 20 g, **55% adequately treated after a 5-minute wait vs 89% after 10
  minutes**. The guideline therefore sets a **minimum 10-minute** interval before retesting.
- Under-treatment is common and costly: of episodes monitored by CGM, **30% were under-treated**
  (< 10 g) and 38% over-treated (> 20 g); under-treated patients had a **57% chance of still being
  hypoglycaemic at the repeat test**, against **30%** for adequately treated and 26% for
  over-treated.

Confidence **High** for the algorithm (national guideline), **Medium** for the resolution
percentages (small studies, mostly in type 1 outpatients, quoted at second hand inside the
guideline). A UK multi-hospital audit quoted in search results found a **median time to repeat
capillary glucose of 80 minutes and fewer than 10% rechecked within 15 minutes, with 4.4% never
rechecked [X]** — not opened, so recorded as context only, but it is the right shape for a
"care as delivered, not as written" model.

### 5b. Preventing perioperative hypoglycaemia

- **Omit the drugs** (§2e). Confidence High that this is the guidance; no effect size found.
- **Prioritise on the list to avoid prolonged starvation** — done for 80.2% of elective patients
  (NaDIA 2019 [O]). No effect size found.
- **Who manages the glucose matters**: 30.3% (ward self-managed) vs 16.4% (hospital glucose
  management service) post-operative hypoglycaemia (Liu 2023 [O]) — a **relative reduction of about
  46%**, uncontrolled.
- **A ward-level prompting system.** Vascular surgery unit, three PDSA cycles over 2015–2017
  ([Singh et al., *BMJ Open Quality* 2018](https://europepmc.org/article/MED/30057957)) [O]:
  hypoglycaemia ran at **312 episodes per 1,000 diabetes days** at baseline, rose to 339 after a
  diabetes specialist nurse in-reach service, and fell by **more than 50%** only when a visible
  whiteboard "red sugar cube" alert was added. Insulin management errors fell **70%** (80% → 20% of
  cases) and patient harm events **75%** (20% → 6%). Note the negative finding: education and
  specialist in-reach alone changed nothing. Confidence **Medium** (single unit, uncontrolled
  before-after) but the direction is strongly stated.
- **Medicine errors and severe hypoglycaemia travel together**: NaDIA 2016, quoted in the JBDS
  guideline [O] — inpatients whose drug charts had more than one medication error were **more than
  twice as likely** to have a severe hypoglycaemic episode (**15.5% vs 7.5%**). Confidence **High**
  for the association; it is not causal evidence.

### 5c. Preventing hospital-onset infection and sepsis

The preventability study [O] is the most informative, because it says what the opportunities actually
were. Of 100 infection-related hospital-onset sepsis events reviewed, **31 (31%, 95% CI 23–41) were
judged potentially preventable**. Among the 58 identified opportunities:

| Opportunity | Share of 58 |
|---|---|
| Suboptimal management of a recognised infection before it progressed to sepsis | **38%** |
| Lack of NV-HAP prevention | **38%** |
| Gaps in general medical care | 10% |
| **Lapses in device-related infection prevention bundles** | **9%** |

Within the NV-HAP group: delayed dysphagia evaluation 9%, missed oral care 9%, aspiration precautions
not taken 7%, over-sedation 5%, inadequate ileus and emesis management 3%, nosocomial respiratory
virus transmission 3%. Within early infection management: subspecialty consultation delay 12%,
source control delay 10%, microbiology delay 5%.

The message for a simulator is pointed: **line and catheter bundles are not where most preventable
hospital-onset sepsis lives — oral care, aspiration risk, sedation, and the speed of acting on an
infection already recognised are**. Confidence **Medium** (250 reviews across 9 hospitals,
subjective adjudication, authors say so).

CDC estimates **17% to 69% of CAUTI may be preventable** with recommended infection control measures
[O] — a very wide band and the only CAUTI prevention effect size found in an opened source.

### 5d. Observations, staffing and escalation

The monitoring and escalation schedule in use in the Griffiths study [O] is a ready-made content
table:

| NEWS | Risk | Max interval between observations | Nurse action | Doctor action |
|---|---|---|---|---|
| 0–1 | Low | 6 h (12 h if stable for 6 h) | observations per schedule | — |
| 2 | Low | 6 h | observations per schedule | — |
| 3–5 | Medium | 4 h | inform nurse in charge | — |
| < 6 with one or more individual triggers | High | 4 h | inform doctor (FY2/SHO) | see patient within 2 h |
| 6 | High | 4 h | inform doctor (FY2/SHO) | see patient within 2 h |
| 7–8 | High | 1 h | inform doctor; consider continuous monitoring | see within 30 min; call SpR/outreach |
| ≥ 9 | Critical | 30 min | inform doctor (SpR); consider continuous monitoring | see within 15 min; call SpR/outreach |

Effect sizes from the same study [O], over the first 5 days of stay:

| Exposure | Effect on hazard of death |
|---|---|
| Each additional RN hour per patient day | **HR 0.97** (95% CI 0.94–1.00) |
| Each day with RN hours per patient day below the ward mean | **HR 1.03** (1.01–1.04) |
| Each day with RN staffing below establishment | HR 1.09 |
| Each day with HCA hours below the ward mean | **HR 1.04** (1.02–1.07), non-linear — high HCA staffing also raised it |
| Days with > 125% of mean admissions per RN | HR 1.05 (1.01–1.09) |
| Days with > 1.5 hours per patient day of temporary RN / HCA staffing | HR 1.12 / 1.05 |
| Each additional RN hour per patient day, on missed high-acuity observations | **IRR 0.98** (0.97–0.99) |
| Each additional RN hour per patient day, on length of stay | −0.23 days |

The mediation result is the one that matters for a deterioration model: **the association between RN
staffing below the mean and mortality was mediated by missed high-acuity observations** (significant
indirect effect, no direct effect); for HCA staffing it was partial. RN hours were also significantly
associated with the rate of "failure to respond" for patients with NEWS ≥ 7. The authors are explicit
that the design is observational and the effect sizes small; so is this finding. Confidence **High**
for the measured associations, **Low** for any causal reading.

### 5e. Falls and pressure injury

The 2018 Cochrane review of multifactorial falls prevention in hospitals (rate ratio **0.80**, 95% CI
0.64–1.01, 5 studies, 44,664 participants, low-quality evidence; a 2026 update gives **0.87**,
0.69–1.08) was **seen only in search extracts [X]** and is recorded as context, not as a value. No
pressure-injury prevention effect size was obtained from an opened source. Both are listed under
**Not found**.

---

## Not found

1. **Perioperative hypoglycaemia incidence in US or UK knee/hip replacement cohorts.** Searched
   repeatedly; the only cohorts with incidence figures are Chinese single-centre studies of mixed
   elective surgery. A protocol for a prospective CGM study in knee and hip arthroplasty states that
   few studies have reported hypoglycaemia in this setting, which is consistent.
2. **Sulfonylurea-specific perioperative hypoglycaemia rate.** The qualitative risk is well
   documented (JBDS, CPOC); no cohort gives a rate for sulfonylurea-treated surgical patients.
3. **A hazard per immobile day for pressure injury**, and any time-to-onset distribution. Only the
   72-hour attribution rule was found.
4. **Per-day escalation curve for central-line infection on a ward.** Only a flat per-line-day rate.
5. **Median day of onset for post-operative pneumonia** after non-cardiac surgery. Incidence figures
   abound (1.5% in a 155,266-patient VA cohort, 7.1% in a 44,740-patient cohort of over-65s — both
   snippet-only [X]); no opened source gives the timing.
6. **What share of hospital-acquired infections progress to sepsis.** The reverse direction is well
   measured (what share of hospital-onset sepsis comes from each infection), but not the forward
   conditional probability. Deriving it from §1b would require assuming both numerators share a
   denominator, which they do not.
7. **How often hypoglycaemia leads to serious harm**, other than the injectable-rescue rate (1.4% of
   inpatients with diabetes) and the audit's "patient harm event" definition (requiring third-party
   assistance; 20% → 6% in one surgical unit). Seizure, coma and death rates attributable to
   inpatient hypoglycaemia were only found in snippets [X].
8. **US fall rates and injury shares from an opened source** (PMC bot-challenged), **pressure injury
   meta-analysis figures from an opened source** (PubMed cookie gate), **Cochrane falls prevention
   effect size from an opened source**, and the **Letica-Kriegel CAUTI survival curve** (publisher
   403). All four are recorded above as [X] context only.
9. **Recent (post-2015) NHSN ward-level pooled means** for CLABSI and CAUTI. NHSN now publishes
   standardised infection ratios, which are not usable as a rate.
10. **NaDIA deep-dive report on hypoglycaemic episodes** (listed as a separate publication in the
    2019 report); the main report was opened instead.

## Assumptions it would need

Marked *Assumed* in the register where used:

- **A1.** That the Oxford per-admission incidences (21.5% / 9.6%) can stand for a US/UK general ward
  with the same medication mix. Justified by the close agreement with NaDIA 2016/2017 (20% / 8.4%
  and 18.4% / 7.0%).
- **A2.** That the perioperative *relative* risks from the Chinese cohorts transfer, while the
  *absolute* level is re-anchored on §1a. Needed because no Western perioperative cohort was found.
- **A3.** A within-day shape for hypoglycaemia built from two anchors only (post-meal spikes at
  ~3 hours; an overnight/early-morning peak for < 2.9 mmol/L). The full diurnal curve is in a figure
  that could not be read as numbers.
- **A4.** A conversion from the CAUTI colonisation hazard (3–7% per catheter-day) to a
  surveillance-definition CAUTI, taken as the ratio implied by the NHSN ward rate (≈ 0.14% per
  catheter-day). The two CDC statements are not reconciled anywhere in the literature opened.
- **A5.** A per-immobile-day pressure injury hazard, derived from the hospital-acquired share of a
  point prevalence and a mean length of stay. This is weak and should be labelled as such.
- **A6.** A probability that a hospital-acquired infection progresses to sepsis, since item 6 above
  was not found. Any value is an assumption.

## Where restricted data would help

- **MIMIC-IV / eICU** would give the glucose time series directly: the real distribution of time from
  the last meal or insulin dose to a low reading, the recovery trajectory after treatment, and the
  joint distribution of glucose with pulse, respiratory rate and consciousness — all of which §4a
  leaves as a qualitative symptom list.
- They would also give the **day of onset** distributions that §3 is missing for post-operative
  pneumonia and pressure injury, and would let the **HAI → sepsis** conditional probability (item 6)
  be computed rather than assumed.
- Decision 415 rules them out; this is noted here as the protocol requires, not as a proposal.

## Sources opened

| # | Source | What was read |
|---|---|---|
| 1 | [NaDIA England 2019 full report (NHS Digital/HQIP, Nov 2020)](https://www.hqip.org.uk/wp-content/uploads/2020/11/REF165a_NaDIA2019_Full-Report-v1.0_snapshot_FINAL-13-11-2020.pdf) | Slides 2–19 and 33–35, 49–50: severe hypoglycaemia by diabetes type, rescue treatment, DKA/HHS, foot ulcers, medication and insulin errors, perioperative CBG recording, surgical prioritisation, harms glossary, NaDIA-Harms ascertainment |
| 2 | [JBDS inpatient hypoglycaemia guideline, 4th edition](https://www.mkuh.nhs.uk/wp-content/uploads/2021/03/JBDS_HypoGuideline_4th_edition_FINAL.pdf) | Treatment algorithm, definitions, frequency in hospital, Edinburgh scale, risk-factor table, carbohydrate dose and retest-interval evidence |
| 3 | [Ruan et al., *Diabetologia* 2020;63:1299–1304, "Inpatient hypoglycaemia: understanding who is at risk"](https://europepmc.org/article/MED/32300821) | Full text: definitions, incidences, recurrence, medication gradient, timing within admission and within day |
| 4 | [Han et al., *BMC Surgery* 2022;22:1601, perioperative hypoglycaemia prediction model](https://europepmc.org/article/MED/35538461) | Full text: cohort, level 1/2 definitions and incidences, Table 2 odds ratios, monitoring protocol |
| 5 | [Liu et al., *Int J Endocrinol* 2023, post-operative hypoglycaemia predictive model](https://europepmc.org/article/MED/37692566) | Full text: 24.78% incidence, odds ratios, glucose-management-mode comparison |
| 6 | [Singh et al., *BMJ Open Quality* 2018;7:e000312, surgical wards QI](https://europepmc.org/article/MED/30057957) | Full text: baseline and post-intervention hypoglycaemia rates per 1,000 diabetes days, insulin error and harm event reductions |
| 7 | [Dhatariya and Brown, *Diabetes & Primary Care* 2022;24:13–14 (CPOC 2021 summary)](https://diabetesonthenet.com/wp-content/uploads/DPC_24-1_13-14.pdf) | Drug-omission table, 323,000 operations / 15% figure, referral-letter audit figures |
| 8 | [Rhee et al., *Crit Care Med* 2019;47:1169–1176 (CDC author manuscript)](https://stacks.cdc.gov/view/cdc/80738/cdc_80738_DS1.pdf) | Full text: hospital-onset definition, 12.1% / 0.5% incidence, sources, mortality and hazard ratios, organ-dysfunction criteria met |
| 9 | [Manzoor et al., *JAMA Netw Open* 2026, causes and preventability of hospital-onset sepsis](https://europepmc.org/article/MED/41362632) | Full text: 0.9% incidence, infection vs non-infectious split, source table, preventability and opportunity breakdown |
| 10 | [Magill et al., *NEJM* 2018;379:1732–1744 (CDC author manuscript)](https://stacks.cdc.gov/view/cdc/104339/cdc_104339_DS1.pdf) | Abstract, results, Table 4: HAI prevalence by type 2011 vs 2015, device prevalence, ward attribution |
| 11 | [Jones et al., *JAMA Netw Open* 2023;6:e2314185, NV-HAP in 284 US hospitals](https://europepmc.org/article/MED/37200031) | Full text: surveillance definition, incidence per admission and per 1,000 patient-days, oxygenation-trigger rate, outcomes |
| 12 | [AHRQ HCUP Statistical Brief #319, NVHAP 2019–2023 (Feb 2026)](https://hcup-us.ahrq.gov/reports/statbriefs/sb319-nonventilator-hospital-acquired-pneumonia.pdf) | Highlights, Figure 1, Table 1: rates per 100,000 stays by year, age, sex, comorbidity count, residence, payer |
| 13 | [CDC NHSN Patient Safety Component manual, chapter 7 (CAUTI), January 2026](https://www.cdc.gov/nhsn/pdfs/pscmanual/7psccauticurrent.pdf) | Introduction (3–7% per catheter-day, 12–16% catheterised), CAUTI definition, SUTI 1a criteria, device-day counting |
| 14 | [CDC CAUTI guideline background page](https://www.cdc.gov/infection-control/hcp/cauti/background.html) | Daily bacteriuria risk, asymptomatic share, bacteraemia share, preventable fraction, 2006 NHSN rates |
| 15 | [Dudeck et al., *AJIC* 2013;41:1148–1166, NHSN 2012 data summary](https://www.cdc.gov/nhsn/pdfs/datastat/2012-data-summary-nhsn.pdf) | Tables 3 and 5: ward-level pooled mean CLABSI and CAUTI rates and device utilisation ratios |
| 16 | [UKHSA, Surveillance of surgical site infections in NHS hospitals in England, April 2023 to March 2024](https://assets.publishing.service.gov.uk/media/67879dc22cca34bdaf58a23e/SSISS-annual-report-2023-to-2024.pdf) | Table 3 (risk and incidence density by category), time-to-infection section, readmission-capture share, follow-up methodology |
| 17 | [Smith et al., *J Tissue Viability* 2016;25:3–15, pressure ulcer reporting in NHS hospitals part 1](https://eprints.whiterose.ac.uk/id/eprint/92090/11/1-s2.0-S0965206X15000935-main.pdf) | Abstract and results: 7.1% / weighted 6.6% prevalence, hospital-acquired share, 72-hour definition, reporting-system sensitivities |
| 18 | [Coleman et al., *J Tissue Viability* 2016;25:16–25, part 2 (survey of monitoring systems)](https://eprints.whiterose.ac.uk/id/eprint/92086/12/1-s2.0-S0965206X15000947-main.pdf) | Abstract and results: variation in what trusts count as a reportable pressure ulcer |
| 19 | [National Audit of Inpatient Falls 2015 report (RCP/HQIP)](https://www.hqip.org.uk/wp-content/uploads/2019/10/National-Audit-of-Inpatient-Falls-Audit-report-2015.pdf) | Falls per 1,000 OBD, harm-causing falls per 1,000 OBD, ranges and IQRs, NPSA comparison, national context |
| 20 | [Griffiths et al., *Health Serv Deliv Res* 2018;6(38), nurse staffing, missed vital signs and mortality](https://njl-admin.nihr.ac.uk/document/download/2021662) | Executive summary, missed-observation methods and results, acuity split, Table 23 escalation policy, staffing hazard ratios and mediation |
| 21 | [Griffiths et al., *BMJ Qual Saf* 2018 (nurse staffing, nursing assistants and hospital mortality)](https://eprints.whiterose.ac.uk/141740/1/bmjqs_2018_008043.full.pdf) | Abstract and results for the companion mortality analysis |

Seen in search extracts only and **not used as values** [X]: Li et al. 2020 pressure injury
meta-analysis; Bouldin et al. 2013 NDNQI falls; Letica-Kriegel et al. 2019 CAUTI survival; Cameron et
al. 2018 and the 2026 Cochrane falls update; Arozullah VA post-operative pneumonia; the UK
time-to-recheck audit (median 80 minutes); NCEPOD 2018 *Highs and Lows*.

**Not clinically reviewed.** Per rule 6 of the protocol, where sources left gaps the best supported
assumption was taken and labelled.
