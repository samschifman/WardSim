# M9: independent check of the M3 register rows (scarcity)

Run 29 December 2026 by a separate agent that saw only each row of `M3-register-rows.csv`
(definition, claimed value and range, population, links) and did not read `M3-scarcity.md`. PMC
articles were read in full through NCBI E-utilities (`efetch db=pmc`); the two Westbrook/Johnson
PubMed links as abstracts (`efetch db=pubmed`), which is all those rows cite; the MJA page and the
two PDFs (Moss, Needleman) directly. Derived arithmetic was recomputed. No row is marked Assumed.

**Counts: 14 rows; yes 13, partly 0, no 0, could not open 1.**

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p6_rrt_dedicated_nurse_share | 0.17 (0.17-0.43; all 0.23) | yes | Dedicated nurse in 7 of 31 hospitals (23%); community 17%, academic 43%; intensive care or emergency nurse on 94% of teams; mean 295 beds; 71% community. Note: the sample is members of one southeastern state's team collaborative (58% responded), so "US hospitals" in the definition is wider than the source; the row's fit column says one state. The academic figure is 3 of only 7 hospitals. | PMC4445360 |
| 2 | p6_rrt_calls_per_bed_year | 0.85 (0.44-1.18) | yes | Table 4, calls per bed: 0-150 beds 0.44, 151-500 beds 1.18, 501 or more 1.10; community 0.85, academic 1.03. 17 hospitals gave calls for the year before the survey. Recomputed for 200 beds: 0.85 x 200 / 52 = 3.3 and 1.18 x 200 / 52 = 4.5 a week. | PMC4445360 |
| 3 | p6_rrt_member_disruption_per_attendance | 0.21 (0.16-0.24) | yes | 378 incidents, 213.7 per 1,000 attendances (194.8-233.5); medical staff 243.0, nursing staff 156.8; 99.5% minimum severity; no adverse events; 332 calls, mean 8 staff. Recomputed: 378/1,769 responses = 0.2137 (1,769/2,663 = 66.4%). Note: it is a rate of incidents, not strictly a probability; the source does not say whether one attendance could yield more than one. | MJA |
| 4 | p6_ward_neighbour_event_or | 1.18 (1.07-1.31); >1 event 1.53 (1.03-2.18) | yes | As claimed, fully adjusted; absolute rise 0.6 per 1,000 six-hour blocks; 83,723 admissions, 13 medical-surgical wards, about 20 beds, 4:1. Exposure is arrest, intensive care transfer or death. Diverted attention is offered as a possible explanation. | PMC5697719 |
| 5 | p6_ward_rn_hours_per_patient_day | 5.8 (5.0-6.0) | yes | Staggs table 1: medical-surgical 5.8 (2,567 units), medical 5.8, surgical 6.0; 2011. Lake table 2: medical-surgical 5.04 (SD 1.68); 2004. Lake says these hospitals have significantly more RN staffing than US general hospitals. Recomputed 24/5.8 = 4.1. Notes: the hours are all productive hours of nurses who spend over half their shift in direct care, not only the hours of care itself; the "5.4-5.9 nurses report" in the notes has no link in this row and was not checked. | PMC3914564, PMC2974438 |
| 6 | p6_ward_other_nursing_hours_per_patient_day | 2.8 (2.8-3.0) | yes | Staggs: non-RN 2.8 for medical-surgical units. Lake: LPN 0.65 + nursing assistant 2.39 = 3.04. | PMC3914564, PMC2974438 |
| 7 | p6_ward_short_shift_share | 0.14 (0.14-0.21) | yes | Needleman: 14.0% of general-unit shifts 8 hours or more below target; one US tertiary centre with high average staffing. Rochefort: 20.9% of medical-surgical unit-shifts (33,526/160,071) at least 8 hours below the unit's own average for that shift, given census. | nmlegis.gov PDF, PMC7641184 |
| 8 | p6_ward_short_shift_by_time | day 0.282; evening 0.222; night 0.123 | yes | Table 3, medical or surgical units: day 15,134/53,570 = 28.2%, evening 11,862/53,475 = 22.2%, night 6,530/53,026 = 12.3%. Needleman: general units more often short on days and evenings. | PMC7641184, nmlegis.gov PDF |
| 9 | p6_page_callback_time_min | median 3; IQR 1-8 | yes | 402 pages, two hospitals: median 3 (1-8); house staff 2 (1-5); attendings 5 (2-15); indirect paging (answering service or the doctor's office) 9 (3-29). Time runs from the first page to the answer to the last. Intensive care only. Baratta 2023 (opened, PMC10589827): median 2.4 (IQR 0.65-15) for conversations with a response, all roles, inpatient and outpatient. | interruptions.net PDF, PMC10589827 |
| 10 | p6_page_late_share_15min | 0.17 (0.06-0.31) | yes | Table 3: house staff 14/224 = 6%, attendings 56/178 = 31%; recomputed 70/402 = 17.4%. One page never answered (425 attempts less 22 with the doctor already present = 403). Doctors were paged repeatedly until they answered, as the row says. | interruptions.net PDF |
| 11 | p6_page_wrong_doctor_share | 0.14 (0.13-0.15) | **could not open** | The JAMA Network page refused automated access (403), and PubMed (19506178) holds no abstract. Second-hand only: a search extract gives 1,409 of 10,190 pages, 14% (13-15%), and 47% of 213 reviewed pages emergency (15%) or urgent (32%); a HealthDay report (opened) gives 14% sent while the doctor was off duty and out of the hospital, two Toronto hospitals, two months of early 2008. Recomputed 1,409/10,190 = 13.8%. Nothing found against the row. | none of the row's links |
| 12 | p6_interruptions_per_hour_ward_nurse | 2 (2-5) | yes | 374 interruptions in 191.3 h, 57 nurses, two wards; recomputed 1.96 an hour; 27.3% during medication tasks. Notes: observed on weekdays 07:00-19:00 only, which the row does not say; the top of the range (5) is not from this source but from the register's intensive care row. | PMC3238335 |
| 13 | p6_interruption_medication_error_rr | 1.127 | yes | Abstract: each interruption associated with 12.7% more clinical errors; 25.3% of administrations with an error at none, 38.9% at three; major error 2.3% at none, 4.7% at four; 4,271 administrations, 98 nurses, six wards, two Sydney hospitals, 2006-08. | PubMed 20421552 |
| 14 | p6_interruption_duration_min | 2.5 (mean) | yes | Abstract: 56 medication events, 101 interruptions, nurses stopped to address the interruption, mean 2.5 minutes. As the row says, it is not clear whether that is per interruption or per event; at 1.79 interruptions an event, a per-event reading would be about 1.4 minutes each. | PubMed 28544351 |

## Corrections needed

- **Row 11**: lower the confidence one step (it is already Low) or have a person open the paper; the
  value itself need not change.

Optional wording, no value changes:

- Row 1: "hospitals in one US state's collaborative" in place of "US hospitals".
- Row 3: form "rate per attendance" in place of "probability".
- Row 5: give a source for "5.4-5.9 nurses report", or drop it.
- Row 12: add "weekdays, 07:00-19:00", and say that the 5 is the intensive care figure.
