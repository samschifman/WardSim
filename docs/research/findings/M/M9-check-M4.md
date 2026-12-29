# M9: independent check of the M4 register rows (what holds a discharge)

Run 29 December 2026 by a separate agent that saw only each row of `M4-register-rows.csv`
(definition, claimed value and range, population, links) and did not read `M4-holds.md`. PMC articles
were read through NCBI E-utilities (`efetch db=pmc`), which gives the full text for Lucas, Soudah,
Holtz, Patel, Bruce (telenursing), Meguerditchian and Arafeh, and all of the Vocke conference
abstract, but **only the abstract** for Carey (PMC1490052), Roberts (PMC6105065) and Trivedi
(PMC10028544); their pages at PMC showed a CAPTCHA and were left. Alchaer and Jones were read as
PubMed abstracts (`efetch db=pubmed`). The three PDFs (Srivastava, Zoucha, OIG) and the SHM and AJMC
pages were opened. The TennCare PDF returned 403. Derived arithmetic was recomputed. "Checker's
estimate" marks a figure or reading worked out here that no source prints. No row is marked Assumed.

| # | Row | Claimed value | Verdict | What the source says | Link opened |
|---|-----|---------------|---------|----------------------|-------------|
| 1 | p6_hold_days_mean_by_destination | facility 4.4 d; home care 3.0; home 3.2; all 3.6 (2.1-4.9) | yes | Lucas table 3, year before the pandemic, total avoidable days over stays with at least one: 68,095/15,651 = 4.35; 18,596/6,143 = 3.03; 74,887/23,350 = 3.21; 161,578/45,144 = 3.58. The denominator is stays held, as defined (all stays: 0.64 d). Days are whole days set by utilisation reviewers, some filled in between reviews, and only in the last acute medicine stay. Alchaer: 1,091 of 17,886 delayed, mean 4.9 d after readiness. Srivastava: 82 days over 39 patients = 2.1 d. | PMC12699839, PubMed 41099388, mdedge PDF |
| 2 | p6_hold_cause_mix | insurance 31.5%; post-acute rehabilitation 15.4%; patient or family 9.4%; transport 6.2%; physical therapy 5.4%; other 11.0%; not itemised 21.1% | partly (range source) | The chosen values are right: shares of 1,857 recorded delays, February 2024 to January 2025 (31.45, 15.35, 9.42, 6.24, 5.44, 10.99; remainder 21.11). The second set is right too (20.73, 25.89, 0.97, 12.14% of 931), but it is after the intervention, not a plain repeat. Checker's estimate: 931 in 4 months is 233 a month against 155 before, so the "50% fall" compares 4 months with 12, and the later mix may reflect fuller recording. The Carey counts could not be confirmed: only its abstract opened. It supports 373 days, procedures (54% of medical delays), tests (21%) and reading a test (10%). It does not fit 180 nursing-facility days: it says 63% of days were nonmedical and 84% of those were for a nursing-facility bed, which is about 197 days. | shmabstracts.org, PMC1490052 (abstract) |
| 3 | p6_hold_duration_h | median 26.5 h, sigma 1.24 (mean 57.3 h) | yes | Median 26.50 and mean 57.30 h before; 5.86 and 30.08 h after. Sigma = sqrt(2 ln(57.3/26.5)) = 1.242. By cause: insurance mean 56.25 h, physical therapy mean 80.28 h, patient or family median 27.30 h, all as claimed. The low ends of the range are after the intervention. The abstract does not define a delay, when its clock starts, or whether one stay can have several; the lognormal shape is assumed, as only two points are published. | shmabstracts.org |
| 4 | p6_facility_wait_days | median 2.5 d, sigma 1.2 (quartiles 1 and 5, mean 4.8) | yes | Mean 4.8, median 2.5, quartiles 1-5, range 0-80 d; 480 of 1,226 patient-days; 100 consecutive admissions (50 nursing, 37 rehabilitation, 10 hospice, 3 other). Sigma from the quartiles 1.193, mean 5.14, as noted. A lognormal gives no zeros, though the source has some. The note's weekend figures (8.3 against 4.1 d) are not in the abstract: **could not open** the full text. | PMC6105065 (abstract) |
| 5 | p6_order_to_departure_spread | median 134 min, sigma 0.70 | yes | 746, 612 and 349 of 1,707 patients: 43.7, 35.9 and 20.4%. Refitted through the two cut points: median 134.2 min, sigma 0.703. Two points fix two parameters, so the fit is exact and the shape untested. Elapsed time from the order being written to leaving the hospital; major colorectal surgery, January 2007 to May 2014. | ajmc.com |
| 6 | p6_ride_arrival_min | family 120-129 min; booked car or ambulance 122-156 min | partly | The numbers are right: arriving family averaged 120 and 129 min on the two units, medicars and ambulances 122 and 156. But the abstract does not say they run from the order to the ride's arrival. The measure it defines is order to the patient leaving the room, and it sets these four figures against the 90-min goal for that measure. Checker's reading: they are more likely the whole order-to-exit time of discharges waiting on that kind of ride; the average for all discharges by untrained nurses was 127 min. TennCare PDF: could not open (403); a search engine's extract of it gave 3 h urban and 4 h rural from the request, as claimed. | PubMed 35617531; tn.gov 403 |
| 7 | p6_discharge_prescription_ready_min | 76 and 80 min (30 and 40 with a pharmacist) | yes | Table 4 medians: confirmation to reconciliation completed by the doctor 76 against 30; to prescriptions received by the pharmacist 80 against 40; to leaving the ward 226 against 143. Elapsed time. "Ready" is prescriptions received, not medicines dispensed: the medicines record was finished at 114 min (71). Steps finished on another date were left out, so the long tail is missing. Cardiology and general medicine. | PMC13369220 |
| 8 | p6_bedside_medicines_turnaround_h | 4.9 h (SD 2.6); 3.5 h (SD 1.8) after | yes | As printed, from electronic signature to bedside delivery, or from opening time if the pharmacy was closed. Patients who asked for delivery; general paediatric unit, weekday discharges only. Elapsed time. | PMC7297402 |
| 9 | p6_therapy_assessment_wait_h | 26 h (1.1 d); 32 h on Mondays (1.34 d) | partly | The figures and conversion are right (26.4 and 32.2 h), but Patel gives them as the turnaround of the "physical therapy" service and does not say the assessment is the end point. The row's note is wrong on one point: the methods do define turnaround, as the time from request until completion. Mean or median is not said. Vocke does match the definition: average from order to completed physical or occupational therapy evaluation, 43.6 then 35.1 h, on a burn unit. | PMC8234441, PMC10185168 |
| 10 | p6_same_day_barrier_mix | 24, 24, 18, 12, 10, 8, 3, 2, 15% | yes | Table 3, all services, morning, N = 1,181; every figure matches, and so do all nine at noon (N = 693). Shares of possible discharges, more than one barrier allowed. General medicine teams at five hospitals, weekdays; 891 of the 1,181 on teaching services, where social work was 27% against 13% on the others. | mdedge PDF |
| 11 | p6_nurse_time_per_discharge_min | median 22.5 min at the bedside (15.5-30.0) | partly | The figures are right, but they are all the time nurses spent with the patient on the day of discharge, observed from 7 am until leaving, not time on the discharge task. Patients were 33 chosen because they were marked for discharge before noon, so it is a morning, not a "whole discharge day". It leaves out work away from the bedside. No lognormal is given; the quartiles imply sigma 0.49. Telenursing: 45 min for a bedside nurse's "discharge and admission processes", from the hospital's own time study, and 14 min 51 s (SD 8 min 10 s) for a remote nurse's discharge, as claimed. | PMC10028544 (abstract), PMC11027046 |
| 12 | p6_discharge_reconciliation_work_min | medicine 19.4 (11.7); geriatrics 29.0 (23.8); surgery 9.9 (18.2) | yes | As printed; 21, 21 and 20 reconciliations. Work, not elapsed time: minutes observed, added over everyone involved, including pharmacists, so not all of it is a doctor's. Only patients going home who had prescriptions before admission. Writing the prescription: 5.5, 7.1 and 3.4 min. | PMC3842651 |
| 13 | p6_equipment_need | 16%; 134 min | yes | About 16% of patients needed special equipment, adding 134 min on average. The base is 38 shadowed discharges, so about 6 patients. The families buy the equipment. Elsewhere the paper says about 20% needed special equipment or supplies. The row's own label, a weak stand-in, is fair. | PMC6035855 |
| 14 | p6_snf_authorisation_denied_share | 12% (0.4-23% by insurer) | yes | 19 Medicare Advantage organisations, June 2024, denied 12% of requests for skilled nursing admission; 0.4 to 23% by organisation; 18% of denials appealed and 95% of those overturned. The share is of requests, not of stays or patients. Requests for people already living in a nursing home were denied 40% of the time, all others 11%. | oig.hhs.gov PDF |

## Counts

- yes: 10 (rows 1, 3, 4, 5, 7, 8, 10, 12, 13, 14)
- partly: 4 (rows 2, 6, 9, 11)
- no: 0
- could not open: 0 whole rows. Parts not opened: Carey's and Roberts's full text (rows 2, 4), and
  the TennCare PDF (row 6)

## Corrections

- **Row 2:** keep the chosen values. Recheck Carey's 180 nursing-facility days against the abstract's
  63% and 84% (about 197 days), or cite only the abstract's shares. Label the second period "after an
  intervention".
- **Row 6:** redefine as order to leaving, for discharges waiting on that kind of ride, or say plainly
  that the end point is not stated. Do not use it as the ride's own arrival time without that caveat.
- **Row 9:** say "physical therapy turnaround, request to completion"; strike the note that the source
  does not define its start. The assessment as end point rests on Vocke alone.
- **Row 11:** redefine as all nurse time at the bedside on the morning of a before-noon discharge; it
  is not the time one discharge takes. If a lognormal is needed, sigma is 0.49 (derived).
- Minor: row 4's weekend figures are unconfirmed; row 7's second figure is prescriptions received by
  the pharmacist; row 12 includes pharmacists' time; row 13 rests on about 6 patients.
