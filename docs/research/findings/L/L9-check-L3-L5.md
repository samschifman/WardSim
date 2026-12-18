# L9: independent check of the L3 and L5 register rows (readings, backgrounds)

Run 17 December 2026 by a separate agent that saw only each row of `L3-register-rows.csv` and
`L5-register-rows.csv` (definition, claimed value and range, population, links) and did not read
`L3-readings.md` or `L5-backgrounds.md`. PMC full texts were read through NCBI E-utilities
(`efetch db=pmc`; Europe PMC's fullTextXML endpoint returned errors), PubMed abstracts through
`efetch db=pubmed` and the Europe PMC search API, PDFs (Smith 2016, Tarassenko 2011, Stergiou 2019,
NaDIA 2019, BTS, EPIC author manuscript) as text, and the HCUP, FDA, Diabetes Canada, NCHS,
Frontiers, MDPI, mdcalc and JAMA pages directly. Derived arithmetic was recomputed. Rows marked
Assumed were checked only for the marking and the consistency of the stated basis.

## L3: readings

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p5_vs_pulse_ward | mean 80 SD 16; centiles 42/49/53, 105/113/128; range 79.6-84.2 | yes | Smith 2016 Table 1: 79.6 (15.8), 2,245,778 sets, Portsmouth. Watkinson 2018 manual CEWS thresholds: score 3 <=42, 2 43-49, 1 50-53, 0 54-104, 1 105-112, 2 113-127, 3 >=128 (manual Oxford sets, centile-based). Tarassenko 2011: 84.2 (17.4), pacemaker peaks at 60 and 70. Note: Tarassenko is continuously monitored data from UK and US (Pittsburgh, Indianapolis), not manual UK ward sets. | whiterose PDF, PMC6062656, ora PDF |
| 2 | p5_vs_rr_true_ward | Assumed: mean 16.5 SD 3.5 | yes (Assumed, consistent) | Semler: directly observed median 16; Smith: recorded 16.7 (3.0); Tarassenko: monitored 18.6 (5.3). Basis as stated. | PubMed 23197319, whiterose, ora |
| 3 | p5_vs_rr_recorded_ward | mean 16.7-17 SD 3.0; median 18 (16-18); US max/day 20 (20-22) | yes | Smith 16.7 (3.0); Watkinson development 17 (16-18) [17], validation 18 (16-18) [17]; Badawy Table 2 admission-day maximal RR 22.0 (5.7), median 20 (20-22). | whiterose, PMC6062656, PMC5812442 |
| 4 | p5_vs_spo2_ward | median 96 (95-98); mean 96.2 SD 2.4; 2nd/10th/20th 84/90/93 | yes | Smith 96.2 (2.4); Watkinson 96 (95-98); manual CEWS SpO2 <=84 / 85-90 / 91-93 / >=94 using 2nd, 10th, 20th centiles. Tarassenko 96.0. | as above |
| 5 | p5_vs_sbp_ward | mean 126 SD 21.5; 83/90/100; 158/168/185 | yes | Smith 126.0 (21.6); Watkinson manual thresholds <=83, 84-90, 91-100, 101-157, 158-167, 168-184, >=185; means 125 and 128; Tarassenko 128.5. | as above |
| 6 | p5_vs_temp_ward | mean 36.5 SD 0.5; 35.4/35.9/37.4/38.4 | yes | Smith 36.7 (0.5); Watkinson 36.4 [mean], thresholds <=35.4, 35.5-35.9, 36.0-37.3, 37.4-38.3, >=38.4. | whiterose, PMC6062656 |
| 7 | p5_supplemental_o2_share | 0.185 (0.162-0.194) | yes | Smith: 18.7% all, medicine 18.4, surgery 19.4, other 16.2. Watkinson 17.8 and 18.2%. | whiterose, PMC6062656 |
| 8 | p5_avpu_share | A .986 V .009 P .004 U .001 | yes | Smith: A 98.6, V 0.9, P 0.4, U 0.1; medicine A 97.9, surgery 99.5. | whiterose |
| 9 | p5_news_band_share_sets | 0.73/0.11/0.06/0.06/0.03 | yes | Recomputed from Smith Table 2 any-outcome sens/spec with prevalence 0.9%: P(NEWS>=3)=0.267, >=4 0.155, >=5 0.091, >=7 0.030, giving 0.733/0.113/0.063/0.062/0.030. | whiterose |
| 10 | p5_news_first_band_admissions | <3 .74, 3-5 .20, >5 .06 | yes | Redfern 2019 Table 1: 102,674 (74), 27,409 (20), 8,050 (6) of 138,133 admissions. | PMC6773325 |
| 11 | p5_news_zero_share | Assumed 0.35 | yes (Assumed, consistent) | Forster 2018 (respiratory department, Nottingham): 17.86% of observations NEWS 0, as stated and set aside. | PMC6067348 |
| 12 | p5_age_temp_offset | -0.23 C | yes | Geneva 2019: age >=60 lower by 0.23 C on average (healthy adults). Gomolin 2007: afternoon rise 0.69 F young vs 0.14 F old (nursing home vs high-school students). | PubMed 30976605, 17570315 |
| 13 | p5_age_rr_offset | +0.5 to +1.4 | yes | Badawy Table 2: >=65 22.3 vs <65 21.8 (maximal RR). Smith: medicine 17.3 vs surgery 15.9 (specialty, as the row notes). | PMC5812442, whiterose |
| 14 | p5_copd_spo2_target | 88-92% (others 94-98%) | yes | BTS 2017 hospital summary: 94-98% for most, 88-92% for those at risk of hypercapnic failure. | brit-thoracic.org.uk PDF |
| 15 | p5_copd_t2rf_spo2_on_air | 0.774; 0.195; 0.0055 | yes | Pimentel 2019: 77.4% of documented T2RF admissions had >=1 SpO2 >92% on air; 48,898/251,266 = 0.195 at risk; 1,394/251,266 = 0.0055. | PMC6995996 |
| 16 | p5_hypertension_inpatient_bp | 0.78 | yes | Rastogi 2021: 17,821 of 22,834 (78%) adults admitted to medicine with noncardiovascular diagnoses, 10 Cleveland Clinic hospitals, 2017. | PubMed 33369614 |
| 17 | p5_af_resting_hr | <110 met 97.7%; <80 met 67%; HF+AF discharge 75 (69-84) | yes | RACE II: 304 (97.7%) vs 203 (67.0%). Xing 2022: median discharge HR 75 (69-84), 1,760 Chinese HF patients with AF. | PubMed 20231232, 34982055 |
| 18 | p5_hf_discharge_hr | median 76 (66-86); bands .147/.239/.289/.187/.139 | yes | DeVore 2016 (OPTIMIZE-HF, LVEF <40%, AF excluded): 76 (66-86). Habal 2014 counts 1,333/2,170/2,631/1,700/1,263 of 9,097 recompute to 0.147/0.239/0.289/0.187/0.139 (Ontario). | PubMed 26920611, 24297690 |
| 19 | p5_rr_digit_preference | recorded 0.718 (0.671-0.764); true 0.130 | yes | Semler: 71.8% (67.1-76.4) vs 13.0%; Badawy: max RR 18 or 20 on 75% of hospital days. | PubMed 23197319, PMC5812442 |
| 20 | p5_rr_recorded_bias | +2 (+1 to +2.5) | yes | Semler: median difference 2 /min. Gonem 2026: wearable 2.5 higher than manual, LoA -7.9 to 12.9 (note: this is automated over manual, not recorded over true). Takayama 2020: 15-s count overestimates, NRMSE 15.0% (outpatients). Lovett 2005: nurse SD 3.3 vs criterion 4.8 (ED triage). | PubMed 23197319, 41240250, 32187444, 15635313 |
| 21 | p5_rr_not_recorded | Assumed 0.05 | yes (Assumed, consistent) | Odell 2007: RR recorded 6.0% to 77.9%; Smith & Oakey 2006: EWS derivable from 69.7% of sets. | PubMed 17420083, 16480345 |
| 22 | p5_spo2_device_error | Arms <=3.0% finger, <=3.5% ear/reflectance, 70-100% | yes | FDA 510(k) guidance Table 3: transmittance wrap/clip <=3.0%, ear clip <=3.5%, reflectance <=3.5%, over 70-100%. Valbuena 2022: occult hypoxaemia 10.2% White, 21.5% Black (pre-ECMO). | fda.gov, PubMed 34592317 |
| 23 | p5_bp_device_error | mean <=5, SD <=8 mmHg | yes | Stergiou 2019 criterion 1: mean <=5 mmHg, SD <=8 mmHg. Mirdamadi 2017: manual up to 15 mmHg higher (ICU/CCU/ED, Iran). | ora PDF, PubMed 28761452 |
| 24 | p5_temp_site_range | oral 35.73-37.41 etc. | yes | Geneva 2019: rectal 36.32-37.76, tympanic 35.76-37.52, oral 35.73-37.41, axillary 35.01-36.93. | PubMed 30976605 |
| 25 | p5_vs_consecutive_change_sd | Assumed: pulse 6, SBP 10, SpO2 1.5, temp 0.3, RR 2 | partly (Assumed) | Marked as assumed. The stated basis is not consistent for SpO2: 1.5% is below the device Arms (<=3.0%, FDA) that the row says bounds it from below. Pulse, SBP (device SD <=8) and the upper bound (between-patient SDs 15.8, 21.6, 2.4, 0.5, 3.0) are consistent. | fda.gov, ora PDF, whiterose |
| 26 | p5_obs_delayed_missed | 0.313/0.171; NEWS>5 0.535/0.44; wards 0.055-0.452 | yes | Redfern: 17.1% missed, 31.3% delayed; NEWS >5: 44% missed, 53.5% delayed; ward missed 5.5-45.2%. Griffiths (HS&DR): 16% missed. | PMC6773325, PubMed 30516947 |
| 27 | p5_obs_night_completion | 0.73 vs 0.25 | yes | Hope 2018 citing Hands: performed as scheduled 73% at 12:00-17:59, 25% at 00:00-05:59. | PMC6001445 |
| 28 | p5_obs_missed_high_score_night | 0.474; 0.312 | yes | Hands 2013: 47.42% (ViEWS 7-8) and 31.22% (>=9) at 20:00-23:59 with no obs in next 6 h; 950,043 sets. | PubMed 23603474 |
| 29 | p5_ews_paper_error | 0.21 (0.19-0.27) | yes | Smith & Oakey 21.9% (571/2,607), 24.4% of should-trigger patients did not; Kolic 18.9%; Gordon & Beckett: total incorrectly calculated 21% (SEWS, overnight, patients of concern); Austen: accurate 73% ED / 79% AAU (27/21% wrong), underscoring 11x overscoring. | PubMed 16480345, 25703784, 21515526, 22685696 |
| 30 | p5_ews_electronic_error | 0.05 (0.04-0.12) | partly | Mohammed 2009: 96% accurate on device, 88% on ward at 4 weeks; Prytherch 2006: 10% vs 29%; Sefton 2017: 94.6% vs 55.7%. Values right, but Sefton is a paediatric (PEWS) vignette study, not adult. | PubMed 19127227, 16806641, 27832032 |
| 31 | p5_cbg_values_diabetes | mean 9.2 (166 mg/dL); >10 0.317; <3.9 0.035 | yes | Cook 2009 non-ICU: patient-day-weighted mean 166 mg/dL, >180 mg/dL 31.7%, <70 mg/dL 3.5%; 126 US hospitals, 2007; all tested patients, not only diabetes. Kopanz 2021: median daily BG 170 mg/dL (paper chart), Austria. | PubMed 20013863, 32935559 |
| 32 | p5_cbg_frequency | before meals + bedtime; NPO/continuous feed q4-6h | yes | Diabetes Canada ch. 16: as stated; 1-2 h on IV insulin. | diabetes.ca |
| 33 | p5_cbg_meter_error | ISO 15197 +/-0.83 mmol/L or 15%; SD about 7.5% | yes | Pleus 2020: 14 of 18 met; Jendrike 2019: CV <=2.4%. 15%/1.96 = 7.65%, so "about 7.7%" is the exact derivation. | PubMed 31958308, 30547683 |
| 34 | p5_diabetes_bed_share_hypo | beds 0.18; severe hypo 0.07; rescue 0.014 | yes | NaDIA 2019: 18% of beds (14% in 2010); severe hypoglycaemia 7% (Chart 2.1 total 6.8%); injectable rescue 1.4%. | hqip.org.uk PDF |

## L5: backgrounds

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p5_ltc_prevalence_all_adult_stays | HTN 53.2 ... cancer 7.3 | yes | SB303 Supp. Table 1: HTN 53.2, DM 26.4, lung 20.5, obesity 17.0, kidney 16.3 (moderate 3.3 M, severe 1.7 M of ~30.2 M = 10.9, 5.6), HF 14.2, dementia 6.2, valvular 6.5, PVD 5.5, cancer 7.3. | hcup-us SB303 |
| 2 | p5_ltc_prevalence_by_service_line | gen med HTN 62.4 ... | yes | Appendix rows recomputed (uncomplicated + complicated): gen med HTN 62.4 (text says 62.5), DM 33.2, lung 25.5, kidney 22.8, HF 19.5, dementia 9.1, obesity 17.9; surgical 63.4/26.6/21.8/18.7/14.5/13.2/2.6; injury 57.1/21.4/17.7/11.7/12.5. | SB303 |
| 3 | p5_ltc_count_by_age | 18-24 52.2/40.1/7.7 ... 85+ 2.5/24.8/72.7 | yes | Supp. Table 2 matches. | SB303 |
| 4 | p5_diabetes_share_by_age | 10.3/22.6/33.9/38.1/26.9; T1 5% (50% at 18-34, ~1% at 65+) | partly | Recomputed from SB279 Figure 1 and Ns: 10.3, 22.6, 33.9, 38.1, 26.9; T1 4.6% overall, 50.0% at 18-34, 1.2% at 65-84, 0.6% at 85+. Numbers right, but the population note is wrong: SB279 covers **nonmaternal** stays, so 18-34 does not include maternal stays. | hcup-us SB279 |
| 5 | p5_af_share_by_age | 0.7/7.3/15-28/<=45 | yes | SB236 2014 AF rates 54, 760, 5,397, 16,309 per 100,000; SB225 2014 stay rates 7,546, 10,426, 19,511 (65-74), 36,167 (75+). Recomputed: 0.72, 7.29, 14.9-27.7, <=45.1. | hcup-us SB236, SB225 |
| 6 | p5_obesity_bmi30_by_age | 35.5/46.4/38.9, all 40.3; >=40 9.5/12.0/6.6, 9.4 | yes | NCHS DB508 Aug 2021-Aug 2023: as stated (9.4 crude; 9.7 age-adjusted). | cdc.gov db508 |
| 7 | p5_diabetes_treatment_mix | Assumed 35/20/45 | yes (Assumed, consistent) | McDaniel 2023: insulin 26.55 (24.14-29.07), SU 23.66 (20.67-26.85), metformin 55.60. NaDIA: type 1 about 7% of inpatients with diabetes (glossary). | frontiersin.org, NaDIA PDF |
| 8 | p5_diabetes_inpatient_prevalence_uk | 18%; 14% 2010; 25-31% at 11 sites | yes | NaDIA 2019 as stated (chart 18.1%). | NaDIA PDF |
| 9 | p5_ltc_pairs_with_diabetes | HTN 68.8 vs 30.2 (OR 5.1) ... | yes | SB93 Table 3 as stated; ORs recompute to 5.10, 3.64, 3.64, 2.98, 1.82. | hcup-us SB93 |
| 10 | p5_ltc_by_journey_hip_fracture | dementia 25.5; DM 18-22; HF 16-17; HTN 66-68 ... | yes | Neuman 2014 (n=56,729, age >=50): dementia 25.5/25.5, DM 20.2/21.6, CHF 16.0/16.6, HTN 66.0/67.4, lung 20.2/15.8, arrhythmia 21.3/22.6, MI 6.0/5.7, mean age 82.2/81.1. NSQIP 65+ (n=114,359): DM 17.9, HTN 68.1. Note: Neuman's women row is also inconsistent (counts 4,059 of 15,904 printed as 74.5%), not only renal. | jamanetwork 1883020, 2834554 |
| 11 | p5_ltc_by_journey_possible_acs | DM 34.0; HTN 64.3; HF 24.3 ... | yes | Rogers 2007 NRMI-4 NSTEMI (n=132,551, 2000-02): all values as stated. | jamanetwork 486657 |
| 12 | p5_ltc_by_journey_sepsis | DM 35.7; lung 30.9; renal 26.8; HF 25.4 ... | yes | Rhee 2017 (n=173,690): all as stated. MGB 2023 bacterial sepsis (n=30,604): DM 32.7, CHF 28.7. | jamanetwork 2654187, 2809966 |
| 13 | p5_ltc_by_journey_heart_failure | HTN 86.7; CAD 48.5 ... | yes | GWTG-HF (n=774,419): as stated; dementia not reported. ADHERE: HTN 73, CAD 57, DM 44. | jamanetwork 2801899, PubMed 15846257 |
| 14 | p5_ltc_by_journey_copd | HTN 50.6-74; DM 25-30; CAD 29-30; HF 23.9 ... age 68.7 | partly | SB106 figures quoted (50.6, 46.2, 29.9, 23.9, 20.7, age 68.7) are for **all** COPD principal-diagnosis stays; the acute-exacerbation column is 50.1, 47.5, 31.0, 25.3, 21.6, age 69.7. MDPI 2025 (13.6% with AKI): weighted HTN 74.0, DM 30.3, CAD 28.7, CKD 3-4 10.4 (smokers >=35, HF decompensation excluded). Close, but not the exacerbation population for SB106. | hcup-us SB106, mdpi |
| 15 | p5_ltc_by_journey_pneumonia | any 78; lung 42; heart 35; immuno 30; DM 26; ages 30/34/22/14; median 57 | yes | EPIC Table 1 (n=2,320): as stated; nursing-home dependent and recent hospitalisation excluded. | stacks.cdc.gov PDF |
| 16 | p5_ltc_by_journey_appendicitis | DM 4.0; HTN 15.2; COPD 0.9; smoker 21.6; age ~38 | yes | Ingraham 2010 (n=32,782): summed group counts 1,318, 4,978, 294, 7,067 give 4.02, 15.19, 0.90, 21.56%; mean age 38.05. | jamanetwork 406271 |
| 17 | p5_ltc_by_journey_elective_joint | THA/TKA DM 11.3/17.7 ... | yes | NSQIP 2011-12 US columns: as stated. Bone Joint J 2022 had no link and was not opened. | jamanetwork 2426412 |
| 18 | p5_background_classes | Assumed class table | yes (Assumed, consistent) | Juul-Larsen 2020: 8 latent classes, 129,900 Danish acute medical patients >=65. | PubMed 32184671 |
| 19 | p5_background_class_shares_by_age | Assumed | yes (Assumed) | Marked; no source claimed. | - |
| 20 | p5_background_journey_tilts | Assumed | yes (Assumed) | Marked; no source claimed. | - |
| 21 | p5_journey_age_mix | Assumed except pneumonia; other admitted .29/.29/.17/.24 | partly (Assumed) | SB225 2014 stays 8.7/8.7/5.2/7.2 M give .29/.29/.17/.24 (yes). The pneumonia re-banding of EPIC 30/34/22/14 to .25/.37/.20/.18 does not follow from a uniform split within bands (that gives about .25/.39/.15/.21); the 65-74 and 75+ shares need their method stated. | SB225, EPIC PDF |
| 22 | p5_hypoglycaemia_by_diabetes_treatment | 6.8; T1 27.0; T2 insulin 12.0; non-insulin 2.4; diet 1.5 | yes | NaDIA Chart 2.1 2019 labels: 27.0, 12.0, 2.4, 1.5, total 6.8. | NaDIA PDF |
| 23 | p5_hypoglycaemia_rescue | 1.4% (2.4% 2010); 1.3-1.8 | yes | Chart 2.2: 2.4, 1.7, 1.8, 1.3, 1.4. | NaDIA PDF |
| 24 | p5_dka_hhs_in_hospital | DKA 3.6%; HHS 0.2% | yes | Charts 2.3-2.4: DKA 2.6-4.4 over years, 3.6 in 2019; HHS 0.2%. | NaDIA PDF |
| 25 | p5_ckd_aki_dialysis_or | 1.95 to 40.07 | yes | Hsu 2008 (Kaiser N. California, 1,746 cases vs 600,820): aOR 1.95 (stage 3) to 40.07 (stage 5). | PMC2673528 |
| 26 | p5_diabetes_ssi_or | 1.53 (PI 1.11-2.12); cardiac 2.03 | yes | Martin 2016 as stated. | PubMed 26503187 |
| 27 | p5_dementia_delirium_or | 6.62 (4.30-10.19) | yes | Ahmed 2014 as stated. | PMC4001175 |
| 28 | p5_new_af_in_sepsis | 8/10/23%; 7.2%; stroke aOR 2.70; death aRR 1.07 | yes | Kuipers 2014: 8, 10, 23% (ICU). Walkey 2013: newly diagnosed AF 7.2% (Medicare 5%). Walkey 2011: stroke aOR 2.70 (2.05-3.57), mortality aRR 1.07 (1.04-1.11), severe sepsis, California 2007. | PMC4296551, PMC3695631, PMC3408087 |
| 29 | p5_rcri_weights | 6 items; 1.6/4.0/7.9/12.9; CCS 3.9/6.0/10.1/15.0 | yes | RCRI review page: as stated (1.6-12.9% attributed to Roshanov 2021). | mdcalc.scholasticahq.com |
| 30 | p5_ariscat_weights | points and bands | yes | mdcalc: all points and <26 / 26-44 / >=45 as stated. | mdcalc.com |
| 31 | p5_padua_vte | BMI>=30 1; HF/RF 1; 11.0% vs 0.3%; HR 32.0; prophylaxis HR 0.13 | yes | mdcalc items; Barbar 2010: 31/283 (11.0%) vs 2/711 (0.3%), HR 32.0 (4.1-251.0), prophylaxis HR 0.13 (0.04-0.40). | mdcalc, PubMed 20738765 |
| 32 | p5_hf_sepsis_fluid | 25% vs 37% (aOR 0.63); mortality aOR 0.92; no interaction | yes | Powell 2022 (n=5,278, Kaiser): 96/380 vs 699/1911, aOR 0.63 (0.47-0.85); mortality 0.92 (0.69-1.24); interaction aOR 1.00. Acharya 2021: OR 0.99 is for ventilation with a >=30 mL/kg bolus. | PMC9547322, PMC8376054 |
| 33 | p5_obesity_ssi_or | 1.1 to 4.4 | yes | Thelwall 2015: 1.1- to 4.4-fold adjusted odds by operation, 206 NHS hospitals. | PubMed 26197212 |
| 34 | p5_mortality_by_comorbidity_count | 258/188/388; 34/83/279; 181/231/301 | yes | SB303 Supp. Table 5: 258.3/188.4/387.6; 33.9/82.6/278.5; 180.8/230.5/300.6. | SB303 |
| 35 | p5_baseline_reading_offsets | Assumed | yes (Assumed) | Marked; COPD 88-92% band consistent with BTS and Pimentel (L3 rows 14-15). | - |

## Counts

69 rows (L3 34, L5 35).

- yes: 64 (of which 11 Assumed rows found marked and consistent)
- partly: 5 (L3 25, L3 30; L5 4, L5 14, L5 21)
- no: 0
- could not open: 0

## Corrections

- **L5 4:** SB279 is nonmaternal stays; drop "18-34 includes maternal stays".
- **L5 14:** SB106 numbers are all-COPD principal-diagnosis stays; use the acute-exacerbation
  column (HTN 50.1, tobacco 47.5, CAD 31.0, HF 25.3, dysrhythmia 21.6, age 69.7) or relabel.
- **L5 21:** state how EPIC's 65-79 and 80+ bands were split; a uniform split gives about
  .25/.39/.15/.21, not .25/.37/.20/.18.
- **L3 25:** SpO2 consecutive-change SD 1.5% is below the FDA Arms (<=3%) that the row cites as
  its lower bound; restate the basis or raise the value.
- **L3 30:** Sefton 2017 is paediatric (PEWS).
- Minor: L3 33's derived SD is 7.65% (15%/1.96), not 7.5%; L5 2 general-medical HTN is 62.5 in
  the text (62.4 from the appendix rows); L5 10 Neuman's women row is also inconsistent; L3 1's
  Tarassenko data are monitored UK/US data, not manual UK ward sets.
