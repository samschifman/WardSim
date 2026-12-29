# M2 — Context that changes what a reading means

Track M2 of phase H104 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`), under `M0-protocol.md`.
Proposed numbers are in `M2-register-rows.csv` (Pass `M2`, names `p6_`). **[O]** full text opened,
**[OA]** abstract only. "Derived" means computed here from the source's own counts.

## The answer in a paragraph

A real US chart reliably holds **one** thing that changes how a reading should be taken: a **code
status**. In 21 US community hospitals only 2.1% of emergency admissions had no code status order
within 6 hours, and the first order was a limit of some kind in **17.5%** (do not resuscitate, DNR,
15.3%), rising from 2.4% DNR under 65 to 48.7% at 85 and over. The others are recorded patchily. On
the medical-surgical floors of one US hospital 19% of patients were on oxygen, **43%** of those had
an oxygen order and about half of the orders named a target saturation, so roughly **one in five**
patients on oxygen had a written target; in the UK, where it is a national standard, it was 53%.
**Changed calling criteria** are recorded for 2 to 7% of admissions in Australia; no US figure was
found. A long-standing **cognitive impairment** is missing from the coded record in about **61%** of
the older US inpatients who have it. How often a usual blood pressure or pulse is written down was
**not found**. For patients with chronic lung disease, a large share of raised scores are their usual:
50% of observations scored above 5 while they were stable or going home. **Limits on treatment can be
modelled: both halves are met.** They are present in about 10 to 14% of the patients a US team is
called to, and a call for such a patient does much the same work at the bedside but sends far fewer
to intensive care (16.5% against 42.3% in the US hospital; 2.0% against 9.4% in the Australian one).

## Q1. What the record says about a patient's usual state

### A prescribed oxygen saturation target

| Figure | Value | Denominator | Source |
|---|---|---|---|
| On supplemental oxygen | 19% (153) | 811 adults, medical-surgical floors, one US tertiary hospital | Devoe 2021 [OA] |
| Has any oxygen order | 43% | those 153 | Devoe 2021 [OA] |
| Order names a target range | 52% | patients with an order | Devoe 2021 [OA] |
| Has a written target (derived) | about 22% | patients on oxygen, 0.43 x 0.52 | derived |
| On oxygen | 14% (7,741) | 55,208 inpatients, 180 UK hospitals, 2015 | BTS audit [O] |
| Prescription with target / order without target / no order | 52.7% / 4.8% / 42.5% | those 7,741 | BTS audit [O] |
| Target 94–98 / 88–92 / patient's own range | 56% / 35% / 9% | 4,083 with a target | BTS audit [O] |
| Within / below / above the target | 69% / 9.5% / 21.5% | 4,476 observation rounds | BTS audit [O] |

- The US figure is one hospital and an abstract; **Medium** for "often missing", **Low** for the exact
  22%. (The abstract's in/above/below shares add to 105%, so they are not used.)
- The UK share with a target rose from 10% in 2008 to 40% in 2009, after a national guideline, and only
  to 52.7% by 2015. The US figure sits below it, as one would expect with no such national audit.
- In the US hospital every COPD patient on oxygen was above 92%.
- **Wrong scale.** NEWS2's second oxygen scale is a UK device. A single-hospital UK audit reporting
  30.2% of COPD inpatients on the wrong scale was seen **only in a search extract** (Thorax 2022
  supplement, P120) and is not used. The register already holds the share of admissions at risk of, and
  with documented, hypercapnic failure (`p5_copd_t2rf_spo2_on_air`: 19.5% and 0.55%), and the target
  itself (`p5_copd_spo2_target`).

### Changed calling criteria

| Figure | Value | Denominator | Source |
|---|---|---|---|
| Admissions with changed criteria | 1.7% (768) | 45,912, Australian tertiary, 17 months | Crouch 2021 [O] |
| Patients with changed criteria | 6.8% (271, derived) | 4,009 admitted, large regional Australian hospital, 12 months | Chinthamuneedi 2023 [OA] |
| On one day | 6.0% (26) | 430 ward inpatients, two Melbourne hospitals | Sprogis 2021 [OA] |
| Among patients a team was called to | 63.4% (393) | 620, one Australian hospital | Ganju 2019 [OA] |

- What is changed (Crouch): blood pressure 36.8% of alterations, oxygen saturation 27.4%, heart rate
  24.0%, respiratory rate 6.8%; one sign only in 94.8% of patients.
- When, among the 109 with a team call (Crouch): before the call in 26.9%, after it in 39.8%, the rest
  at the call or unknown. So much of what is recorded is a result of calls, not a standing baseline.
- These patients do worse, not better: death in hospital 9.5% against 1.1% (Crouch). A changed
  criterion is **not** a mark of a harmless reading. Whether changing criteria is itself harmful is
  disputed (Sprogis finds no harm; Chinthamuneedi and Ganju do).
- Australia only. Whether and how often US hospitals do this was **not found**. **Low** for our setting.

### Long-standing confusion, and new confusion

- **The impairment is often not in the record.** Of 997 patients aged 65 and over admitted to medicine at
  a US urban public hospital, 43% (424) screened as cognitively impaired on admission; **61%** of those
  had no code for it. Those missed had milder impairment. 38% of the impaired had delirium on at least
  one day (Boustani 2010 [OA]). The screen cannot tell long-standing impairment from delirium already
  present, so 61% overstates a little the missing *baseline*. **Medium**.
- **New confusion is under-recorded too.** In 13,908 UK emergency admissions, 20% screened positive for
  delirium (4AT of 4 or more) but only 4.3% (594) were scored anything but alert on NEWS2: sensitivity
  17.8%, specificity 99.1% (Vardy 2022 [O]). Derived: about 84% of those not alert were 4AT positive.
  **High** for the UK; the US does not score this way.
- **The word "delirium" is rarely used.** In 25 confirmed cases at US veterans' hospitals, physicians'
  notes named it in 1 and discharge summaries in 4, nurses' notes in none, though 14 of 25 nurses' notes
  described its signs (Hope 2014 [O]). Small; **Low** for the numbers, useful for the form: words, not a
  code.
- The register already has dementia's coded prevalence (`p5_ltc_prevalence_all_adult_stays`, 6.2%, and by
  service and journey) and delirium's odds with dementia (`p5_dementia_delirium_or`). Coded prevalence
  is what the *record* shows, not what is *true*.

### A usual blood pressure or pulse

**Not found.** No study opened says how often a chart states either as the patient's usual. What a chart
does hold is the diagnosis (hypertension, atrial fibrillation), whose prevalence is in the register, and
earlier readings, from which a reader may infer it.

### Which usual states a US chart holds

| State | In the chart | Missing | Sure |
|---|---|---|---|
| Code status order | 86–98% of admissions | 2.1% at 6 h in a system that requires it; 14% in one academic hospital | High / Medium |
| Oxygen target, if on oxygen | about 22% | about 78% | Low–Medium |
| Cognitive impairment, coded | about 39% of those who have it, 65+ | about 61% | Medium |
| Changed calling criteria | US not found; 2–7% of Australian admissions | not measurable | Low |
| Usual blood pressure, usual pulse | not found | not found | — |

## Q2. How many raised scores are the patient's usual

- **Chronic hypoxaemia:** with NEWS, 50% of observations taken when stable or at discharge scored above
  5, and 32% above 6; allowing for the usual saturation brought these to 18% and 14% (78 admissions, two
  Welsh hospitals; Eccles 2014 [OA]). **Medium**.
- **Chronic respiratory disease:** Danish staff could override the score for a chronic value. It lowered
  scores in 40% of the 11,266 patients, and moved 51.5% of the scores in the two highest response bands
  to a lower band. It also **lost sensitivity** for death or intensive care within 48 h (Pedersen 2018
  [OA]). **High** for size; it measures what staff called usual, which was sometimes wrong.
- **COPD exacerbation at admission:** 74.7% scored 5 or more on NEWS, 71.6% on NEWS2, and 62.1% if the
  88–92% scale were given to all; deaths among those then scored low stayed similar, 3.5% against 3.1%
  (2,645 patients, six UK hospitals; Echevarria 2019 [O]). So only about 3 to 13 points in 100 are the
  scale; most of the raised score is acute illness. **High**.
- **All ward patients:** the share of raised scores that are a patient's usual was **not found**. The
  register's `p5_news_ge5_encounter_share` (87.8% of those reaching 5 have no event) is an upper bound
  only: no event is not the same as usual.

**A real record does not always separate the two patients.** A saturation of 89% in someone with COPD and
no written target may be usual or new, and the chart alone does not say.

## Q3. Limits on treatment

### How often present

| Who | Share | Source |
|---|---|---|
| US, admitted through the emergency department, first order | full 82.5%, partial 1.5%, DNR 15.3%, comfort care 0.7% (227,525; 21 community hospitals of one system, 2008–12) | Kim 2016 [O] |
| — DNR by age: under 65 / 65–84 / 85+ | 2.4% / 17.9% / 48.7% | same |
| — any limit by age | 3.1% / 20.8% / 54.2% | same |
| US, adult stays in the national sample, coded | DNR 6.3% (2016) to 7.7% (2019) (23.4 million records; see note) | Rachoin 2024 [O] |
| US, 65+, by hospital, coded | median 9.2%, IQR 5.2–14.8%; median odds ratio between hospitals 2.65 | Walkey 2017 [O] |
| US, pneumonia, present on admission, coded | 12.3% (768,015; 646 hospitals); a further 4.1% later | Sheehan 2024 [O] |
| Netherlands, on the ward on a given day | DNR 27.5%, none recorded 8.8% (1,136; 13 hospitals) | Schluep 2020 [O] |

- The **orders** (Kim) are the better source for our setting: community hospitals, orders not codes. It
  covers emergency admissions only, so elective surgery should be lower (no figure found). The national
  figure is lower because it counts codes and all stays, including younger ones.
- Note on Rachoin: its methods say only stays with one of twelve serious diagnoses were kept, but its
  counts (5.8 million a year, over 90% with neither a DNR code nor palliative care, mean age 56.5) look
  like all adult stays. The paper does not settle it: **Low**, a lower bound only.
- No US count on the ward on a given day was found. The Dutch one is higher, as longer stays of
  older patients would make it, but the country's practice also differs.
- Hospitals differ widely; a single rate stands for one hospital, not for all.

### When recorded, and how often missing or wrong

- **When:** nearly all at admission (2.1% had none by 6 h; Kim). Of those admitted for full treatment,
  8.5% (15,932 of 187,664) had a limit added later, at a median of 3.0 days under 65, 2.3 at 65–84 and
  1.4 at 85+. Of those admitted with a limit, 7.6% had it reversed at least once, median 0.9 days.
- **Missing:** 14% of 720 COVID-19 patients at one US academic hospital had no order (Epler 2022 [OA]).
  Of US patients whose *earlier* stay had a limit, 10.4% had no active order this time, 3.6% after an
  alert was built (Jacobson 2026 [OA]; 713 patients over both periods).
- **Recorded is not discussed:** where policy required an order for everyone, a discussion was documented
  at admission for 44% of patients who later had a call (Dargin 2014 [O]).
- **Inconsistent between places in the chart:** in Toronto, of 187 medical inpatients, 20% had complete
  and consistent documentation, 14% none, 65% some inconsistency and 20% one that mattered clinically
  (Weinerman 2015 [OA]). Paper and electronic sources mixed; **Low** for a US electronic record.

### Among the patients a team is called to

| Limit already in place | Denominator | Source |
|---|---|---|
| 9.9% (115, derived) | 1,156 activations, US 350-bed tertiary | Dargin 2014 [O] |
| 13.5% (83, derived) | 616 patients, US academic | Arnold 2026 [O] |
| 15.7% (198) | 1,258 patients, Australia | Coventry 2013 [OA] |
| 20.3% (105) | 518 patients, 7 hospitals, 3 countries | Jones 2012 [OA] |
| 26.9% (1,751, derived) | 6,499 patients, Australian regional hospital | Dalton 2022 [O] |

US 10 to 14%; elsewhere 16 to 27%. A review of 31 studies shows the spread (0 to 45%, mostly 5 to 34%;
PMC6348551 [O]).

### What a call for such a patient does

| | Limit already in place | No limit in place | Source |
|---|---|---|---|
| Sent to intensive care, US | **16.5%** (19 of 115) | **42.3%** (440 of 1,041, derived) | Dargin [O] |
| Sent to telemetry, US | 2.6% | 6.2% (derived) | Dargin [O] |
| Length of the call, US, median (IQR) | 50 min (30–75) | 60 (40–90) where code status did not change | Dargin [O] |
| Died in hospital, US | 27% of patients | 17% of all patients called to | Dargin [O] |
| Limit reversed at the call, US | 15 activations, about 13% of those with one (derived) | — | Dargin [O] |
| Sent to intensive care, Australia | **2.0%** | **9.4%** | Coventry [OA] |
| Left on the ward | 92.4% | 80.3% | Coventry [OA] |
| Critical-care treatment at the bedside | 24.2% | 25.8% (no difference) | Coventry [OA] |
| Ward treatment at the bedside | 88.9% | 90.1% (no difference) | Coventry [OA] |
| Called for worry | 48.5% | 33.9% | Coventry [OA] |
| Had an earlier call | 30.8% | 18.0% | Coventry [OA] |
| Told not to call again | 2.5% | 0.9% (P = 0.06) | Coventry [OA] |

- **New limits:** 5.0% of US activations (58) ended in a new DNR order, or 5.6% of those without one
  (derived); 36.2% of these still went to intensive care and 43% died in hospital (Dargin). This agrees
  with, and is lower than, L4's "over 10%" of calls with a code-status change (Lyons 2019).
- Patients with a limit, before or after the call, were more likely to die in hospital: 48.4% against
  12.3% (Jones 2012). That mixes in limits set *because* the patient was dying; do not use it for a
  limit already in place.
- **A DNR order is not a bar to intensive care in the US.** In pneumonia, 31.6% with a DNR on admission
  went to intensive care and 30.6% without, though fewer were ventilated (11.9% against 14.8%). This
  cuts against a simple rule; the calls data above are the ones that answer the question asked.
- Both comparisons are unadjusted: patients with a limit are older (81 against 70, in both studies'
  comparisons) and sicker.

**Suggested use.** Keep the register's overall share of calls going to intensive care (30%, Lyons, in L4)
and apply the **ratio** for a limit already in place: 0.39 (US), range 0.21 to 0.39 (derived). The US
hospital's own 40% is above the national 30%, so its ratio travels better than its rate.

## Verdict on the row

**Row b: part-sourced.**

1. **Usual states in the record.** *Sourced:* code status, its age gradient, when it is set and how often
   absent; cognitive impairment missing from codes. *Part-sourced:* the oxygen target (one US hospital,
   abstract). *Left out for want of US sources:* changed calling criteria (Australian figures only), a
   documented usual blood pressure or pulse (nothing).
2. **Limits on treatment.**
   - *How often present on a ward:* **met**, by proxy: US orders at admission by age (High). A US count of
     patients on the ward on a given day was not found.
   - *What a response-team call for such a patient does:* **met** (Medium): one US hospital and one
     Australian, in agreement on direction and roughly on size.
   - So limits on treatment **can be modelled**, for the DNR order. Finer limits (no intubation, no
     intensive care) can be recorded (1.5% partial code in the US) but what a call does for each
     separately was not found.

## Not found

- How often a chart states a usual blood pressure or pulse: two searches of the web and of Europe PMC.
- Changed calling criteria in US hospitals: every study found was Australian, or Danish for overrides.
- The share of "new confusion" scores that are really long-standing dementia: guidance and simulation
  only; Vardy does not split by dementia.
- A US ward-day prevalence of DNR orders; DNR prevalence for elective admissions.
- DNR status among calls in the US national registry; US intensive-care use after a call by **type** of
  limit. Bedside interventions by code status in the US (only Coventry has them).
- The size and split of the UK wrong-scale audit: the abstract itself was not reached.

## Assumptions it would need

- That a limit recorded at admission persists on the ward but for the changes above.
- A lower rate for elective admissions than for emergency ones; no source for how much lower.
- That what holds for a DNR order holds for a partial code.
- If a usual blood pressure or pulse is written in the record at all, its frequency is *Assumed*.

## Where restricted data would help

MIMIC-IV and eICU carry code status and charted oxygen targets with times; either would give a US
share by day of stay. The GWTG-MET registry would give outcomes of calls by prior code status.

## Sources opened

"Page tool" means the page was read
through a tool that extracts from it, not line by line, so the independent check should start with those.

1. Kim YS et al. Natural history of changes in preferences for life-sustaining treatments. J Am
   Geriatr Soc 2016;64:981.
   https://pmc.ncbi.nlm.nih.gov/articles/PMC4882256/ [O] — tables and results, by page tool, twice.
2. Rachoin JS et al. Factors associated with DNR status and palliative care (National Inpatient
   Sample 2016–19). Palliat Med Rep 2024.
   https://pmc.ncbi.nlm.nih.gov/articles/PMC11319862/ [O] — abstract, results, Table 1.
3. Walkey et al. Hospital variation in DNR orders. Ann Am Thorac Soc 2017;14:1485.
   https://pmc.ncbi.nlm.nih.gov/articles/PMC6138054/ [O] — whole letter, by page tool.
4. Sheehan MM et al. Present-on-admission DNR orders in pneumonia. South Med J 2024;117:165.
   https://pmc.ncbi.nlm.nih.gov/articles/PMC10914325/ [O] — results, by page tool.
5. Schluep M et al. Communication in DNR orders in Dutch hospitals. Resuscitation 2020.
   https://repub.eur.nl/pub/127569/Repub_127569.pdf [O] — abstract, results, Table 2.
6. Dargin JM et al. End-of-life care after MET-implemented DNR orders. J Hosp Med 2014;9:372.
   https://cdn.mdedge.com/files/s3fs-public/pdfs/journals/jhm2183.pdf [O] — whole paper.
7. Coventry C et al. RRT calls to patients with a pre-existing NFR order. Resuscitation 2013.
   https://pubmed.ncbi.nlm.nih.gov/23376582/ [OA].
8. Jones DA et al. Role of the MET in end-of-life care. Crit Care Med 2012.
   https://pubmed.ncbi.nlm.nih.gov/21926596/ [OA].
9. Dalton NS et al. Long-term survival after a MET call. Crit Care Resusc 2022.
   https://pmc.ncbi.nlm.nih.gov/articles/PMC10692633/ [O] — Table 1 (limits before and at the call).
10. Arnold JM et al. Palliative care and rapid response events. 2026.
    https://pmc.ncbi.nlm.nih.gov/articles/PMC13629844/ [O] — methods, results, Table 1.
11. O'Driscoll R. BTS Emergency Oxygen Audit Report 2015 (published 2016).
    https://brit-thoracic.org.uk/media/219414/bts-emergency-oxygen-audit-report-2016-final-290416.pdf
    [O] — pages 1–5.
12. Devoe NC et al. An audit of oxygen supplementation in a large tertiary hospital. 2021.
    https://pubmed.ncbi.nlm.nih.gov/33148065/ [OA] — authors' address is in Massachusetts.
13. Crouch S et al. Altered rapid response calling criteria. 2021, accepted manuscript.
    https://openaccess.city.ac.uk/25099/1/Crouch%20et%20al_Altered%20rapid%20response%20calling%20criteria_accepted-31072020.pdf
    [O] — abstract, results, tables.
14. Boustani M et al. Recognition of cognitive impairment among hospitalized elders. J Hosp Med 2010.
    https://pubmed.ncbi.nlm.nih.gov/20104623/ [OA].
15. Vardy ER et al. NEWS2 and delirium detection. Clin Med 2022.
    https://pmc.ncbi.nlm.nih.gov/articles/PMC9761437/ [O] — by page tool.
16. Pedersen NE et al. NEWS modifications in chronic respiratory disease. Acta Anaesthesiol Scand 2018.
    https://pubmed.ncbi.nlm.nih.gov/29072311/ [OA].

Used for a supporting point: Eccles 2014 https://pubmed.ncbi.nlm.nih.gov/24056390/ [OA]; Echevarria 2019
https://pmc.ncbi.nlm.nih.gov/articles/PMC6817986/ [O], alerts and Table 3; Sprogis 2021
https://pubmed.ncbi.nlm.nih.gov/33712324/ [OA]; Chinthamuneedi 2023
https://pubmed.ncbi.nlm.nih.gov/35113481/ [OA]; Ganju 2019 https://pubmed.ncbi.nlm.nih.gov/30857510/ [OA];
Hope 2014 https://pmc.ncbi.nlm.nih.gov/articles/PMC3985575/ [O], results; Epler 2022
https://pubmed.ncbi.nlm.nih.gov/34967678/ [OA]; Jacobson 2026 https://pubmed.ncbi.nlm.nih.gov/42343081/
[OA]; Weinerman 2015 https://pubmed.ncbi.nlm.nih.gov/25851257/ [OA]; review of 31 studies
https://pmc.ncbi.nlm.nih.gov/articles/PMC6348551/ [O], Tables 1–2.

The abstracts marked [OA] were read through Europe PMC's public interface; the PubMed links are to the
same records.
