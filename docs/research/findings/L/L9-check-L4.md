# L9: independent check of the L4 register rows (rapid response teams)

Run 17 December 2026 by a separate agent that saw only each row of
`L4-register-rows.csv` (definition, claimed value and range, population, links) and did not read
`L4-response-teams.md`. Full texts were read through NCBI E-utilities (`efetch db=pmc`) for PMC
articles, PubMed abstracts through `efetch db=pubmed`, and the other pages directly (MJA, NEJM
Journal Watch, the Helsinki repository PDF of Tirkkonen 2020). Derived arithmetic was recomputed.

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p5_rrt_calls_per_1000_admissions | 30 (15-60) | partly | Jones 2009: mature systems 25.8 (Pittsburgh), 40.6 (Melbourne), 40.3 (Ottawa), 56.4 (Sydney) per 1,000 admissions. Lyons 2018: "at least 25 ... ideally closer to 40". Concord: 19.0 (17.1-21.2). Hillman (MERIT): 8.7 vs 3.1 in the first 6 months of MET. Dalton: 81 rising to 114 per 1,000 multiday admissions (Bendigo). ANZICS-CORE 2013: median rise 90% in 27 hospitals. Not as described: Barocas's 1.6% is admissions with at least one call (all 18 services at one US tertiary hospital, not surgical only), so 16 is a floor on calls per 1,000; Chalwin's 16-26 is derived from admissions with a call (3,073/188,016 = 16.3; 6,454/240,910 = 26.8), not calls. The chosen 30 sits at the low end of the mature 25.8-56.4. | PMC2784340, PMC6147149, mja.com.au/node/11379, PMC4353563, PMC8947019, PMC10692633, PubMed 15964445, 24289508 |
| 2 | p5_rrt_team_roles | RT, CC nurse, provider; size 3 | yes | Mitchell 2019: RT 86%, critical care nurse 79%, provider 74%; RN-led 21%; 103 hospitals, 76% academic. Concord: mean 8 staff per call. Jones 2012: 38/39 physician-led METs. No head count for US teams (size 3 is the row's own assumption, as stated). | PMC7063949, MJA, PubMed 22067975 |
| 3 | p5_rrt_call_duration_min | lognormal, median 35, IQR 20-50 | yes | Silva 2016 (Hospital Santo Antonio, Porto): team stayed at the scene median 35 (IQR 20-50) min. Concord: median 20 min per staff member; no team figure. | PMC4802603, MJA |
| 4 | p5_rrt_concurrent_call_share | 0.063 | yes | Concord: 21 occasions of a call within 30 min of another (6.3% of 332 calls), 2 triples (0.6%); mean 2.6 calls a day; 650 beds. Recomputed Poisson: 1 - exp(-2.6/48) = 0.053. | MJA |
| 5 | p5_rrt_teams_per_hospital | ASSUMPTION 1 | partly | No source for a ratio (as the row says). Concord does not state the number of teams; it describes a two-tier activation system led by a medical registrar, so "one team" is not stated there. Silva: one ICU-based MET. | MJA, PMC4802603 |
| 6 | p5_rrt_call_outcome_mix | stay 0.55, ICU 0.30, step-down 0.08, died 0.006, other 0.064 | yes | Lyons 2019 (GWTG-MET, 360 US hospitals, 347,401 index calls): same unit 54.9%, ICU 30%, telemetry-monitored unit 7.6%, died during call 0.6% (1,963); remainder 6.9% (row rounds to 0.064). New DNAR during/after call 11%. Churpek 2017: ICU 37% (7 AM) and 33% (noon). Bannard-Smith 2016: ICU 24%. Note: "step-down" is the source's telemetry unit, and Lyons covers all call locations, not only wards. | PMC7189351, PMC5600679, PubMed 27417561 |
| 7 | p5_rrt_hospital_mortality | 0.143 (0.10-0.24) | yes | Lyons 2019: 14.3% (47,458). Tirkkonen 2020: 15%, 11%, 13% by site. ANZICS-CORE: 24.3% (17,260/70,924). Bannard-Smith: 24 h mortality 10.1% (120/1,188). | PMC7189351, helda PDF, PubMed 24289508, 27417561 |
| 8 | p5_rrt_worry_call_share | 0.25 | yes | Lyons 2019: staff acutely worried 25.3% (85,459). Churpek 2017: 25% and 26%. | PMC7189351, PMC5600679 |
| 9 | p5_rrt_normal_on_arrival_share | 0.37; ICU 0.078; death 0.081 | yes | Tirkkonen 2020: abnormal signs on arrival in 63% (so 37% normal); ICU 20% vs 7.8%, hospital death 16% vs 8.1%; one Australian and two Finnish tertiary hospitals; arrests, prior treatment limits and ICU patients excluded. Cites Boniatti: 30% normal. | helda PDF |
| 10 | p5_rrt_any_repeat_share | 0.12 | yes | Lyons: subsequent RRT 11.9% (41,306). Stelfox 2014: 10% (337/3,200; only patients not admitted to ICU; Alberta). Chalwin 2019 recomputed: groups 71 + 86 + 194 repeat vs 2,079 single, 351/2,430 = 14.4%. | PMC7189351, PubMed 24670936, 30522833 |
| 11 | p5_rrt_repeat_24h_ward | 0.18 (0.06-0.20) | partly | NEJM JW: 18% of 471 patients who stayed in place had a second call within 24 h; two teaching hospitals; original study not cited (confirmed). Chalwin's "6.5%" adds type 1 repeats (call ended with criteria still breached, no time limit) to type 2 (within 24 h, same reason): (71+86)/2,430 = 6.5%. Only type 2 is time-bounded: 86/2,430 = 3.5% of all called patients. The low end should be 0.035, or the 6.5% described as not limited to 24 h. | clinician.nejm.org/nejm-jw.NA46691, PubMed 30522833 |
| 12 | p5_rrt_late_call_share_1h | 0.30 (0.17-0.57) | partly | Barwise 2016: 57% delayed >1 h (1,725 patients, one US tertiary centre). Reardon 2018: 26.0% (1,441/6,131) >1 h, two Ottawa hospitals. Chen 2015: "almost one third" delayed >15 min, MERIT (23 Australian hospitals), not >1 h and not US/Canada. Tirkkonen: 17% had criteria within 4 h before the call (Australia, Finland). The figures are right; the population "US and Canada" is not true of two of the four, and two use other delay definitions. | PubMed 26457753, 29705408, 26181217; helda PDF |
| 13 | p5_criteria_met_never_called | 0.69 (0.25-0.70) | yes | Considine 2023: 25 of 36 patients with documented triggers had no call (0.694); 600-bed Melbourne hospital, one 24 h period. Hillman: MET called for 30% of patients meeting criteria later admitted to ICU (70% not). Trinkle 2011: 22.8% of events (131/575). | PubMed 35835654, 15964445, 21497982 |
| 14 | p5_rrt_night_rate_ratio | 0.83 (0.64-0.90), "relative to day" | **no** | Lyons: 27.5% of index calls at 23:00-06:59 (8 h, 33.3% of the clock). Churpek 2017: median 16% vs 25% expected at 01:00-06:59. 0.83 (= 27.5/33.3) and 0.64 (= 16/25) are ratios to the 24 h average rate, not to the day rate. Relative to the rest of the day: Lyons (27.5/8)/(72.5/16) = 0.76; Churpek (16/6)/(84/18) = 0.57. Correct the value to 0.76 (range 0.57-0.76), or relabel the row as relative to the 24 h mean. | PMC7189351, PMC5600679 |
| 15 | p5_late_call_mortality_or | 1.6 (1.2-2.2) | yes | Barwise aOR 1.6 (>1 h); Chen 1.79 (1.43-2.27, >15 min); Reardon 1.23 (1.07-1.41, >1 h); Gupta 2017 1.79 (1.17-2.72, >=15 min); Calzavacca 2010 2.18 (1.42-3.33). Delay definitions differ (15 min vs 1 h). | PubMed 26457753, 26181217, 29705408, 28500920, 19854557 |
| 16 | p5_late_call_icu_or | 1.7 (1.5-1.8) | yes | Chen 1.56 (1.23-2.04); Reardon 1.72 (1.51-1.96); Calzavacca 1.79. | PubMed 26181217, 29705408, 19854557 |
| 17 | p5_delay_mortality_or_per_hour | 1.03 (1.00-1.07) | yes | Churpek 2016: 3,789 patients, five hospitals; each hour of delay from critical eCART to ICU an adjusted 3% rise in odds of death (p<0.001); the authors say an observational study "cannot estimate the true impact". Main model adjusted for age, sex and surgical status, but the source adds that the association was unchanged after also adjusting for eCART, vital signs, laboratory values and arrest, so "adjusted for ... only" understates it. Sankey 2016: mortality rises from 12.1 h. Young 2003: slow transfer (>=4 h) RR 3.5 (1.4-9.5), 91 patients, one Utah community hospital. No CI for the 3% was found in the text. | PMC5119525, PMC4945556, PMC1494814 |

## Counts

- yes: 12
- partly: 4 (rows 1, 5, 11, 12)
- no: 1 (row 14)
- could not open: 0

## Corrections

- **Row 14 (no):** 0.83 and 0.64 are night rates relative to the 24 h average. Relative to the
  day the sources give 0.76 (Lyons) and 0.57 (Churpek). Correct the value or the definition.
- Row 11: Chalwin's 6.5% is not a within-24 h figure; the 24 h, same-reason share is 3.5%.
- Row 12: Chen 2015 is Australian and uses >15 min; Tirkkonen is Australia and Finland, 4 h window.
- Row 1: Barocas (all services, admissions with a call) and Chalwin (admissions with a call) are
  not calls per 1,000 admissions.
- Row 17: the 3% held after fuller adjustment; "adjusted for age, sex and surgical status only"
  should be softened.
