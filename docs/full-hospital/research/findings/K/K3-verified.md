# K3 — The K2 figures re-verified against opened sources (phase M2)

11 December 2026.

**Method.** Every figure in `K2-friction-scenarios-combined.md` that a candidate scenario in
`DEVELOPMENT_PLAN_PART2_5.md` §3 depends on, and that K2 does not mark [O], was looked up in
Europe PMC (REST search: PMCID and open-access status), then opened where a full text could be
reached: the NCBI BioC API for PubMed Central articles (open-access and author manuscripts),
Europe PMC `fullTextXML`, PMC pages read through the fetch tool, Unpaywall for repository and
publisher copies, and report PDFs (NCEPOD, Joint Commission, HSSIB). A figure is **confirmed** or
**corrected** only when it was read in the full text (or the accepted manuscript); a figure whose
source showed only an abstract is **could not be opened**, whatever the abstract says, and is not
used as a parameter. Re-reading an abstract did not upgrade anything.

**What refused.** The publishers BMJ (qualitysafety, emj), Elsevier/Annals of Emergency Medicine,
Wiley, NEJM, JAMA (for 2026 papers and full JAMA articles), Springer and KCL Pure all returned
HTTP 403 or a login wall to automated reading, including for papers Unpaywall lists as free
(Hands 2013, Jones 2022, Coil 2016, Liu 2011, Singer 2011, CHECKLIST-ICU 2016, Needleman 2011,
the 2026 boarder-deterioration paper). pmc.ncbi.nlm.nih.gov began serving a browser check
partway through; it was not bypassed, and the PMC articles not already read (Coppa 2021 among
them) stayed unopened. The University of Michigan news page also returned 403. Papers with no
open copy at all (most pre-2012 US journal papers) were not attempted beyond the Europe PMC and
Unpaywall look-up.

**Counts.** 98 table rows checked (a row may carry several figures from one source): 33 confirmed, 6 corrected or clarified (Kohn stay, Weiss odds ratio, K9 setting, Patel wording, Tam range, Wong 47%), 59 could not be opened. Two further rows list figures K2 already marks [O].

**Register rows.** `K3-register-rows.csv` holds 72 draft rows (prefix `m2_`, Pass `M2`) for the conditions M2 lists. Each cites only a source opened here or marked [O] in K2; 11 rows with no usable figure are `Assumed`, with a range and the reasoning.

## Figures

Scenario ids are K2's. "Opened via" names the route that worked.

| Figure as K2 states it | Scenario | Source | Status | Note |
|---|---|---|---|---|
| 57% of 1,725 RRT activations >1 h after criteria; mortality 15% vs 8%, OR 1.6 | I1 | Barwise 2016, Crit Care Med, https://europepmc.org/article/MED/26457753 | could not be opened | No open copy (Unpaywall: closed). |
| Criteria present in the 4 h before the call in 17% of 5,568 activations; respiratory delay OR 1.71 for death | I1 | Tirkkonen 2020, Resuscitation, accepted manuscript https://helda.helsinki.fi/server/api/core/bitstreams/acc9a4c1-4b58-482b-88f6-b4790833c914/content | confirmed | 927/5,568; respiratory criteria 7.5% of patients; OR 1.71 (1.29–2.27). One Australian, two Finnish hospitals, 2017–18. |
| Warning signs before 75% of arrests, not acted on in 56%, 38% potentially avoidable | I1 | NCEPOD 2012, *Time to Intervene?*, https://www.ncepod.org.uk/2012report1/downloads/CAP_fullreport.pdf | confirmed (upgraded from press release) | Table 4.9: 344/462 (74.5%). Table 4.10: acted on adequately 104/237 (43.9%), so not adequately 133/237 (56.1%); the 56% is of the 237 cases where advisors answered, not of all 344. Table 4.12: avoidable 156/413 (37.8%). Predictable 289/454 (63.7%). |
| 52 patients received CPR despite a do-not-resuscitate decision | N4 | NCEPOD 2012 (as above) | confirmed | 52 of the 122 patients whose CPR status was recorded. N4 is not a candidate; recorded for completeness. |
| Delay in treatment 8% of sentinel events, 23% of deaths | I1 | Joint Commission 2024 | already [O] | Not re-opened. |
| 41% of discharges with results returning afterwards; 9.4% actionable; physicians unaware of 61.6% | B3 | Roy 2005, Ann Intern Med, https://europepmc.org/article/MED/16027454 | could not be opened | Were 2009 (opened) cites "up to 41%" and 9% actionable in its introduction; that is a citation, not a reading. |
| Only 16% of pending tests named in the discharge summary | B3 | Were 2009, J Gen Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC2726888/ | confirmed | 482 of 2,927 tests; 25% of summaries mentioned any pending test, 13% all; follow-up provider named in 67%. Two US academic centres. |
| Inpatient results not followed up 20.04%–61.6%; emergency 1.0%–75% | B3 | Callen 2011, J Gen Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC3038104/ | confirmed | Proportion of tests. Radiology in the emergency department 0–5.6%, microbiology 3.0–75%. |
| 25.5% of post-discharge emergency cultures needed a change of treatment; revisit/admission 16.9% → 10.2% | B3, interventions | Infect Dis Ther 2014, https://pmc.ncbi.nlm.nih.gov/articles/PMC4108117 | confirmed | 25.5% of 197 cultures reviewed by the follow-up programme; p=0.079 for the combined outcome. |
| Final radiology reading clinically different in 7.48% | B3 | BMJ Open 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5781021 | confirmed | 149 of the studies; all discrepancies 20.35%. Switzerland. |
| Emergency handover: low BP unmentioned 42%, low oxygen 74% | B5 | Venkatesh 2015, Ann Emerg Med, https://www.pubmed.gov/25805116/ | could not be opened | Closed. |
| 29% recalled harm or near harm at ED-to-ward handover | B5 | Horwitz 2009, https://europepmc.org/article/MED/18555560 | could not be opened | Closed. |
| OR-to-ICU: mean 4.7 of 13 topics omitted | B5 | Lane-Fall 2020, https://europepmc.org/article/MED/30499797 | could not be opened | Closed. |
| 47% of communication errors in 498 claims involved a handoff | B5 | PSNet summary [O2] | could not be opened (original) | Original paper not attempted beyond the summary. |
| 69.6% of spoken elements documented; hypotension 10 of 28 | B7 | Carter 2009 (PSNet record) | could not be opened | Closed. |
| 36.8% of 50,772 discharges with no follow-up scheduled; readmission 8.8% vs 6.0%; week-1 visit HR 0.57 | K4 | Coppa 2021, J Gen Intern Med, PMC8131454 | could not be opened | PMC served a browser check; Europe PMC full text errored; Springer page shows the abstract only. The abstract matches K2 (18,664 patients; 12 hospitals in one network). |
| 145,234 episodes lost to follow-up; 12,316 needing review; 16 serious incidents | K4 | Davis 2017, Eye, https://pmc.ncbi.nlm.nih.gov/articles/PMC5350359/ | confirmed | 79,562 closed administratively, 50,519 discharged on notes review. Moorfields, England. |
| 75% of harmed patients had no appointment although follow-up was clearly planned | K4 | Davis 2017 (as above) | confirmed (upgraded from O2) | Read in Davis itself, not only as quoted by HSSIB. Share of the 16 harmed, not of all lost episodes. |
| Coordinated awakening and breathing trial on 21% of eligible days, range 9–68%, 15 units, 2021 | L1 | Olsen 2023, Ann Am Thorac Soc, https://pmc.ncbi.nlm.nih.gov/articles/PMC10559139/ | confirmed | Within 2 h; January–June 2021. |
| Complete bundle: next-day ventilation OR 0.28; death within 7 days HR 0.32 | L1 | Pun 2019, Crit Care Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC6298815/ | confirmed | Association only. |
| Imaging alerts: 7.7% of 1,196 lacked follow-up at 4 weeks, 7.3% vs 9.7% opened vs unopened; dual alert OR 1.99 (no follow-up), 2.02 (unacknowledged); phone call OR 0.12 | I7, B9 | Singh 2009, Arch Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC2919821/ | confirmed | 217 (18.1%) of alerts unacknowledged; trainee orderer OR 5.58 for unacknowledged; p=0.2 for opened vs unopened. One VA facility, 2007–08. |
| Lab alerts: 6.8% of 1,163 lacked follow-up at 30 days; 6.4% vs 10.1% | I7 | Singh 2010, Am J Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC2878665/ | confirmed | 10.2% unacknowledged; p=0.13. |
| Failure to inform patients of 7.1% of abnormal results | I7 | Casalino 2009, https://europepmc.org/article/MED/19546413 | could not be opened | Closed. |
| No follow-up plan in 45% of 181 harmful ambulatory errors | I7 | Gandhi 2006, https://europepmc.org/article/MED/17015866 | could not be opened | Closed. |
| E-mail for pending results: action 60.7% vs 56.3%, p=0.82 | B3, interventions | Dalal 2018, JAMIA, https://pmc.ncbi.nlm.nih.gov/articles/PMC6025668/ | confirmed | Cluster-randomised. |
| Nodule follow-up 29%, still 29% with explicit instructions | K6 | Blagev 2014, JACR, https://europepmc.org/article/MED/24316231 | could not be opened | Closed. |
| 9 of 215 patients with coordinated insulin and meals | L2 | J Pharm Pract 2020, https://europepmc.org/article/MED/30585104 | could not be opened | Closed. |
| "As many as four in ten" with an insulin error | L2 | HSSIB insulin report [O2] | could not be opened (original audits) | Not re-attempted; the HSSIB report quotes national audits. |
| Hypoglycaemia 18.4%, severe 7.9% (NaDIA 2017) | L2 | [X] | could not be opened | Not located. |
| VTE assessment <40% before, >90% after; risk ratio 0.88 | M4 | Chest 2013, https://europepmc.org/article/MED/23681495 | could not be opened | Unpaywall points to KCL Pure; it returned 403. |
| Count discrepancy 12.8% of 148 operations | L4 | Greenberg 2008, https://europepmc.org/article/MED/18650646 | could not be opened | Closed. |
| Retained item 1 in 7,000; 1 in 70 discrepancies | L4 | Egorova 2008, https://europepmc.org/article/MED/18156916 | could not be opened | Closed. |
| Time-out reported 95.5% vs observed 46.8% | L5 | Rennie 2026, https://europepmc.org/article/MED/41714561 | could not be opened | Closed; country still unknown. |
| >17% of ~492,000 admissions 4 h+ with no inpatient team; 53.6% boarded 4 h+ | A4 | Janke 2026, JAMA, https://doi.org/10.1001/jama.2026.13302 | could not be opened | JAMA showed the introduction only (research letter, paywall). See the discrepancy section. |
| Boarders 6 h+: missed orders OR 2.58; median 11 vs 6 | A4 | Coil 2016, Ann Emerg Med, https://pubmed.ncbi.nlm.nih.gov/26655566/ | could not be opened | Unpaywall lists a free publisher PDF; the publisher returned 403. |
| 17.9% missed a home medicine | A4 | Ann Emerg Med 2009, https://europepmc.org/article/MED/19303168 | could not be opened | Closed. |
| Sepsis arising while boarding: SEP-1 compliant care 25% vs 38% | A4 | J Hosp Med 2025, https://pmc.ncbi.nlm.nih.gov/articles/PMC11963743/ | confirmed | p<0.001; fluid resuscitation 15% vs 26%. |
| 3.6% of 173,168 boarders deteriorated in 48 h; 28-day mortality 13.0% vs 3.9% | A4 | Ann Emerg Med 2026, https://pubmed.ncbi.nlm.nih.gov/41860510/ | could not be opened | Publisher 403. |
| Incorrect Parkinson's medication: deterioration OR 5.8 | C4 | Gerlach 2012, https://pmc.ncbi.nlm.nih.gov/articles/PMC3314577/ | confirmed | CI 2.5–13.7; patient survey, Netherlands. |
| 58% of people with Parkinson's not given every dose on time (2022 audit) | C4 | Pharm J [O2] | could not be opened (original audit) | Not re-attempted. |
| 47.42% (score 7–8) and 31.22% (score 9+) with no observations in the next 6 h | M2 | Hands 2013, BMJ Qual Saf, https://qualitysafety.bmj.com/content/22/9/719 | could not be opened | Unpaywall lists a free publisher PDF; BMJ returned 403. |
| Poor clinical monitoring in 31.3% of preventable deaths | M2, I1 | Hogan 2012, BMJ Qual Saf, https://pmc.ncbi.nlm.nih.gov/articles/PMC3436096/ | confirmed | 95% CI 23.9–39.7. England. |
| Fewest calls 1:00–6:59 at 97% of 274 hospitals; mortality 18.8% (7 am) vs 13.8% (noon) | F5 | Churpek 2017, Crit Care Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC5600679/ | confirmed | 266/274; adjusted OR 1.41 (1.31–1.52). K2 had the abstract truncated; the adjusted OR is the addition. |
| 3.56 falls per 1,000 patient-days, 26.1% with injury | M3 | Bouldin 2013, J Patient Saf, https://pmc.ncbi.nlm.nih.gov/articles/PMC3572247/ | confirmed | 315,817 falls; injurious 0.93 per 1,000; 1,263 US hospitals (NDNQI). |
| 45.2% of falls related to toileting (one hospital) | M3 | [OA], source not named in K2 | could not be opened | Source not identified. |
| Nurses named the physician 71%, physicians the nurse 36%; plan disagreement 11–42% | B2 | O'Leary 2010, https://europepmc.org/article/MED/20430931 | could not be opened | Closed. |
| <10% understood the day's goals at baseline | B2, interventions | Pronovost 2003, https://europepmc.org/article/MED/12800116 | could not be opened | Closed. |
| Fasting order in 46.6% of admissions; 23.3% avoidable; 42.7% longer than needed | D7 | Sorita 2015, https://europepmc.org/article/MED/26355400 | could not be opened | Closed. |
| Unaware of urinary catheter in 28%; 31% inappropriate | N1 | Saint 2000, https://europepmc.org/article/MED/11042237 | could not be opened | Closed. |
| 21.2% unaware of a central line | N1 | Chopra 2014, https://pmc.ncbi.nlm.nih.gov/articles/PMC4997807/ | confirmed | 90 of 425 clinicians; 25.1% for PICCs; CVC prevalence 21.1% of 990 patients. |
| 25.2% of ward central-line days idle | N1 | Tejedor 2012, https://europepmc.org/article/MED/22173522 | could not be opened | Closed. |
| Daily tests named low-value; 20% hospital-acquired anaemia, 173.8 vs 83.5 mL | N2 | Eaton 2017; Salisbury 2011 | could not be opened | Closed. |
| Summary at first visit 12–34%; pending results missing 65% | H6 | Kripalani 2007, JAMA, https://europepmc.org/article/MED/17327525 | could not be opened | Closed. |
| Information missing at 13.6% of visits | H6 | Smith 2005 | could not be opened | Closed. |
| 77% of PCPs aware of the admission; no adjusted link to 30-day outcomes | H6 | Bell 2009, J Gen Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC2642573/ | confirmed | 834 of 1,078; summary-available OR 0.84 (0.57–1.22), awareness 1.08 (0.73–1.59). |
| 14.1% post-discharge medication discrepancy; rehospitalisation 14.3% vs 6.1% | H6 | Coleman 2005 | could not be opened | Closed. |
| 34.8% of 103,737 referral attempts completed; 38.9% never had a date | K1 | Patel 2018, J Gen Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC5910374/ | confirmed, wording clarified | 36,072 complete; the 38.9% (40,377) is "no documented status" in the results and "lacked appointment dates" in the abstract. 34 clinics, one academic primary-care network. |
| Referral history sent 69.3% vs received 34.8%; results 80.6% vs 62.2% | K2 | O'Malley 2011, https://europepmc.org/article/MED/21220662 | could not be opened | Closed. |
| 41.3% of vancomycin troughs drawn early | L6 | Morrison 2012, https://europepmc.org/article/MED/22338061 | could not be opened | Closed. |
| 1.9% of 313,066 operations with complete anaesthesia handover; aRD 6.8% (4.5–9.1) | B14 | Jones 2018, JAMA, https://pmc.ncbi.nlm.nih.gov/articles/PMC5833659/ | confirmed | 5,941 patients; Ontario, Canada (country now confirmed from the paper). |
| Delayed home medicine OR 1.07 per boarding hour | C3 | Liu 2011, Acad Emerg Med | could not be opened | Unpaywall lists a free Wiley PDF; Wiley returned 403. |
| 27.6% of discharges with recommended work-up; 35.9% not done; OR 2.35 | K7 | Moore 2007, https://europepmc.org/article/MED/17592105 | could not be opened | Closed. |
| 69.7% of geriatric recommendations followed, 53.2% medication; OR 0.51 per more recommendations | K9 | Eur Geriatr Med 2021, https://pmc.ncbi.nlm.nih.gov/articles/PMC7900061/ | confirmed, setting corrected | 278 patients in **ten** Flemish hospitals (K2 implies one study site; it is multicentre). OR 0.51 (0.33–0.80). |
| 53.6% with an unintended admission discrepancy | H8 | Arch Intern Med 2005 | could not be opened | Closed. |
| 27–54% of patients with a history error; 11–59% clinically important (22 studies) | H8 | Tam 2005, CMAJ, https://pmc.ncbi.nlm.nih.gov/articles/PMC1188190/ | confirmed, clarified | 27–54% is from the 5 studies that separated unintended errors; across all studies 10–67% for prescription medicines. 11–59% from 6 studies. |
| 87% of emergency medication lists wrong | H8 | Caglar 2011 | could not be opened | Closed. |
| 72% of potentially harmful discrepancies arose in the history | H8 | Pippins 2008, J Gen Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC2518028/ | confirmed | 186 of 257, 180 patients. The paper's own abstract (26%) and results (30%) differ on the share from order writing. |
| Ventilated patients out of bed on 16% of days; therapist OR 29.1 | L3 | Jolley 2017, Crit Care Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC5520580/ | confirmed | CI 15.1–56.3. |
| Older walking patients 83% of stay lying in bed | L3 | Brown 2009 | could not be opened | Zenodo submitted version listed; not attempted (low priority). |
| 26.6% of GIM admissions bedspaced, six Ontario hospitals; stay −0.10 day; no mortality difference | A1 | J Hosp Med 2022, https://europepmc.org/article/MED/35504572 | could not be opened | Abstract only; it matches K2 (40,440 admissions; aHR 0.95). |
| 33% bedspaced (three US hospitals); stay +0.2 to +1.0 day | A1 | Kohn 2020, BMJ Qual Saf, https://pmc.ncbi.nlm.nih.gov/articles/PMC7572738/ | 33% confirmed; stay **corrected** | 6,119 of 18,802; 24–40% by hospital. Pooled adjusted stay longer by 0.1, 0.2 and 0.3 day at the 25th, 50th and 75th percentiles; "up to 1 day" applies only to hospital 1 at the 75th percentile. Mortality OR 0.9 (0.6–1.3). |
| 9.88% of medical spells outlying; adjusted stay 4.03 vs 3.86 days | A1, A2 | Stylianou 2017, BMJ Open, https://pmc.ncbi.nlm.nih.gov/articles/PMC5588983/ | confirmed | 7,021 of 71,038 spells; +0.17 day (p=0.006). Adjusted mortality OR 0.679 in-hospital, 0.711 at 30 days (both lower), which the authors read as selection of less unwell patients. |
| Only 31% of visiting-team reviews passed to ward doctors | A1 | BMJ Qual Improv Rep 2016, https://pmc.ncbi.nlm.nih.gov/articles/PMC4964229/ | confirmed | One UK otolaryngology service, small audit; 88% after a sticker. |
| Heart failure on an alternate ward, mortality HR 1.08 | A2 | ESC Heart Fail 2022, https://pmc.ncbi.nlm.nih.gov/articles/PMC9065853/ | confirmed | CI 1.03–1.15; no effect for MI (0.99) or stroke. Norway. |
| Outliers 75+, living at home at 6 months OR 0.44 | A2 | Emerg Med J 2022 | could not be opened | Closed. |
| Night intensivist lowered mortality only with thin daytime cover, OR 0.62 | F3 | Wallace 2012, NEJM, https://pmc.ncbi.nlm.nih.gov/articles/PMC3979289/ | confirmed | 22 ICUs with low-intensity day staffing; OR 1.08 (ns) with high-intensity; 49 ICUs, 65,752 patients. |
| Randomised night intensivist: no effect | F3 | Kerlin 2013, https://pmc.ncbi.nlm.nih.gov/articles/PMC3732473/ | could not be opened | BioC refused; PMC browser check. |
| On-call trainees omitted 40.4% of overnight issues | F3 | [X] | could not be opened | Not located. |
| 24% of unnecessary days involved a weekend service gap | F1 | Carey 2005, J Gen Intern Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC1490052/ | confirmed | 88 patient-days; unnecessary days more common on weekend days, RR 1.49. One US academic centre. |
| Most common delay among 949 discharges; orders 43–58 min earlier on smaller teams | E1 | Zoucha 2018 | could not be opened | Closed. |
| Ward consults: 15% delayed, average 1.8 days | E2 | Postgrad Med J 2019 | could not be opened | Closed. |
| Bed turnaround ~2 h, 78 min waiting | E4 | [X] | could not be opened | No source named. |
| Endoscopy: 19.3% delayed, bowel prep 27% of delays | D1 | Clin Gastroenterol Hepatol 2021 | could not be opened | Closed. |
| Inpatient MRI: half over 12 h; 24.0% of reviewed moved or cancelled | D2, D3 | Clin Imaging 2022 | could not be opened | Unpaywall lists the publisher; not reached. |
| 66% missing consent at surgery; 14% delayed | D12 | Garonzik-Wang 2013 | could not be opened | Closed. |
| Interruptions in 53.1% of administrations; +12.7% errors each | I3 | Westbrook 2010, Arch Intern Med | could not be opened | Closed. |
| 6.6 interruptions an hour; 18.5% of tasks not resumed | I3 | Westbrook 2010b | could not be opened | Closed. |
| 243 in-basket messages a week, 114 system-generated | I3 | Tai-Seale 2019 | could not be opened | Closed. |
| One extra death per 82 admitted patients delayed 6–8 h | J1 | Jones 2022, Emerg Med J | could not be opened | Unpaywall lists a free BMJ PDF; BMJ returned 403. |
| In-hospital mortality 2.5% (<2 h) vs 4.5% (12 h+) | J1 | Singer 2011, Acad Emerg Med | could not be opened | Wiley 403. |
| Discharged from a shift with mean stay 6 h+: 7-day death OR 1.79 | J1 | Guttmann 2011, BMJ, https://pmc.ncbi.nlm.nih.gov/articles/PMC3106148/ | confirmed | High acuity 1.79 (1.24–2.59); low acuity 1.71 (1.25–2.35). Ontario, 13.9 million seen-and-discharged visits. Leaving unseen: no higher short-term risk. |
| 46% of 3,789 past the threshold waited >6 h for ICU; mortality 33.2% vs 24.5% | J3, I1 | Churpek 2016, Crit Care Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC5119525/ | confirmed | Median 5.4 h to transfer; each hour of delay +3% odds of death (adjusted). Denominator: 269,999 ward admissions, of which 11,995 (4.4%) were transferred to ICU or arrested on the ward. Five US hospitals. |
| Refused for a full unit 14.5%; only 19% admitted in 4 h; ED 6 h+ mortality 17.4% vs 12.9% | J3 | Robert 2012; Intensive Care Med 2018; Chalfin 2007 | could not be opened | Closed. |
| 9.8% of inpatients ready a week or more | J5 | Bann 2023 | could not be opened | Not reached (the PMID in K2 is 37553979). |
| Physician prompting: risk-adjusted OR for death 0.36; checklist alone no better | interventions | Weiss 2011, Am J Respir Crit Care Med, https://pmc.ncbi.nlm.nih.gov/articles/PMC3208596/ | **corrected** | Hospital mortality OR 0.34 (0.15–0.76); the 0.36 (0.13–0.96) is **ICU** mortality. Ventilator-free days 22 vs 16; line 3 vs 5 days; antibiotics 2 vs 3 days. The "checklist alone" statement confirmed. |
| CHECKLIST-ICU: mortality 32.9% vs 34.8%, OR 1.02 | interventions | JAMA 2016 | could not be opened | JAMA 403 despite a listed free PDF. |
| 98 alarm-related sentinel events, 80 deaths, 2009–2012 | I2 | Joint Commission Sentinel Event Alert 50, https://digitalassets.jointcommission.org/api/public/content/f65e5c9df2b94000a99445e0a7877007 | confirmed | January 2009 – June 2012; 13 permanent loss of function. Voluntary reports, not a rate. |
| 14% of 10,190 pages to an off-duty resident; 47% needing a response within the hour | B1 | Wong 2009, Arch Intern Med, https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/10.1001/archinternmed.2009.117 | confirmed, clarified | 1,409 of 10,190 (95% CI 13–15%). The 47% is of 213 reviewed text pages: 32% urgent (within the hour) plus 15% emergencies. |
| HSSIB glaucoma: urgent referral booked at 13 / 14 weeks; 4,500 not booked in time; overbooked ~15%; 16 harmed; 48% capacity / 52% process | K3 | HSSIB 2020, https://www.hssib.org.uk/patient-safety-investigations/lack-of-timely-monitoring-of-patients-with-glaucoma/investigation-report/ | confirmed | Both 13 and 14 weeks appear in the report itself (§2.1.2 says 14; §4.1.14 and §4.1.19 say 13), against a six-week target. 27/56 and 29/56. |
| Davis/HSSIB, Rostami, Shermock, Martinez-Ramirez, Corrado, C2 readiness (PMC13660290), D9, D10, G4 Benjamin, FaST, Cook, Fernando, Annals ATS 2023, PLOS ONE 2023, F2, Riveros Perez, Olson, SNAP-2, Bagshaw, RCEM, AACE, Dawson, Nuffield, NAIF, HCAHPS, JAMA Netw Open 2024, NIHR Bradford, Coleman 2013 | many | as in K2 | already [O] | Not re-opened; usable in register rows under the task rule. |

## The discrepancies K2 lists

| K2 discrepancy | Settled? |
|---|---|
| A4: 4 h+ with no inpatient team, "more than 17%" vs 23%; 2022 vs 2026 | **Not settled.** The paper (Janke et al., JAMA, published 17 August 2026, doi 10.1001/jama.2026.13302) is a paywalled research letter; only its introduction was visible. The EurekAlert release says 23% of ED **boarding** patients; news summaries say 17.3% of ~492,000 general-medicine admissions. The two may share a numerator with different denominators (boarders vs all admissions); this is an inference. The year is 2026. Use neither until the paper is read. |
| D15: Duke cancellation figures [O] vs [X] | Settled by K2's own rule (opened once). D15 is not a §3 candidate; not re-opened. |
| A1/A2: Stylianou mortality | **Settled.** Both rounds were right. The abstract says no mortality effect; the adjusted table gives OR 0.679 (in-hospital) and 0.711 (30-day), both significant and lower; the authors attribute it to less unwell patients being outlied. Model no mortality penalty, and no benefit. |
| A1: Kohn 33%, +0.2 to +1.0 day | **Settled.** 33% confirmed. Pooled adjusted stay +0.1 / +0.2 / +0.3 day (25th / 50th / 75th percentile); +1 day only at one hospital's 75th percentile. Mortality OR 0.9, ns. |
| A1/A2: bedspacing harm conflict | **Settled as K2 advised**, now on opened sources: Kohn (no mortality difference), Stylianou (no excess; lower adjusted odds), Norway heart failure HR 1.08 (subgroup harm). No average mortality effect; optional subgroup penalty. |
| C4: Parkinson's stay 8.2 vs 3.6 days | Not re-opened (Martinez-Ramirez is [O] for the dose figures; the stay figure's second source is [X]). K2's advice stands: no stay multiplier. |
| I2: Joint Commission 98 events, 80 deaths | **Settled.** Confirmed in Sentinel Event Alert 50. |
| I1/M2: Hogan 31.3% | **Settled.** Confirmed in the PMC full text. |
| J1: one per 82 vs one per 72 | Not settled: Jones 2022 refused (BMJ 403). Different bands; do not merge. |
| H13/J1: 12-hour waits from arrival vs decision | RCEM is [O]; no new source. K2's advice stands. |
| K1: referral completion 34.8% vs ~80% | **Settled for our use.** Patel confirmed from full text: 34.8% complete, 38.9% with no documented status. The survey figure was not opened. Use the record-based figure. |
| I7: radiology follow-up 11% vs 35.7% | **Not settled.** K2 does not name the source; no opened paper (Singh 2009, Singh 2010, Callen 2011) contains 35.7%. Neither figure is used. |
| I3: in-basket and burnout | Not settled (Tai-Seale closed). Use volume, not burnout; no volume figure opened either. |
| F6: night admission and ICU transfer reversed | Not re-opened; F6 not a §3 candidate. |
| I9: Han 2019 abstract vs results | Not re-opened; not a candidate. |
| J15: Needleman HR 1.04 | Not settled: NEJM returned 403 despite a listed free copy. |
| B1: Wong 14% | **Settled.** Confirmed from the full research letter; the 47% is urgent plus emergency among 213 reviewed pages. |
| A3: Creamer country | Not attempted; A3 not a candidate. |
| K3: HSSIB 13 vs 14 weeks; Pennsylvania 4%; safety-culture year | **13 vs 14 weeks settled**: the report gives both, in different sections, for the same appointment. Pennsylvania and AHRQ not re-opened (not used). |

## Sources wanted for Sam to fetch

In order of the candidates they serve (rank in §3):

1. Barwise A et al. Crit Care Med 2016;44:54–63 — I1 (57% delayed activation; OR 1.6).
2. Hands C et al. BMJ Qual Saf 2013;22:719 — M2 (night observations missed); free PDF exists, BMJ refused the robot.
3. Roy CL et al. Ann Intern Med 2005 (PMID 16027454) — B3 (41%, 9.4%, 61.6%).
4. Venkatesh AK et al. Ann Emerg Med 2015 (PMID 25805116); Lane-Fall MB et al. 2020 (PMID 30499797); Horwitz LI et al. 2009 (PMID 18555560) — B5.
5. Coppa K et al. J Gen Intern Med 2021, PMC8131454 — K4 (36.8% no follow-up).
6. Janke AT et al. JAMA 2026, doi 10.1001/jama.2026.13302 — A4 (and the 17.3% vs 23% question).
7. Coil CJ et al. Ann Emerg Med 2016 (PMID 26655566) and the 2026 boarder-deterioration paper (PMID 41860510) — A4; free publisher PDFs refused the robot.
8. Blagev DP et al. JACR 2014 (PMID 24316231) — K6.
9. J Pharm Pract 2020 insulin–meal timing (PMID 30585104) — L2.
10. Chest 2013 VTE programme (PMID 23681495; KCL Pure copy) — M4.
11. Greenberg 2008 (PMID 18650646), Egorova 2008 (18156916), Rennie 2026 (41714561) — L4, L5.
12. Sorita A et al. 2015 (PMID 26355400) — D7; Saint 2000 (11042237), Tejedor 2012 (22173522) — N1.
13. Kripalani S et al. JAMA 2007 (PMID 17327525) — H6.
14. O'Malley AS, Reschovsky JD 2011 (PMID 21220662) — K2.
15. Morrison AP et al. 2012 (PMID 22338061) — L6.
16. Moore C et al. 2007 (PMID 17592105) — K7.
17. Westbrook JI et al. 2010 (PMIDs 20421552, 20463369); Tai-Seale M et al. 2019 (31260371) — I3.
18. Jones S et al. Emerg Med J 2022;39:168 (free PDF, BMJ refused); Singer AJ et al. 2011 (22168198) — J1.
19. Garonzik-Wang 2013 (23842781); CGH 2021 endoscopy (34116246); Clin Imaging 2022 MRI (34844100) — D12, D1, D2.
20. O'Leary KJ et al. 2010 (20430931); Pronovost P et al. 2003 (12800116) — B2.
21. CHECKLIST-ICU, JAMA 2016 (27115264); Kerlin 2013 (PMC3732473) — interventions, F3.
22. Liu SW et al. Acad Emerg Med 2011 (21692902) — C3.
23. Casalino LP 2009 (19546413); Gandhi TK 2006 (17015866) — I7.
24. Carter AJ et al. 2009, ambulance handover — B7.
25. J Hosp Med 2022 bedspacing, Ontario (35504572) — A1.
