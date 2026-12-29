# M9: independent check of the M2 register rows (limits on treatment, oxygen targets, usual readings)

Run 29 December 2026 by a separate agent that saw only each row of `M2-register-rows.csv`
(definition, claimed value and range, population, links) and did not read `M2-context.md`. Kim,
Rachoin, Arnold, Dalton and Boustani were read in full text through NCBI E-utilities
(`efetch db=pmc`); Walkey and Vardy, which that service gives only in part, at their PMC pages
through a page-reading tool; Schluep, Dargin, the BTS audit and Crouch as the linked PDFs; the other
nine as PubMed abstracts only (`efetch db=pubmed`). Derived arithmetic was recomputed. "Checker's
estimate" marks a figure worked out here that no source prints. No row is marked Assumed.

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p6_code_status_first_order | full 0.825, partial 0.015, DNR 0.153, comfort 0.007 | yes | Kim Table 1: 187,664 / 3,494 / 34,757 / 1,610 of 227,525. One stay per patient (the last), an overnight stay, no childbirth, an order within 6 h. The two lower sources are not like for like. Rachoin's 6.3% and 7.7% are right, but its methods keep only stays with one of 12 serious diagnoses, so "cover all stays" is not what it says (the row's note does say the population is unclear). Walkey's 9.2% (5.2-14.8) is a risk-standardised rate per hospital, 65 and over, from a discharge code with no timing; Kim's DNR share at 65 and over is 26.4% (recomputed). | PMC4882256, PMC11319862, PMC6138054 |
| 2 | p6_dnr_on_admission_by_age | 0.024 / 0.179 / 0.487 | yes | Kim Table 1: 2,582 of 105,711; 15,770 of 88,107; 16,407 of 33,707. Any limit 3.1 / 20.8 / 54.2%. Schluep's figures are right (51/349, 111/494, 150/226; none of 67 under 40), but it was a two-week survey of patients on unmonitored wards who completed a questionnaire (1,136 of 1,699), not "wards on one day", and its top band is 80 and over. | PMC4882256, Schluep PDF |
| 3 | p6_code_status_order_missing | 0.021 at 6 h (0.021-0.14) | yes | Kim: 4,843 (2.1% of the starting sample) had no order within 6 h, in a system where the order is a required part of admission. Epler: 14% of 720 had no order at all. Schluep: 8.8% not documented. The range mixes "not within 6 h" with "none in the stay" and "none when surveyed"; Kim gives only a ceiling for "none in the stay". | PMC4882256, PubMed 34967678, Schluep PDF |
| 4 | p6_prior_limit_not_reordered | 0.104 (0.036-0.104) | yes | Active order in 89.6% before the alert and 96.4% after; complements 0.104 and 0.036. One centre, hospitalised medicine patients. | PubMed 42343081 |
| 5 | p6_limit_added_during_stay | 0.085; median days 3.0 / 2.3 / 1.4 | yes | 15,932 of 187,664 = 8.49%. The abstract prints 8.5% and the results text 8.3%; the counts support 8.5%, so 0.083 is a misprint, not a range. Medians, 3.2% and 28.4% are right. Checker's estimate for 65-84, not printed: about 11.8%. | PMC4882256 |
| 6 | p6_limit_reversed_during_stay | 0.076; median 0.9 days (0.056-0.119) | yes | 3,017 of 39,861 = 7.57%; 11.9% under 65, 5.6% at 85 and over. "Reversed" is any easing of the limit (for example comfort care to DNR, 214 patients), not only a return to full code. | PMC4882256 |
| 7 | p6_rrt_calls_limit_in_place | 0.12 (US 0.099-0.135; elsewhere 0.157-0.269) | yes | All five counts are right: 9.9%, 13.5%, 15.7%, 20.3%, 26.9%; the US midpoint is 11.7%. Units are mixed: Dargin's is per activation (per patient 100 of 998, 10.0%), the rest per patient. So are definitions: DNR in Dargin, Arnold and Coventry, any limit in Jones and Dalton. Jones is seven hospitals in Australia, Canada and Sweden, not Australia alone. Arnold covers medical, oncology, cardiology and observation units only. | Dargin PDF, PMC13629844, PubMed 23376582, PubMed 21926596, PMC10692633 |
| 8 | p6_rrt_icu_transfer_by_limit | 0.165 vs 0.423; ratio 0.39 (0.21-0.39) | yes | Dargin Table 2: 19 of 115; 459 less 19 = 440 of 1,041; ratio 0.391. Coventry 2.0% vs 9.4%, ratio 0.213, per patient. On the note: the national 30% is an average that already includes DNR patients, so it is not the no-DNR rate. Checker's estimate at a 12% share: 0.32 without and 0.13 with. | Dargin PDF, PubMed 23376582 |
| 9 | p6_rrt_interventions_by_limit | 0.242 vs 0.258; 0.889 vs 0.901 | yes | As printed (P = 0.63 and 0.61). Per patient, stays over 24 h, 198 with an order. "No difference" means none was detected. | PubMed 23376582 |
| 10 | p6_rrt_call_duration_dnr_min | 50 (30-75); 60 (40-90) min | yes | As printed in Table 2, per activation; ratio 0.83. The 60 is for all 1,083 calls with no change of code status, which include most of those with a DNR order in place, so the true contrast is a little larger. | Dargin PDF |
| 11 | p6_rrt_new_dnr_share | 0.056 (0.03-0.10) | yes | 58 of 1,041 = 5.57%; 58 of 1,156 = 5.0%, as the paper prints. ICU 21 of 58 (36.2%) and death 43% are right. The 3-10% it cites is per activation of any kind, not only those without an order. It also cites a US report of 28%, which it puts down to orders written in intensive care days to weeks later. | Dargin PDF |
| 12 | p6_rrt_mortality_dnr_in_place | 0.27 (all 0.17) | yes | 27% of 100 patients with a prior DNR order; 165 of 998 overall. Per patient. A further share left with hospice care and are not counted as deaths. | Dargin PDF |
| 13 | p6_o2_target_documented | 0.22 (0.22-0.53) | yes | 43% had an order and 52% of those a goal range: 0.224, about 34 of 153 patients (checker's estimate). BTS: 52.7% of 7,741. The Devoe abstract's saturation shares (49, 55 and 1%) sum to 105%, a reason to keep confidence Low. | PubMed 33148065, BTS PDF |
| 14 | p6_o2_order_documented | 0.43 (0.43-0.575) | yes | 43% of 153 patients on oxygen. BTS 57.5% = 52.7% with a target range and 4.8% without. | PubMed 33148065, BTS PDF |
| 15 | p6_o2_target_range_mix | 0.56 / 0.35 / 0.09 | yes | As printed, of 4,083 patients with a prescribed range. | BTS PDF |
| 16 | p6_altered_calling_criteria_share | 0.06 (0.017-0.068) | partly | The counts are right: 768 of 45,912 admissions (1.7%), 26 of 430 inpatients (6.0%), 271 of 4,009 admitted patients (6.8%). But the chosen 0.06 is the share of patients in 14 wards on one day, which over-counts long stays, not a share of admissions as the row defines. The two per-admission figures are 0.017 and 0.068. The note is one-sided: Crouch's 9.5% vs 1.1% is right (1.1% is all admissions, not those without a change), but in Sprogis none of the 26 died, arrested or went to intensive care, and its authors found no link with worse outcomes. | Crouch PDF, PubMed 33712324, PubMed 35113481 |
| 17 | p6_cognitive_impairment_uncoded | 0.61 | yes | 61% of 424 patients who screened positive had not been recognised by ICD-9 code. The search took in codes for dementia, Alzheimer disease or delirium at admission, at discharge or in the year before, so 0.61 is no code in any of these; the share with none on the current stay alone would be the same or higher. | PubMed 20104623, PMC2814975 |
| 18 | p6_new_confusion_recorded_vs_delirium | 0.043 vs 0.20; 0.178, 0.991 | partly | The figures are right: 594 (4.3%) not alert, 2,802 (20%) with 4AT of 4 or more, sensitivity 17.8% (16.4-19.2), specificity 99.1% (98.9-99.3), of 13,908. But the study took only patients aged 65 and over, with a 4AT within 24 h (16,326 of 29,231 eligible); the row says emergency admissions, with no age. "Not alert" is new confusion or a V, P or U rating, not new confusion alone. | PMC9761437 |
| 19 | p6_chronic_hypoxaemia_usual_trigger_share | 0.50 (0.32); 0.18 (0.14) | yes | As printed, per observation during stability or at discharge; the lower pair is the same observations rescored with CREWS. Pedersen: the override moved 51.5% of scores in the top two bands down, with lower sensitivity; its patients had chronic respiratory disease, not necessarily chronic hypoxaemia. | PubMed 24056390, PubMed 29072311 |

## Counts

- yes: 17 (rows 1-15, 17, 19)
- partly: 2 (rows 16, 18)
- no: 0
- could not open: 0 (abstract only for rows 4, 9, 19, and for Epler, Jones, Devoe, Sprogis and
  Chinthamuneedi)

## Corrections

- **Row 16:** either define it as the share of inpatients on a given day (0.06), or keep the share of
  admissions and choose within 0.017-0.068 from Crouch and Chinthamuneedi. Add to the note that
  Sprogis found no worse outcomes.
- **Row 18:** add "aged 65 and over" to the definition and Fit, and do not apply it to younger adults.
- Minor, values unchanged:
  - Row 8: 30% is the average over all calls, so solve for the two rates rather than multiplying 30%
    by the ratio.
  - Row 2: Schluep was a two-week survey of responders, not one day.
  - Row 5: drop 0.083 from the range.
  - Row 7: say that units and definitions are mixed, and that Jones is not Australia alone.
  - Row 1: Rachoin is limited to 12 diagnoses by its methods, and Walkey is a hospital rate at 65 and
    over; neither covers "all stays".
  - Row 6: "reversed" means any easing.
  - Row 17: the codes searched include the year before the stay.
