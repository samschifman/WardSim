# L9 — Independent check of the L1 and L2 register rows

Run 17 December 2026 by a separate agent that saw only each row of `L1-register-rows.csv` and
`L2-register-rows.csv` (definition, value, range, population, sources) and did not read
`L1-early-warning.md` or `L2-deterioration.md`. Protocol: `L0-protocol.md`, "The independent check".

How the sources were opened: PMC full texts through NCBI E-utilities `efetch` (db=pmc), PubMed
abstracts through `efetch` (db=pubmed); the RCP NEWS2 Charts 1, 2 and 4 and the full report as PDFs
from rcp.ac.uk (report Figure 2 read as an image of page 34); Bapoje 2011 and Delgado 2013 as PDFs
from cdn.mdedge.com; Edelson 2024 from jamanetwork.com. Europe PMC's REST service returned
503/500 and was not used. Every source named in the rows was opened.

Verdicts: **yes** (the source says it, for this population), **partly** (close, or another
population/definition), **no**, **could not open**.

## L1 — Early-warning scores

| Row | Claimed value | Verdict | What the source says | Link opened |
|---|---|---|---|---|
| p5_news2_bands | Chart 1 (RR <=8:3, 9-11:1, 12-20:0, 21-24:2, >=25:3; oxygen 2; CVPU 3) | yes | Chart 1 gives exactly these RR bands, "Oxygen" scores 2, "CVPU" scores 3; SpO2 scales 1 and 2, SBP, pulse and temperature bands as a full table. | rcp.ac.uk news2-chart-1 PDF |
| p5_news2_thresholds | 0-4 low; red 3 low-medium; 5-6 medium; >=7 high | yes | Chart 2: 0-4 Low / ward-based; single 3 Low-medium / urgent ward-based; 5-6 Medium / key threshold for urgent response; >=7 High / urgent or emergency response. | rcp.ac.uk news2-chart-2 PDF |
| p5_news2_scale2_eligibility | target 88-92% + hypercapnic failure on blood gas (this or prior admission); competent decision-maker, recorded; else Scale 1 | yes | Report recs 25-27: confirmed hypercapnic failure on blood gas on a prior or current admission "and requiring supplemental oxygen" -> target 88-92% and Scale 2; decision by competent clinical decision maker, recorded in notes; all others Scale 1. (The row omits "requiring supplemental oxygen"; minor.) Pimentel 2019 confirms Scale 2 did not improve AUROC in documented T2RF (NEWS 0.862 vs NEWS2 0.841). | rcp.ac.uk news2-final-report PDF; PMC6995996 |
| p5_news2_min_obs_interval | 0: 12-h; 1-4: 4-6-h; red 3: hourly; 5-6: hourly; >=7: continuous | yes | Chart 4: minimum 12-hourly; minimum 4-6-hourly; minimum 1-hourly; minimum 1-hourly; continuous monitoring. | rcp.ac.uk news2-chart-4 PDF |
| p5_news2_response_by_band | RN assesses; red 3 RN informs team; >=5 urgent assessment by acute-care competent clinician; >=7 emergency assessment, critical-care team with airway, registrar level, consider L2/3 | yes | Chart 4 says this; the registrar level applies to the medical team informed. No response times; report §"Organisation of the local response" (recs 32-36, p 37) says the response is agreed locally. | rcp.ac.uk chart 4 and report |
| p5_news_auroc_24h | NEWS2 0.83 (US); NEWS 0.87 (UK any outcome); range 0.72-0.91; arrest 0.70-0.79 | yes | Edelson: NEWS2 0.831, NEWS 0.829 (death or ward-to-ICU in 24 h, 7 Yale New Haven campuses). Smith 2013: NEWS any outcome 0.873, arrest 0.722, death 0.894. Pimentel: NEWS death 0.910 (not at risk T2RF), NEWS2 0.891 (diff 0.019); arrest 0.701-0.785. Green: NEWS 0.718. | jamanetwork.com Edelson; PMC6995996; PMC6556215; PubMed 23295778 |
| p5_mews_auroc_24h | 0.757 (0.698-0.757) | yes | Edelson MEWS 0.757; Green MEWS 0.698. | Edelson; PMC6556215 |
| p5_ecart_auroc_24h | 0.895 (0.801-0.895) | yes | Edelson eCART 0.895; Green eCART 0.801. | Edelson; PMC6556215 |
| p5_news_ge5_sens_obs | 51.5% (30.9-73.5) | yes | Edelson NEWS>=5 51.5%; Green NEWS>=5 30.9%; Pankhurst index NEWS2>=5 46.2%; Pimentel (death) NEWS 72.0, NEWS2 73.5. | Edelson; PMC6556215; PMC8830252; PMC6995996 |
| p5_news_ge7_sens_obs | 31.5% (14.6-54.5) | yes | Edelson 31.5; Green NEWS>=7 14.6; Pankhurst 26.4; Pimentel 51.7/54.5. | same |
| p5_news_ge5_ppv_obs | 9.5% (1.9-9.5) | yes | Edelson 9.5; Pankhurst index 1.9; Pimentel 5.0; Malycha (oxygen) 6.4. | Edelson; PMC8830252; PMC6995996; PMC6547016 |
| p5_news_ge7_ppv_obs | 19.1% (4.0-19.1) | yes | Edelson 19.1; Pankhurst 4.0; Pimentel 11.2; Malycha 11.9. | same |
| p5_news_ge5_share_obs | 6.0% (6.0-8.4) | yes | Edelson positivity NEWS>=5 6.0%. Pankhurst all-NEWS2 >=5 37.6/100 patient-days at 4.5 scores/patient-day: recomputed 37.6/450 = 8.4%. | Edelson; PMC8830252 |
| p5_news_ge7_share_obs | 1.8% (1.8-2.9) | yes | Edelson 1.8%; Pankhurst 12.9/450 = 2.9% (recomputed). | same |
| p5_news2_ge5_alerts_per_100pd | 37.6 alerts; 12.3 patients; first-of-day 5.3 | yes | Pankhurst: 37.6 alerts/100 patient-days "occurring in 12.3% of patients on any single day"; index 5.3; outcome 0.22/100 patient-days (37.6/0.22 = 171 alerts per event, recomputed); 1269 beds; ICU and DNACPR excluded. | PMC8830252 |
| p5_news2_ge7_alerts_per_100pd | 12.9; 4.1; first-of-day 1.5 | yes | Pankhurst Table 3 row >=7: index 1.5, all 12.9, highest 4.1. | PMC8830252 |
| p5_news_ge5_encounter_share | 31.8% reach; 87.8% no event (86.3-87.8) | yes | Edelson 115,301 encounters (31.8%), 14,055 with event: no event 101,246/115,301 = 87.8% (recomputed). Green high-risk NEWS>=5: 22,790 no-outcome and 3,627 outcome patients: 22,790/26,417 = 86.3%; 22% and 66% ever >=5. | Edelson; PMC6556215 |
| p5_news_ge7_encounter_share | 14.2%; 78.2% no event | yes | Edelson 51,491 (14.2%), 11,238 with event: 40,253/51,491 = 78.2% (recomputed). | Edelson |
| p5_news_lead_time_h | >=5 median 31 h (4-110); >=7 8 h (0-63); 84.2%/67.3% crossed | partly | Numbers match Table 4. But the definition differs: Edelson imputed 0 h for events that never met the threshold, so the medians are over all event encounters with zeros, not only those that crossed (the median among crossers would be somewhat higher). | Edelson |
| p5_red_score_extra_burden | +58% alerts (5.3 to 8.4); sensitivity 46.2 to 49.7; RCP +40% for +3% | yes | Pankhurst Table 2: >=5 index 5.3, sens 46.2; >=5 or single 3 8.4, sens 49.7 (8.4/5.3 = 1.58, recomputed). RCP report p 12: single 3 "would increase workload by 40%" and detection by 3%. | PMC8830252; RCP report |
| p5_news_event_risk_by_score | <1% at 0-3; ~3% at 5; ~5-6% at 7; ~10% at 8; ~20% at 10; >40% at >=14 | yes | Read from RCP Figure 2 ("any outcome" line), by eye: ~0.7% at 3, ~2.7% at 5, ~5.3% at 7, ~9.5% at 8, ~19% at 10, ~45/47/66% at 14/15/16. 35,585 episodes, 198,755 observation sets. | RCP report p 11 (PDF page 34) |
| p5_news_on_oxygen_perf | share 36.6/13.7; sens 81.4/56.9; PPV 6.4/11.9; AUROC 0.811 | yes | Malycha Table 3 (NEWS, oxygen cohort): exactly these; outcome death or unplanned ICU in 24 h. | PMC6547016 |

## L2 — How ward patients get worse

| Row | Claimed value | Verdict | What the source says | Link opened |
|---|---|---|---|---|
| p5_ward_event_kind_share_medical | resp 0.28; sepsis 0.15; arrhythmia 0.09; HF 0.08; bleeding 0.07; conscious 0.07; kidney 0.06; ACS 0.05; other 0.15 | yes | Torvik Table 2 (n=264): resp 28.4, sepsis 15.5, arrhythmia 9.5, HF 8.3, bleeding 7.2, conscious 6.8, kidney 6.4, ACS 5.7; care+abdomen+arrest+other = 12.1 (row rounds to 0.15 to sum to 1). Bapoje Table 4 (n=152): resp 27%, sepsis 9%, GI bleed 8%, tachyarrhythmia 6%, ACS 5%. | PMC12164093; mdedge 812_ftp.pdf |
| p5_ward_event_kind_share_postop | cardiac 0.307; hypotension 0.271; pulmonary 0.216; neuro 0.104; other 0.102 | yes | Hardman: 797 calls among 105,345 anaesthetics: 245 (30.7%), 216 (27.1%), 172 (21.6%), 83 (10.4%), 81 (10.2%); naloxone 28 (16.3%) pulmonary, blood 43 (19.9%) hypotension; Mayo Clinic. | PMC10692491 |
| p5_postop_call_rate_and_timing | 7.6/1,000 (7.1-8.1); 34% <12 h; 59% <24 h | yes | Hardman 7.6 (95% CI 7.1-8.1); 266 (34.4%) within 12 h, 470 (59.0%) within 24 h. Lee 2015 abstract: 88% of RD events within 24 h. | PMC10692491; PubMed 25536092 |
| p5_deterioration_origin_split | 0.48 / 0.39 / 0.10 / 0.03 | yes | Bapoje Table 5: worsening 73 (48), new problem 59 (39), triage errors 15 (10), critical labs 5 (3); iatrogenic 9 (6); 51 (34%) within 24 h. | mdedge 812_ftp.pdf |
| p5_sepsis_share_rrt_calls | 0.237 (0.155-0.346); single sites 0.27-0.44 | yes | Soh: pooled 23.7% (15.5-34.6), 26 studies. Cross: 44.4% met sepsis criteria, 27.1% without other cause; sites resp 86, abdo 38, urinary 26, blood 26; 57.2% hospital-acquired. | PMC12955560; PubMed 25735684 |
| p5_unplanned_icu_24h_by_admit_dx | overall 24; sepsis 59; pneumonia 33; COPD 30; MI 28; HF 23; GI bleed 22; chest pain 17; renal 14.3 | yes | Delgado: 4,252/178,315 (2.4%); sepsis 59, other renal 14.3 per 1,000; 1 in 30 pneumonia, 1 in 33 COPD. Recomputed from Table 1 shares (transferred vs not): AMI 3.9/3.3 -> 28; CHF 3.5/3.7 -> 23; GI bleed 12.8/13.6 -> 23; chest pain 7.3/10.0 -> 18 (row 22 and 17: within rounding). | mdedge 1979_ftp.pdf |
| p5_sepsis_ward_icu_48h | 0.235 | yes | Wardi: 84 of 358 (23.5%) severe-sepsis ward admissions to ICU within 48 h; lactate >=4 and night admission independent predictors. | PMC5508707 |
| p5_event_no_prodrome_share | 0.35 (0.16-0.41) | yes | Torvik NEWS24 <5 in 38%; Andersen 40.6% no abnormal sign 1-4 h before arrest; Bapoje 70% had triggers in 12 h (30% none); Kause 60% had antecedents (40% none); Schein 84% had deterioration or complaints within 8 h (16% none). | PMC12164093; PMC4715919; mdedge 812; PubMed 15325446, 2245680 |
| p5_news_low_share_by_kind | ACS 0.87; kidney 0.76; bleeding 0.68; arrhythmia 0.52; conscious 0.44; HF 0.36; sepsis 0.17; resp 0.15 | yes | Recomputed from Torvik Table 2 (NEWS24<5 count / kind total): 13/15, 13/17, 13/19, 13/25, 8/18, 8/22, 7/41, 11/75 = 0.87, 0.76, 0.68, 0.52, 0.44, 0.36, 0.17, 0.15. HF row prints "8 (6.0)" as the row notes. | PMC12164093 |
| p5_trigger_to_icu_hours | lognormal median 5.5 h, sigma 1.0 | yes | Oglesby median 4:10 h (IQR 1:49-9:10); Churpek 2016 median 5.4 h (IQR 2-14) from critical eCART, 3% higher odds of death per hour; Whebell median 6.3 h (3.8-10.2), OR 1.02. Fit recomputed: 5.5 x exp(±0.674) = 2.8-10.8 h. | PMC3387623; PMC5119525; PMC8243047 |
| p5_prodrome_duration_hours | lognormal median 12 h; 5-95% 3-48 h | partly | Sources give bounds only, as the row declares: Churpek 2012 MEWS higher in cases by 48 h before arrest; Hillman 2002 antecedents in 8-48 h window; Churpek 2017 SIRS 17 h, qSOFA>=2 5 h before outcome. The distribution itself is assumed (grade C). | PubMed 22052772, 12415452, 27649072 |
| p5_news_delta_before_transfer | median change 0; 16% confirmed crossing; 53% zero or negative | yes | Torvik: median delta-NEWS 0; 53% zero or negative; confirmed crossers 16% of 169 with delta. | PMC12164093 |
| p5_news_ge5_admission_share | 0.184 | yes | Torvik: 2077 of 11,310 admissions (18%) had a NEWS >=5. (Torvik also reports 12% of all observation sets >=5, above the 6-8.4% in p5_news_ge5_share_obs.) | PMC12164093 |
| p5_raised_score_no_event_share | 0.92 (0.88-0.97) | partly | Recomputed 1 - 164/2077 = 0.921. But the numerator (164 flagged of 264 transfers, among 12,592 admissions) and denominator (2077 of 11,310 admissions in the NEWS database) are different cohorts of the same hospital-year, and the 0.88-0.97 range is not in the source; Torvik's own figure is "about 2% of threshold-crossing patient days" led to transfer. | PMC12164093 |
| p5_obs_ppv_death24h | >=5 0.050; >=7 0.112; at-risk T2RF 0.025-0.032 | yes | Pimentel Table 2 not-at-risk NEWS PPV 5.0 / 11.2. The 0.025-0.032 range mixes documented T2RF (NEWS 2.5, NEWS2 3.0) and at-risk (3.2, 2.7) groups; the label "at risk" is loose. Bedoya: NEWS>=7 alert followed by event in 12 h 2.2% academic, 7.4% community. | PMC6995996; PMC6298839 |
| p5_unplanned_icu_per_1000_admissions | 45 (20-49) | yes | Churpek 2016 13,188/269,999 = 48.8; Churpek 2013 2,638/59,643 = 44.2; Bapoje 152/4,468 = 34; Escobar 3.7% any higher level = 37; Torvik 286 transfers/12,592 = 22.7 (253 admissions = 20.1). All recomputed. | PMC4834231; PMC3568438; mdedge 812; PubMed 21290579; PMC12164093 |
| p5_unplanned_icu_per_1000_patient_days | 5.4 (5-20) | yes | Torvik: 0.54 per 100 patient-days. Romero-Brufau: "prevalence of 0.02 per patient-day", an estimate of physiological deterioration (as the row says). | PMC12164093; PMC4535737 |
| p5_ward_arrest_per_1000_admissions | 1.6 (1.0-2.2) | yes | Churpek 2016 424/269,999 = 1.57 (recomputed); Nolan 1.6 per 1,000 admissions, hospital median 1.5 (IQR 1.2-2.2), all locations. | PMC4834231; PubMed 24746785 |
| p5_ward_arrest_rate_by_age | >=65 2.2; <65 1.0 | yes | Churpek 2015: 2.2 vs 1.0 per 1,000 ward admissions; elderly 46% of population, 65% of arrests; asystole 23% vs 14%. | PMC4359655 |
| p5_ward_death_per_1000_admissions | 10.5; 54% without resuscitation | yes | Churpek 2016 2,840 ward deaths/269,999 = 10.5 (recomputed). Churpek 2013 291/59,643 = 4.9; 158 of 291 (54%) died on wards without attempted resuscitation. Hillman 2001: 549/778 (71%) not for resuscitation. | PMC4834231; PMC3568438; PubMed 11529588 |
| p5_vitals_24h_before_death_vs_control | SBP 110 vs 126; DBP 63 vs 71; HR 102 vs 84; SpO2 96 vs 98; alert 44% vs 85% | yes | Churpek 2013 exactly, SDs 28/22 and 23/16; HR 97 before ICU transfer, 94 before arrest; temperature 36.6 vs 36.2 (ICU transfer vs arrest). | PMC3568438 |
| p5_vitals_4h_before_arrest_by_age | HR 88 vs 99; DBP 60 vs 66; RR 22 vs 23; SI 0.82 vs 0.93; MEWS median 2 vs 3 | yes | Churpek 2015 exactly; MEWS AUC 0.71 vs 0.85. | PMC4359655 |
| p5_prearrest_abnormal_share | 0.594; 0.134 | yes | Andersen: 59.4% at least one abnormal, 13.4% severely abnormal; medians HR 88, RR 20, SBP 118; 7,851 patients, 300 hospitals. | PMC4715919 |
| p5_rr_first_sign | current RR AUC 0.70; RR>27 OR 5.56; max RR AUC 0.72 | yes | Churpek 2016: RR most accurate current value, AUC 0.70. Fieselmann: RR >27 in 72 h OR 5.56. Churpek 2012: max RR AUC 0.72. Schein: mean RR 29 before arrest. | PMC4834231; PubMed 8410395, 22052772, 2245680 |
| p5_opioid_rd_somnolence_first | somnolence 0.62; within 24 h 0.88 | yes | Lee 2015 abstract: 92 claims; somnolence noted in 62%; 88% within 24 h of surgery. | PubMed 25536092 |

## Counts

| Verdict | L1 (21 rows) | L2 (30 rows) | Total (51) |
|---|---|---|---|
| yes | 20 | 28 | 48 |
| partly | 1 | 2 | 3 |
| no | 0 | 0 | 0 |
| could not open | 0 | 0 | 0 |

The three "partly" rows: `p5_news_lead_time_h` (Edelson's medians include 0 h imputed for events
that never crossed; say so in the definition), `p5_prodrome_duration_hours` (bounds only; the
distribution is assumed, as the row already declares), `p5_raised_score_no_event_share` (derived
across two cohorts; the 0.88-0.97 range is not sourced).

Smaller notes for the finder: `p5_news2_scale2_eligibility` omits "and requiring supplemental
oxygen" from RCP recommendation 25; `p5_obs_ppv_death24h` range mixes documented and at-risk T2RF
groups; Torvik's 12% of observation sets at NEWS >=5 sits above the 6.0-8.4% in
`p5_news_ge5_share_obs`; Edelson's population is Yale New Haven only (Chicago is Green).
