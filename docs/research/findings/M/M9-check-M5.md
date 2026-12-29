# M9: independent check of the M5 register rows (ready to leave, and returns)

Run 29 December 2026 by a separate agent that saw only each row of `M5-register-rows.csv`
(definition, claimed value and range, population, links) and did not read
`M5-ready-and-returns.md`. How each source was read:

- Ten of the twelve PMC articles in the rows: full text through NCBI E-utilities (`efetch db=pmc`).
- Nguyen 2017 and Robinson 2019: E-utilities gives only the abstract, so the body and tables were read
  through a page-reading tool that reports a page's contents; the figures it gave agree with the
  abstracts and recompute.
- The eight PubMed links: abstracts only. Full texts were not opened.
- HCUP SB 230 and SB 304, and the Zoucha 2018 PDF: read in full or searched directly.

Derived arithmetic was recomputed. "Checker's estimate" marks a figure worked out here that no source
prints.

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p6_fit_to_leave_limits | >=37.8; >=100; >24; <=90; <90% | yes | Nguyen and Sharma use exactly these, on the most abnormal value in 24 h (Nguyen's table heads pulse as >100, its text >=100). Halm: >37.8, >100, >24, <90, <90%, plus not able to keep up oral intake, and abnormal mental status. Metlay: the same seven items, no cut-offs. Side points: breathing rate and saturation are strictly beyond the limit, so "at or beyond" in the definition is wrong for those two; no linked source gives a 12 h window; eating and mental state are in Metlay as well as Halm; Sharma is Australian, so Fit is not only US. | PMC5215152, PMC12347774, PMC6812437, PubMed 12038946 |
| 2 | p6_unstable_at_discharge_share | 81.3; 16.1; 2.3; 0.3% | yes | 5,271, 760 and 96 of 32,835; none = 26,708 (81.3%); 96/32,835 = 0.29%, printed 0.4%. Any: 18.7%; Halm 19.1%, Sharma 20.4%, Robinson 13%. Halm and Sharma are pneumonia only. Robinson uses breathing rate >=24 and saturation <=90%, on signs "at discharge", and had no patient with 3+. | PMC5215152, PMC12347774, PMC6886897, PubMed 12038946 |
| 3 | p6_unstable_sign_mix | 10.4; 4.0; 3.2; 2.5; 1.5% | yes | Table 2: 3,410, 1,299, 1,050, 825 and 504 of 32,835. Per patient, of the whole cohort (not of unstable patients). Tachycardia is commonest in Sharma (10.7%) and Robinson (9%). | PMC5215152, PMC12347774, PMC6886897 |
| 4 | p6_unstable_30d_death_or_readmission | 12.8; 16.9; 21.2; 26.0% | yes | As printed, crude, non-elective readmission or death; adjusted odds ratios as in Range. Halm 10.5, 13.7, 46.2%; Sharma 19.8% none, 30.5% any. Sharma is Australian pneumonia patients. | PMC5215152, PMC12347774, PubMed 12038946 |
| 5 | p6_unstable_30d_death_or | 2.1; 3.3; 3.9 | yes | As printed, with the intervals in Range. Odds, not risks; overall death 535 of 32,835 (1.6%), so the two are close. Sharma 3.70 (2.73-5.00). Capelastegui is a hazard ratio of 5.8 (2.5-13.1) on different signs (temperature >37.5 C as the major one, diastolic <60 counted, no pulse). Both notes on hospice and palliative patients hold. | PMC5215152, PMC12347774, PubMed 18490403 |
| 6 | p6_unstable_30d_readmission_or | 1.2; 1.4; 1.4 | yes | As printed, with the intervals in Range. Sharma 1.16 (0.93-1.44). Robinson: C 0.52, any unstable sign not significant (P = 0.759 adjusted); it prints no odds ratio. | PMC5215152, PMC12347774, PMC6886897 |
| 7 | p6_unstable_7d_return_or | ASSUMPTION: 1.2; 1.4; 1.4 (1.0-2.0) | partly (basis) | The 30-day odds are quoted correctly, but the basis is not: the note that no study of ward patients gives a 7-day outcome by stability is wrong. (a) Saleh 2020, the same six Texas hospitals, 32,922 stays: adjusted odds of 7-day readmission 1.32 (1.17-1.50) per unstable sign, against 1.25 (1.15-1.36) for 30 days in the same model; at least one unstable sign in 25.5% of 7-day and 22.6% of 8-to-30-day readmissions. (b) Pittappilly 2019, 29,322 medical-floor stays, three US community hospitals, last signs on the day of discharge: concludes that instability goes with more 7-day readmission; pulse >100 with breathing rate >20, 14.1%, odds ratio 1.87 (1.19-2.95). Its abstract gives 8.5% for one sign, 11.3% for two and 0% for three or more, but no figure for none. Checker's estimate from (a), if each sign multiplies the odds: 1: 1.32; 2: 1.74; 3+: 2.30. Both are readmission only, not emergency visits. | PMC5215152; found by search: PMC7493907, PubMed 30649561 |
| 8 | p6_readmission_7d | 5.0; 7.4; 6.1; 6.7; 6.1; 6.9; 6.5 | yes | Table 1, all seven right, per 100 index stays, planned and unplanned. The Range is not a spread for "all payers": it is private insurance 3.3 to Medicare 6.1. Pneumonia is not listed (aspiration pneumonitis is, 7.1). 36.1% of 30-day readmissions within 7 days; Graham 301 of 822 = 36.6%, unplanned only. SB 304 does say 13.9 throughout 2016-2020, but the row gives no link to it. | HCUP SB 230, SB 304, PMC6247894 |
| 9 | p6_ed_return_visit | 97.5; about 34 | yes | 97.5 treat-and-release visits per 1,000 discharges in 30 days; 35.3% in the first seven days; 97.5 x 0.353 = 34.4. Condition figures and the 22.4-282.5 range are right. The unit is visits, with repeats counted: only 7.5% of discharges had one or more. Do not use 97.5 per 1,000 as a chance per patient. | PMC3598620 |
| 10 | p6_readmission_time_cdf | 0.15; 0.36; 0.63; 1 | yes | Recomputed from Dharmarajan's counts over 652,539 readmissions: 0.150, 0.337, 0.626. Day 7 at 0.36 is HCUP's all-stay figure (0.361), so the curve joins two populations; within Medicare alone day 7 is 0.34. Day 7 by condition 0.305-0.436. Risk highest on day 3 (heart failure) and day 2 (heart attack, pneumonia); medians 12, 10 and 12 days. | PMC3688083, HCUP SB 230, PMC4353309 |
| 11 | p6_too_soon_readmission_share | 0.08 (0.04-0.16) | partly | The arithmetic is right: 52 + 29 = 81 of 1,000 (8.1%); Graham 49 + 19 = 68 of 822 (8.3%). But "due to" is too strong. Reviewers ticked discharge too soon as one of many contributing factors, several allowed per readmission and whether or not it was preventable; 29 of the 81 were judged not preventable. The Range is not uncertainty in the whole: 0.04 and 0.16 are the shares among late and early readmissions. The 95% interval on 81 of 1,000 is 0.066-0.100. | PMC6900926, PMC6247894 |
| 12 | p6_too_soon_return_within_7d | 0.72 (0.55-0.80) | yes | 16.3% of 301 = 49; 3.7% of 521 = 19; 49/68 = 0.721. Days 0-7; reviewers not blinded to timing. Same "contributing factor" wording as row 11. The 95% interval is 0.60-0.81, so the Range leans low, which is fair given the unblinded reviewers. | PMC6247894 |
| 13 | p6_ready_no_order_share | 08:00 83%; 12:00 30%; 15:00 12% | partly | The shares are right: 261 of 314, 181 of 608, 55 of 461; teaching 84/35/14, other 80/18/5. The times are not: the surveys' median times were 08:30 (07:51-09:12), 11:45 (11:30-12:17) and 15:20 (15:00-16:06). The afternoon survey took no new patients, so 12% is of those already named by noon. "Definite" means ready, or with only minor barriers. Order and departure times in the note are right. | Zoucha 2018 PDF |
| 14 | p6_ready_could_have_gone_day_before | 0.14 (0.10-0.18) | yes | 44 of 314 (14.0%); interval recomputed 0.106-0.183. Of the 44, 15 did not want to leave, 10 were too late in the day and 9 had no ride. | Zoucha 2018 PDF |
| 15 | p6_possible_discharge_goes_today | 0.48; 0.91 | yes | 594 of 1,237 definite by the third survey (median 15:20); 863 of 949 left that day. Both are of patients so named at any of the surveys, not only the morning's. | Zoucha 2018 PDF |
| 16 | p6_avoidable_day_share | 17.9; 12.8; 17.4; 44.3%; 0.64 days | yes | Table 3, year before the pandemic: 45,144 of 252,785 stays, and the three destinations as claimed. By year 17.4-19.1% overall, but facility rose to 52.3% and the mean to 1.05 days by the third pandemic year. Counts only days in the final acute medicine stay; patients with COVID-19 excluded. | PMC12699839 |
| 17 | p6_hold_reason_recorded_share | 0.02 (0.017-0.24) | yes | 1.7% before; above 10% through the project; peak 24% in October 2025, two years on. 26-bed medicine unit. Abstract only. 0.02 stands for a ward that makes no effort to record reasons. | PubMed 42554249 |
| 18 | p6_expected_date_first_day_right | 0.227 | yes | 890 of 3,917; any entry in the first 24 h equal to the actual date. Stays with no entry in 24 h were left out, so it is of stays with an entry, not of all stays (3,917 of 8,628 encounters were eligible). | PMC10175905 |
| 19 | p6_expected_date_error_slope | 0.67 (0.66-0.67) | yes | As printed, adjusted; 304,802 entries from 68,587 stays, medical and surgical. The paper does not say whether the difference is signed or absolute. Entries of "7+ days" and over 14 days ahead were left out, and "2-3" and "4-7 days" were recoded as 2.5 and 5.5, so the slope holds only near discharge. | PMC8696264 |
| 20 | p6_morning_discharge_effect | 1.000; 0.999 | yes | Adjusted rate ratios, with the intervals claimed; 189,781 admissions, seven hospitals. Single centres: Rajkomar longer stay (1.043), Rachoin longer for medical (1.26) and shorter for surgical patients (0.78), Wertheimer observed-to-expected stay 1.06 to 0.96. Abstracts only. | PubMed 34129483, 26717556, 32835466, 24446232 |
| 21 | p6_doctor_time_per_discharge | 69.2 min, SD 41.2; 3.7 h | yes | As printed; 32 discharges by 11 residents and 2 medical students, so not all doctors. Interruptions 5.5, documents 32.8, other staff 10.8, follow-up 6.5 are right; talking with the patient (13.5) is left out of the note. Abstract only. | PubMed 28349373 |

## Counts

- yes: 18 (rows 1-6, 8-10, 12, 14-21)
- partly: 3 (rows 7, 11, 13)
- no: 0
- could not open: 0 (the eight PubMed links were read as abstracts)

## Corrections

- **Row 7:** replace the assumption. Use Saleh 2020 (https://pmc.ncbi.nlm.nih.gov/articles/PMC7493907/),
  1.32 (1.17-1.50) per unstable sign: about 1.3, 1.7 and 2.3 for 1, 2 and 3+ (powers of 1.32, derived;
  the 3+ figure is an extrapolation). Range for 3+ up to about 3.4 (1.50 cubed). Delete the note that
  no study exists, cite Pittappilly 2019 (https://pubmed.ncbi.nlm.nih.gov/30649561/) as support, and
  limit the definition to readmission, or say that emergency visits are assumed to follow it.
- **Row 11:** define it as the share of readmissions with discharge too soon as a contributing factor;
  use a range of 0.066-0.10 for the whole, and give 0.16 and 0.04 as the early and late shares.
- **Row 13:** label the times 08:30, 11:45 and 15:20, and say that the last is of patients named by noon.
- Minor: row 1, say "beyond" for breathing rate and saturation, drop or source the 12 h window, and
  credit Metlay for eating and mental state; rows 1 and 4-6, add Australian pneumonia patients
  (Sharma) to Fit; row 8, call the range "by payer, private to Medicare" and link SB 304; row 9, say
  visits, not patients (7.5% of discharges have one or more in 30 days).
