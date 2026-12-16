Measured from day 7 to day 28.0.

| Measure | This run | Register row | What the row says |
|---|---|---|---|
| ED arrivals a day | 109.2 | — |  |
| ED arrival to first seen, median | 27 min | — |  |
| ED length of stay, sent home, median | 136 min | `ed_los_discharged` | lognormal mu 5.1704, sigma 0.7268 (median 183 min) |
| ED length of stay, admitted, median | 263 min | `ed_los_admitted` | lognormal mu 5.9157, sigma 0.8020 (median 357 min) |
| Left without being seen | 0.4% | `lwbs_rate` | 1.8% LWBS (plus 1.7% LBTC) |
| Decision to leaving the ED, admitted, median | 103 min | `boarding_time` | median 63 min, 34% recorded 0, lognormal (positive) mu 5.02 sigma 1.23 |
| Ward beds occupied | 55.2% | `bed_occupancy_rate` | 75.3% of staffed beds |
| ICU beds occupied | 36.2% | — |  |
| Ward stay, median | 2.29 days | `los_by_admission_route` | via ED mean 5.2 days; elective or direct mean about 4.0 days (ASSUMPTION) |
| Laboratory receipt to result, median | 18 min | `lab_turnaround_time` | STAT troponin central lab median 60 min |
| Imaging examination to report, median | 39 min | `imaging_turnaround_ed` | ASSUMPTION: order to report XR 60 min, CT 120 min |
| First cases within 5 minutes of their slot | 69.5% | `first_case_on_time_rate` | 76% |
| Days the latest operating room ran past 15:30 | 66.7% | `late_start_minutes` | Hoffman: median 0, mean +4.9, SD 15.9 min (first cases, scheduled 07:30); the latest room overruns its day on 58.9% of days (Dexter). Modelled (R1, C5): a case cannot start before its slot, so starts at or before it count as on time - half of cases - and half are late by an exponential of mean 9.8 min, so the mean over all cases is +4.9 |
| Operations cancelled on the day | 1.0% | `day_of_surgery_cancellation_rate` | 5% (US; refreshed in H28 from 14%) |
| Recovery, out of theatre to leaving, median | 103 min | `pacu_los` | lognormal median 80 min (IQR 63-112); refreshed in H28 |
| Recovery over three hours | 7.9% | `pacu_hold_rate` | ASSUMPTION: 5% of PACU patients |
| Clinic wait from the later of check-in and slot, median | 8.8 min | `clinic_wait_time` | median 4.1 min; 22.4% over 15, 9.1% over 30, 5.5% over 40 min |
| Clinic patients who did not come | 6.0% | `no_show_rate` | 7% |
