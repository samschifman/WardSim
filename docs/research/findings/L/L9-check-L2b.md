# L9: independent check of the L2b register rows (trouble that begins in hospital)

Run 18 December 2026 by a separate agent that saw only each row of `L2b-register-rows.csv`
(definition, claimed value and range, population, links) and did not read `L2b-in-hospital.md`.
PMC full texts were read through NCBI E-utilities (`efetch db=pmc`); PDFs (JBDS 4th edition,
NaDIA 2019, Griffiths 2018 HSDR, NHSN manual ch. 7 January 2026, Dudeck 2013 NHSN 2012 summary,
HCUP SB #319, UKHSA SSISS 2023-24, Smith 2016, NAIF 2015, Dhatariya and Brown 2022) were opened
directly and converted to text; the CDC CAUTI background page was read by WebFetch. The CDC Stacks
copies of Rhee 2019 and Magill 2018 returned "Access Denied", so the same articles were read in PMC
(PMC6697188, PMC7978499). Derived arithmetic was recomputed.

**Link error found:** the Manzoor et al. 2026 link given (europepmc MED/41362632) opens an unrelated
article (auricular acupoint therapy in cancer). The paper meant is PMID 42752912, PMC13586897
("Underlying Causes and Preventability of Hospital-Onset Sepsis Events", JAMA Netw Open 2026;
e2634324). It was checked there. Correct the link wherever Manzoor is cited (rows 49-56).

The priority rows named in the brief are marked **(P)**.

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p5_hypo_level1_incidence_per_admission | 21.5% (18-22%) | partly | Ruan 2020: 32,758 admissions, 17,658 inpatients, Oxford 2014-18; level 1 21.5% (7,030). JBDS 4th ed quotes NaDIA 2016: 20% of inpatients with an episode < 4.0 in the 7 days before audit (a snapshot prevalence, not per admission). **NaDIA 2017's 18.4% is not in the JBDS guideline**; source it elsewhere or drop it. | PMC7286944; JBDS PDF |
| 2 | p5_hypo_level2_incidence_per_admission | 9.6% (7.0-9.6%) | partly | Ruan: 9.6% (3,154). JBDS: NaDIA 2016 8.4% < 3.0 (7-day snapshot). **NaDIA 2017's 7.0% is not in JBDS.** NaDIA 2019 chart 2.1 gives the total < 3.0 as 7.1% (2017) and 6.8% (2019), so the low end should be 6.8-7.1 with that citation. | PMC7286944; JBDS; NaDIA 2019 |
| 3 | p5_hypo_level1_incidence_type1 | 37% (35-40%) | yes | Ruan: level 1 in type 1 37% (type 2 18%); 35-40% across age groups. | PMC7286944 |
| 4 | p5_hypo_severe_last7days_by_type **(P)** | T1 27.0; T2 ins 12.0; T2 non-ins 2.4; diet 1.5; all 6.8 (2010: 28.0/18.8/7.3/3.7/11.8) | yes | NaDIA 2019 chart 2.1 (< 3.0 mmol/L, last 7 days of stay, England): 2019 values and 2010 values exactly as claimed. 15,479 inpatients, snapshot. | NaDIA 2019 PDF |
| 5 | p5_hypo_injectable_rescue_per_inpatient | 1.4% (1.3-2.4%) | yes | NaDIA 2019 chart 2.2: 2.4 (2010), 1.7, 1.8, 1.3 (2017), 1.4 (2019; 190 inpatients). JBDS quotes NaDIA 2016 1.7%. | NaDIA 2019; JBDS |
| 6 | p5_hypo_recurrence_given_episode | T2 51%/39%; T1 55%/45% | yes | Ruan: exactly so (admissions with at least one episode). | PMC7286944 |
| 7 | p5_hypo_rate_by_medication_type2 **(P)** | metformin alone 1.5%; rapid + long analogue + IV insulin 33% | yes | Ruan: level 2, type 2: metformin only 1.5%; rapid-acting analogue + long-acting analogue + IV insulin 33%. | PMC7286944 |
| 8 | p5_hypo_timing_within_admission | majority within ~50 h; constant first 100 h | yes | Ruan: "majority ... within the first 50 h"; corrected for those still in hospital, level 2 in type 2 constant for the first 100 h at 0.15 events/h/admission (the constancy is stated for level 2, type 2 only). | PMC7286944 |
| 9 | p5_hypo_timing_within_day **(P)** | peaks ~3 h after lunch and dinner (test-corrected); < 2.9 overnight/early morning | yes | Ruan: after correcting for tests per hour, peaks ~3 h after lunch and dinner, smaller one after breakfast (11:00, 16:00, 24:00); highest rate per test 01:00-05:00. JBDS: glucose < 2.9 "most likely ... overnight and first thing in the morning" (Ulmer 2015, Rajendran 2014). | PMC7286944; JBDS |
| 10 | p5_periop_hypo_level1_elective_surgery **(P)** | 10.7% (10.7-24.8%) | yes | Han 2022: 1,410 T2DM elective surgery, Xiangya Hospital, Jul-Dec 2019; level 1 (3.0-3.9) 10.7%, level 2 1.8%. Liu 2023: 24.78% (109/440), but defined as postoperative < 3.9 in patients all on postoperative insulin (Nanjing), so it is a different threshold and population, as the row's "depending on threshold" half-says. | PMC9092794; PMC10480020 |
| 11 | p5_periop_hypo_level2_elective_surgery | 1.8% | yes | Han: 1.8% < 3.0. | PMC9092794 |
| 12 | p5_periop_hypo_or_preop_insulin **(P)** | 1.82 (1.02-3.26) | yes | Han Table 2: OR 1.822 (1.020-3.256). Note the reference group is "oral and others", and "others" includes IV insulin and insulin pump, so it is not strictly "vs oral/other non-insulin". | PMC9092794 |
| 13 | p5_periop_hypo_or_diabetes_duration | 2.74 (1.51-4.95) | yes | Han: 2.736 (1.512-4.951). | PMC9092794 |
| 14 | p5_periop_hypo_or_low_bmi | 5.13 (1.32-20.03) | yes | Han: 5.133 (1.316-20.028). | PMC9092794 |
| 15 | p5_periop_hypo_or_glucose_variability | 2.88 (1.63-5.09) | yes | Han Table 2: 2.879 (1.629-5.087) (text says 2.897). | PMC9092794 |
| 16 | p5_hypo_treatment_threshold | < 4.0 mmol/L | yes | JBDS: any glucose < 4.0 in an inpatient with diabetes should be treated. | JBDS |
| 17 | p5_hypo_severity_classification | mild / moderate / severe as claimed | yes | JBDS algorithm: same wording. | JBDS |
| 18 | p5_hypo_recheck_interval **(P)** | 15 min (10-15 for moderate/enteral); min 10 | yes | JBDS: mild recheck after 15 min; moderate 10-15 min; NBM/enteral 10-15 min; severe (IV glucose) recheck after 10 min. | JBDS |
| 19 | p5_hypo_resolution_one_treatment **(P)** | 15 g 32-63%; 20 g 55-89% | yes | JBDS citing Vindedzis 2012: exactly so. JBDS also says the 20 g figures are 55% after a 5-minute wait and 89% after a 10-minute wait, so the range reflects the recheck delay, not patient variation. | JBDS |
| 20 | p5_hypo_repeats_allowed | up to 3 | yes | JBDS: repeat up to 3 times (30-45 min) then call doctor / IV glucose. | JBDS |
| 21 | p5_hypo_still_low_if_undertreated | 57% / 30% / 26% | yes | JBDS citing Larsen 2006 (125 T1DM adults, CGM): exactly so. | JBDS |
| 22 | p5_hypo_monitoring_after_episode | 24-48 h | yes | JBDS: continue regular CBG monitoring for 24 to 48 hours. | JBDS |
| 23 | p5_glucagon_onset | up to 15 min | yes | JBDS: "may take up to 15 minutes to work". | JBDS |
| 24 | p5_periop_cbg_recorded_all_stages | 43.0% (40.6-47.0) | yes | NaDIA 2019 Table 7.2: all four 43.0; elective 47.0, emergency 40.6. | NaDIA 2019 |
| 25 | p5_periop_cbg_recorded_on_ward_arrival | 85.5% (85.6/85.8) | yes | Table 7.2: 85.5 total, 85.8 elective, 85.6 emergency. | NaDIA 2019 |
| 26 | p5_elective_prioritised_avoid_starvation | 80.2% | yes | Table 7.3: 80.2. | NaDIA 2019 |
| 27 | p5_drugs_omitted_day_of_surgery | as listed | yes | Dhatariya and Brown 2022 (updated January 2022, after CPOC 2021): SGLT2i omit day before and day of; acarbose/meglitinides omit if not eating; sulfonylureas omit, evening dose if eating; metformin continue (if once or twice daily), skip lunchtime dose; pioglitazone, DPP-4i, GLP-1 RA as normal. | diabetesonthenet PDF |
| 28 | p5_medication_error_chart_share | 30.4% (44.5-30.4) | yes | NaDIA 2019 chart 3.1: 44.5 (2010) to 30.4 (2019). | NaDIA 2019 |
| 29 | p5_insulin_treated_chart_error_share | T2 ins 40.3%; T1 37.2% (19.7-40.3) | yes | Chart 3.2 (2019): T1 37.2, T2 insulin 40.3, T2 non-insulin 23.4, diet 19.7, total 30.4. | NaDIA 2019 |
| 30 | p5_severe_hypo_given_medication_errors | 15.5% vs 7.5% | yes | JBDS citing NaDIA 2016: exactly so. | JBDS |
| 31 | p5_hai_point_prevalence | 3.2% (2.9-3.5); 4.0% 2011 | yes | Magill 2018: 394/12,299 (3.2%, 2.9-3.5), 199 hospitals; 2011 4.0% (3.7-4.4). | PMC7978499 |
| 32 | p5_hai_prevalence_by_type | pneu 0.89; GI 0.74; SSI 0.56; BSI 0.41; UTI 0.32 | yes | Magill (2015, per 100 patients): exactly so. | PMC7978499 |
| 33 | p5_hai_ward_share | 57.5% | yes | 199/346 non-SSI infections with a location (57.5%) attributed to ward or nursery. | PMC7978499 |
| 34 | p5_urinary_catheter_prevalence | 18.7%; 12-16% during stay (12-23.1%) | partly | Magill: 18.7% (2015) correct, but **2011 was 23.6% (2,659/11,282), not 23.1%**. NHSN ch. 7 (Jan 2026): 12-16% of adult inpatients at some time. CDC background page says 15-25%. Correct the range top to 23.6. | PMC7978499; NHSN ch. 7; CDC page |
| 35 | p5_central_line_prevalence | 16.9% (16.9-17.8) | partly | 16.9% (2015) correct; **2011 was 18.8% (2,121), not 17.8%**. Range should be 16.9-18.8. | PMC7978499 |
| 36 | p5_cauti_hazard_per_catheter_day_colonisation | 3-7%/day (3-10% bacteriuria) | yes | NHSN ch. 7: each catheter day "3%-7% increased risk" of CAUTI. CDC page: daily risk of bacteriuria 3-10%. | NHSN ch. 7; CDC page |
| 37 | p5_cauti_rate_per_1000_catheter_days_ward | 1.4 (1.2-1.7) | yes | Dudeck 2013 Table 5: med/surg 1.4; medical 1.5, surgical 1.7, orthopaedic 1.2, telemetry 1.4 (neurology 2.0 and neurosurgery 2.8 lie outside the range). | Dudeck PDF |
| 38 | p5_urinary_catheter_utilisation_ward | 0.18 (0.16-0.26) | yes | Table 5: med/surg 0.18; medical 0.16, surgical 0.22, orthopaedic 0.26. | Dudeck |
| 39 | p5_cauti_minimum_catheter_days | > 2 consecutive days | yes | NHSN ch. 7: IUC in place more than 2 consecutive days (day of placement = day 1). | NHSN ch. 7 |
| 40 | p5_cauti_bedside_signs | fever > 38.0; suprapubic; CVA | yes | SUTI 1a: those three; urgency, frequency, dysuria cannot be used while IUC in place. | NHSN ch. 7 |
| 41 | p5_clabsi_rate_per_1000_line_days_ward | 0.8 (0.5-0.9) | yes | Table 3: med/surg 0.8; medical 0.9, surgical 0.8, orthopaedic 0.5, telemetry 0.9. | Dudeck |
| 42 | p5_central_line_utilisation_ward | 0.15 (0.11-0.17) | yes | Table 3: med/surg 0.15; medical 0.17, surgical 0.17, orthopaedic 0.11, telemetry 0.13. | Dudeck |
| 43 | p5_nvhap_rate_per_1000_patient_days | 0.96 (0.95-0.97); facility 0-1.44 | partly | Jones 2023: 0.96 (0.95-0.97) per 1,000 patient-days, 74.9% outside ICU: correct. **The facility range 0-1.44 is per 100 admissions** (median 0.52, IQR 0.35-0.69), not per 1,000 patient-days. | PMC10196873 |
| 44 | p5_nvhap_rate_per_100_admissions | 0.55% (0.54-0.55); 0.77% admin 2023 | yes | Jones: 0.55 (0.54-0.55). HCUP SB #319: 767.2 per 100,000 stays in 2023 (676.2 in 2019, peak 909.5 in 2021). | PMC10196873; SB319 |
| 45 | p5_nvhap_rate_by_comorbidity_count | 188.6/368.2/540.8/733.7/1207.3 | yes | SB #319 Table 1, 2023 values exactly; 38 states, age 1+. | SB319 |
| 46 | p5_nvhap_rate_by_age | 284.8/821.6/1005.9/955.6 | yes | Table 1, 2023 values exactly. | SB319 |
| 47 | p5_nvhap_mortality | 22.4% (13.8-24.4) | yes | Jones 22.4% (7,361/32,797). SB #319: 13.8% (2019), 24.4% (2021), 16.2% (2023). | PMC10196873; SB319 |
| 48 | p5_nvhap_oxygenation_trigger_rate | 5.1/100; 8.9/1000 days | yes | Jones: 303,883 admissions; 5.1 (5.03-5.06) per 100, 8.9 (8.88-8.94) per 1,000 days. | PMC10196873 |
| 49 | p5_hospital_onset_sepsis_per_admission **(P)** | 0.5% (day 3+) to 0.9% (day 4+) | partly | Both figures are in the sources: Rhee 2019, 11,534/2.2 m = 0.5%, onset day 3+ (136 Cerner hospitals, 2009-15; patients with community-onset sepsis who later had hospital-onset sepsis were counted as community-onset, so 0.5% is a floor). Manzoor 2026: 5,212/558,037 = 0.9%, updated criteria, day 4+ (9 Mass General Brigham hospitals, 2021-23). The row implies the onset day explains the spread; it cannot (day 4+ is a stricter window yet gives the higher rate). The difference is cohort, era and criteria. Relabel the range as "two cohorts", not "onset day 3+ vs 4+". Manzoor link is wrong (see top). | PMC6697188; PMC13586897 |
| 50 | p5_hospital_onset_share_of_sepsis | 12.1% (10-20% prior) | yes | Rhee: 11,534/95,154 = 12.1%; introduction: "may account for 10-20%". | PMC6697188 |
| 51 | p5_hospital_onset_sepsis_onset_day **(P)** | day 3 (ASE) or day 4 (updated) | yes | Rhee: blood culture, antibiotic and organ dysfunction all on hospital day 3 or later (day 1 = admission). Manzoor: updated CDC criteria, onset on hospital day 4 or later. | PMC6697188; PMC13586897 |
| 52 | p5_hospital_onset_sepsis_mortality | 33.4% (31-37) | yes | Rhee 33.4% (3,851); Manzoor 37% (93/250). | both |
| 53 | p5_hospital_onset_sepsis_hazard | aHR 3.0; aOR 2.1; unadj HR 5.1 | yes | Rhee: HR 5.1 (4.9-5.3) unadjusted; adjusted 3.0 (2.9-3.2) vs patients admitted without CO-sepsis (time-varying); aOR 2.1 (2.0-2.2) vs CO-sepsis. | PMC6697188 |
| 54 | p5_hospital_onset_sepsis_sources | resp 56% (NV-HAP 44%); BSI 17%; intra-abd 15% | yes | Manzoor: of 198 infection-related: respiratory 111 (56%), NV-HAP 88 (44%), primary bloodstream 33 (17%), intra-abdominal 29 (15%). | PMC13586897 |
| 55 | p5_hospital_onset_sepsis_preventable **(P)** | 31% (23-41) | yes | Manzoor: 31 of 100 infection-related cases potentially preventable (95% CI 23-41%; Likert 1-3). | PMC13586897 |
| 56 | p5_hospital_onset_sepsis_los | median 19-21 (IQR 13-36) | yes | Rhee median 19 d; Manzoor 21 (13-36) (the IQR is Manzoor's). | both |
| 57 | p5_ssi_risk_hip_replacement | 0.5% (0.4-0.5); 173,326 | yes | SSISS Table 3, April 2019 to March 2024: 796 SSIs, 0.5% (0.4-0.5). | SSISS PDF |
| 58 | p5_ssi_risk_knee_replacement | 0.4% (0.3-0.4); 172,773 | yes | Table 3: 652 SSIs, 0.4% (0.3-0.4). | SSISS |
| 59 | p5_ssi_risk_by_category | knee 0.4 ... large bowel 8.5 | yes | Table 3: all nine values match. | SSISS |
| 60 | p5_ssi_incidence_density_inpatient | hip 0.2 ... small bowel 6.1 (0.1-15.7) | yes | Table 3 matches (small bowel 6.1; note the report's text wrongly gives cholecystectomy 6.1, but its table says 5.3). | SSISS |
| 61 | p5_ssi_detected_on_readmission_share | 45.5-98.9% | yes | "ranging from 45.5% to 98.9%" for 0-3 day stays, FY 2023-24. | SSISS |
| 62 | p5_ssi_median_time_to_infection | 16; 7; 8; 18; 19; 22; 25; IQR 21/33; 95th 103/262 | yes | Exactly so (95th centiles 103.0 and 262.3). | SSISS |
| 63 | p5_pressure_ulcer_point_prevalence | 6.6% (5.3-8.0); unweighted 7.1 | yes | Smith 2016: weighted 6.6% (5.3-8.0); 160/2,239 (7.1%); 24 trusts, 121 wards. | WRRO PDF |
| 64 | p5_pressure_ulcer_hospital_acquired_share | 36.4% | yes | 67 of 184 patients with a PU on PUWA and/or Safety Thermometer had a hospital-acquired PU (36.4%); 129 (70.1%) had one present on admission. The two overlap (they sum to over 100%). | WRRO PDF |
| 65 | p5_pressure_ulcer_hospital_acquired_definition | 72 h or more | yes | "developed 72 h or more after the patient was admitted". | WRRO PDF |
| 66 | p5_pressure_ulcer_underreporting | HA 68%; POA 56% | partly | 68.0% (51/75) and 55.8% (87/156) are under-reporting **on the incident reporting system, counted by skin site**. For the Safety Thermometer (counted by patient) the figures are HA 52.2% and POA 44.2%. Name the system and the unit. | WRRO PDF |
| 67 | p5_falls_per_1000_occupied_bed_days | 6.63 (0.82-19.20; IQR 5.46-7.70) | yes | NAIF 2015: exactly so. | NAIF PDF |
| 68 | p5_falls_moderate_or_worse_per_1000_obd | 0.19 (0.01-2.00; IQR 0.11-0.21) | yes | NAIF 2015: exactly so. | NAIF PDF |
| 69 | p5_falls_harm_share (derived) | 2.9% | yes | Recomputed 0.19/6.63 = 2.87%. A ratio of mean rates, not a reported share. | NAIF PDF |
| 70 | p5_observations_missed_share **(P)** | 16% | partly | Griffiths 2018: 464,017 of 2,869,963 sets (16%) "missed", defined as **more than two-thirds of the scheduled interval past due**. Another 400,194 (14%) were "significantly late" (one-third to two-thirds past due). So 16% is not "not taken within the interval required": about 30% were more than a third of an interval late. Reword the definition to the source's. 32 wards, one acute trust (Portsmouth), 2012-15. | NIHR PDF |
| 71 | p5_observations_missed_by_acuity **(P)** | NEWS >= 6 44%; <= 3 9% | yes | "high acuity (44% missed) ... low acuity (9% missed)"; pattern on all wards, gap small on rehabilitation wards. Same "missed" definition as row 70. | NIHR PDF |
| 72 | p5_observation_interval_by_news | as listed | yes | Table 23 (Appendix 2): exactly so. | NIHR PDF |
| 73 | p5_rn_hours_mortality_hazard | 0.97 (0.94-1.00) | yes | HR 0.97 (0.94-1.0) per additional RN HPPD, first 5 days. | NIHR PDF |
| 74 | p5_low_staffing_day_mortality_hazard | RN 1.03; HCA 1.04; establishment 1.09 | yes | RN below mean 1.03 (1.01-1.04); HCA 1.04 (1.02-1.07); below establishment 1.09. | NIHR PDF |
| 75 | p5_missed_obs_staffing_irr | 0.98 (0.97-0.99) | yes | IRR 0.98 (0.97-0.99), high-acuity missed observations vs RN HPPD. | NIHR PDF |
| 76 | p5_cauti_preventable_share | 17-69% | yes | CDC page: "An estimated 17% to 69% of CAUTI may be preventable". | CDC page |
| 77 | p5_hypo_qi_bundle_effect | hypo > 50%; insulin errors 70% (80 to 20%); harm 75% (20 to 6%) | yes | Singh 2018 abstract: hypoglycaemia > 50%, insulin errors 70%, harm events 75%; text: errors 80% to 20%, harm 20% to 6%. Vascular surgery ward only. Note the source's own arithmetic: 80 to 20 is a 75% relative fall and 20 to 6 is 70%, so the paper's two percentages look swapped. | PMC6059342 |
| 78 | p5_periop_hypo_by_management_mode | 30.3 / 26.7 / 16.4% | yes | Liu 2023: 50/165 = 30.30%, 36/135 = 26.67%, 23/140 = 16.43% (postoperative < 3.9). | PMC10480020 |

## Counts

- yes: 70
- partly: 8 (rows 1, 2, 34, 35, 43, 49, 66, 70)
- no: 0
- could not open: 0 (the CDC Stacks copies of Rhee and Magill were refused, but the same articles
  were read in PMC)

All 78 rows were reached, the priority rows first.

## Corrections to make

1. Rows 1-2: NaDIA 2017's 18.4% and 7.0% are not in the JBDS guideline. For level 2, use NaDIA 2019
   chart 2.1 (7.1% in 2017, 6.8% in 2019). For level 1, find a source or drop it.
2. Row 34: Magill 2011 urinary catheter 23.6%, not 23.1%. Row 35: central catheter 2011 18.8%, not 17.8%.
3. Row 43: the facility range 0-1.44 is per 100 admissions.
4. Row 49: the 0.5% and 0.9% come from two different cohorts, so the onset day does not explain the
   spread. Fix the Manzoor link (PMID 42752912 / PMC13586897; the link given, 41362632, opens an
   unrelated paper).
5. Row 66: name the incident reporting system and that it counts skin sites; for the Safety
   Thermometer the figures are 52.2% and 44.2%.
6. Row 70: "missed" means more than two-thirds of the interval overdue. Another 14% were
   significantly late.
