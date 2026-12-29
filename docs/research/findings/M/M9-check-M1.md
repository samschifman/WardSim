# M9: independent check of the M1 register rows (concern, judgement and handover)

Run 29 December 2026 by a separate agent that saw only each row of `M1-register-rows.csv`
(definition, claimed value and range, population, links) and did not read `M1-concern.md`. The seven
PMC articles were read in full text through NCBI E-utilities (`efetch db=pmc`), and Douw 2016, Douw
2018 and Venkatesh 2015 as PubMed abstracts (`efetch db=pubmed`); the full text of Venkatesh at the
journal returned 403. Derived arithmetic was recomputed. "Checker's estimate" marks a figure worked
out here that no source prints.

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p6_concern_shift_rate_other | 0.05 (0.02-0.06) | partly | Romero-Brufau: worry 2 or more at the start of 613 + 70 + 12 = 695 shifts, of 30,586 with a score (2.3%); 1,141 of 31,159 shifts had one or more rises (3.7%; the paper prints 3.6%). Sum 5.9%, an upper bound as a shift can be in both, so the share for all patients is 3.7-5.9%. No source prints 0.05, and none leaves out patients with an event. Checker's estimate: taking out about 380 worried pre-event shifts (169 events, 3 shifts each, 0.75 worried) leaves at most 1,456 of 30,652 = 4.8%, so 0.05 is at or just above the ceiling for the population defined. Douw 2018: 605 of 18,727 normal-vital-sign measurements = 3.2% (prints 3%); three surgical wards of one Dutch hospital, which the Fit column omits. | PMC6994008, PubMed 29870923 |
| 2 | p6_concern_shift_rate_pre_event | 0.75 (0.60-0.90) | partly | AUROCs are right: Douw 2016 0.81 for worry (unplanned ICU or high-dependency admission, or unexpected death); Romero-Brufau 0.920 with three levels (ICU transfer only; 0.964 with five). Both derivations recompute: a yes/no worry at 0.81 needs sensitivity of at least 0.62 (about 0.65 at 97% specificity); 0.920 gives about 0.86-0.90 by the trapezoid. But Romero-Brufau's sensitivity is per event: the chance of any alert in the 24 h before, which spans about three shifts. The row uses it per shift. Checker's estimate: 0.88 per event is about 0.51 per shift if shifts were independent, and nearer 0.88 only if worry persists. Used per shift, 0.75 would give 0.98 per event. The Douw abstract does not say how scores were linked to events. | PubMed 27222458, PMC6994008 |
| 3 | p6_concern_onset_in_shift_share | 0.67 (0.60-0.70) | partly | The counts are right: 1,430 rises during shifts, 695 shifts starting at 2 or more; 1,430/2,125 = 0.673; by shift 1,141/1,836 = 0.621. They are not episodes: the 1,430 are rises to 2, 3 or 4, so may include one worry climbing, and a worry present at the start may be carried over from the shift before and counted again. The two errors pull in opposite directions; the paper gives no count of episodes. | PMC6994008 |
| 4 | p6_concern_confirmed_share | 0.77 (0.68-0.79) | yes | 380 of 492 (77%) confirmed by at least two of three reviewers; 68% for nurses under one year, 79% for others (P = 0.04). Events reviewed as the row defines them. | PMC6994008 |
| 5 | p6_concern_icu_24h | 0.15%; 2.6%; 5.8% | yes | As printed, with likelihood ratios 17.8 (15.2-20.9) and 40.4 (27.1-60.1). Both notes hold: 76 transfers over 3,551 stays of mean 5.38 days is 0.40% per patient-day (0.73% over 31,159 shifts), not 0.15%; the Discussion gives 40.4 to a score of 3 or more, where the Results give it to 4. | PMC6994008 |
| 6 | p6_concern_normal_vitals_call_share | 0.10 (0.08-0.13) | yes | 62 calls from 605 worries with normal vital signs (10.2%); more than half led to necessary interventions. Interval recomputed: 0.078-0.127. Romero-Brufau: provider called in 93% of rises to 2 (97% to 3, 98% to 4); vital signs are not reported there. | PubMed 29870923, PMC6994008 |
| 7 | p6_concern_category_mix | counts of 18 studies | yes | Table 5 totals match all ten. "Temperature" is rigors in the text. Studies: Australia 8, US 5, UK 4, Brazil 1; five of the 13 nurse studies also covered physicians or other staff. | PMC4461986 |
| 8 | p6_concern_written_share | ASSUMPTION 0.5 (0.3-0.8) | yes (basis fair) | Collins: at least one comment for 71 of 145 (49%) general medical/surgical floor patients in the 48 h before arrest, September 2008 to December 2009, one large urban US teaching hospital. The row's caveat is right: comments were any attached to vital-sign flowsheet values, mostly oxygen saturation, blood pressure and glucose. It is also per patient over 48 h, not per concern, and free-text notes were not counted. | PMC3288795 |
| 9 | p6_concern_lead_hours | ASSUMPTION: within the run-up; 0-24 h | partly (basis) | The Rossetti note is right: 42 h is the gap between a high CONCERN score 48 h before and a high MEWS or NEWS score 6 h before at comparable likelihood of an event. One search found no published lead in hours either. Two faults in the basis: `p5_prodrome_duration_hours` runs to about 48 h (median 12, 5th-95th percentile 3-48), so the 0-24 h range does not match it; and that run-up starts at the first abnormal vital sign, so concern could never come before one, whereas Douw 2015 reports seven studies in which worry came before vital signs worsened. | PMC8200261, PMC4461986 |
| 10 | p6_doctor_judgement_24h | 0.70; 5.9% (0.62-0.87; 5.9-8.2%) | yes | Arnold: AUROC 0.70 (0.62-0.79); 13 of 222 high-risk ratings (5.9%); interns only, general medicine, one US centre; 35 events (27 team calls, 8 ICU transfers, no arrests). Edelson: 0.82 (0.77-0.87); rating 5 or more, 46 of 561 patient-days = 8.2%; arrest or unplanned ICU transfer, no team calls; its raters include midlevel providers. By grade 0.69 (residents) to 0.85 (attendings). | PMC6797436, PMC3494297 |
| 11 | p6_signout_condition_missing | 0.33; 0.505 | yes | Table 3: current condition in 200 of 299 (66.9%) oral or written, 249 of 503 (49.5%) oral; complements 99/299 = 0.331 and 254/503 = 0.505. The abstract uses slightly different denominators for other figures (298, 306). "Condition" is any statement on symptoms, signs, results or stability. On the note: `m2_handover_item_omitted` is per item held only by the outgoing clinician and not in the record; this is per patient and covers the written sheet, so it is not a like-for-like replacement. | PMC2722040 |
| 12 | p6_signout_second_loss | 0.22 (0.16-0.28) | yes | Important information omitted or mischaracterised in 46 of 211 second sign-outs (22%). Interval recomputed: 0.162-0.274, so the upper end rounds to 0.27. | PMC2722040 |
| 13 | p6_handover_abnormal_vital_omitted | 0.74; 0.56 | partly | Hypoxia: 116 of 156 (74%), as claimed. Hypotension: the abstract prints 66 of 117 "(42%)"; 66/117 is 56%, as the row says. The count looks right and the percentage wrong: 66/156 is 42%, and 166 handoffs had an omission, which 116 + 66 = 182 allows (16 with both) but 42% of 117 (49, giving at most 165) does not. So 0.56 is the better reading, but it is not what the source prints. Emergency department shift rounds at one hospital, not wards. | PubMed 25805116; journal full text 403 |

## Counts

- yes: 8 (rows 4, 5, 6, 7, 8, 10, 11, 12)
- partly: 5 (rows 1, 2, 3, 9, 13)
- no: 0
- could not open: 0 (row 13's full text could not be opened; its abstract was)

## Corrections

- **Row 2:** the sensitivities are per event over 24 h, not per shift. Relabel the row as the chance
  of any concern in the 24 h before the event, or lower the per-shift value (about 0.5 if shifts are
  independent, higher if worry persists).
- **Row 1:** 0.05 is at the ceiling once pre-event shifts are taken out. Use about 0.045 with range
  0.025-0.05, or call 0.05 an upper value. Add the Dutch surgical wards to Fit.
- **Row 3:** define it as rises during a shift against shifts that start worried, not episodes; for a
  chance per shift use 0.62.
- **Row 9:** make the range agree with the run-up it is drawn from (to 48 h), and let concern begin
  before the first abnormal vital sign.
- **Row 13:** keep 0.56 and say that the source prints 42%; the emergency department is not a ward.
- Minor: row 12's upper end is 0.27; row 11 should not be offered as a direct replacement for
  `m2_handover_item_omitted`.
