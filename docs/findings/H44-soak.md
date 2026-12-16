# H44 — A four-week soak of the whole hospital

Run on 10 December 2026 with `scripts/soak.py --manifest hospital-four-weeks-disrupted --seed 44`:
the whole of `community-200` with `community-adults` and the `plain` behaviour, every script in
the disruptions library laid over it, and the scripted client of H26 attached. In one process,
the FHIR record kept in memory in place of HAPI. arm64 macOS laptop, Python 3.12.

## The run

| | |
|---|---|
| Simulated | 28 days |
| Wall-clock | 214 s, the view index included (about 13 s of it) |
| Log entries | 901,294 (log 830 MB; Parquet 110 MB) |
| Peak memory | 536 MB |
| Live truth at the end | 4,795 entities |
| Record resources | 16,066 |
| Replays exactly | see `PROGRESS.md` H44 |

**Memory.** The truth rises over the first week from empty, then moves between about 3,800 and
5,700 entities with the weekday lists. What still rises slowly is the number of patients in the
building — 91 at day 14, 110 at day 21, 128 at day 27 — as long stays fill wards that started
empty; it carries about 37 live entities a patient (cases, steps, requests). Nothing else
accumulates: bookings and answered messages, which did until H44, now leave memory (bookings
nobody came to, cancelled bookings, and answered messages six hours on). The process grows about
7 MB a simulated day, which is the FHIR record held in memory by the soak; a run against HAPI
keeps it on the server.

## Measures beside the register

From day 7 to day 28. `scripts/soak_report.py <bundle> --from-day 7` produces this table. The run
started empty with no warm-up, so measures of long stays — ward occupancy, stays still running at
the end — read low; the wards measured by H41's own test over weeks 3–6 run 73.6% full. Nothing
here is judged, and nothing has been tuned to it.

Measured from day 7 to day 28.0.

| Measure | This run | Register row | What the row says |
|---|---|---|---|
| ED arrivals a day | 109.2 | — |  |
| ED arrival to first seen, median | 27 min | — |  |
| ED length of stay, sent home, median | 136 min | `ed_los_discharged` | lognormal mu 5.1704, sigma 0.7268 (median 183 min) |
| ED length of stay, admitted, median | 265 min | `ed_los_admitted` | lognormal mu 5.9157, sigma 0.8020 (median 357 min) |
| Left without being seen | 0.4% | `lwbs_rate` | 1.8% LWBS (plus 1.7% LBTC) |
| Decision to leaving the ED, admitted, median | 103 min | `boarding_time` | median 63 min, 34% recorded 0, lognormal (positive) mu 5.02 sigma 1.23 |
| Ward beds occupied | 58.9% | `bed_occupancy_rate` | 75.3% of staffed beds |
| ICU beds occupied | 36.2% | — |  |
| Ward stay, median | 2.64 days | `los_by_admission_route` | via ED mean 5.2 days; elective or direct mean about 4.0 days (ASSUMPTION) |
| Laboratory receipt to result, median | 18 min | `lab_turnaround_time` | STAT troponin central lab median 60 min |
| Imaging examination to report, median | 38 min | `imaging_turnaround_ed` | ASSUMPTION: order to report XR 60 min, CT 120 min |
| First cases within 5 minutes of their slot | 61.0% | `first_case_on_time_rate` | 76% |
| Days the latest operating room ran past 15:30 | 73.3% | `late_start_minutes` | 60% within 5 min; otherwise late by exponential minutes, mean 15, capped at 120 (ASSUMPTION calibrated to mean +4.9, SD 15.9); latest room overruns on 59% of days |
| Operations cancelled on the day | 1.0% | `day_of_surgery_cancellation_rate` | 5% (US; refreshed in H28 from 14%) |
| Recovery, out of theatre to leaving, median | 103 min | `pacu_los` | lognormal median 80 min (IQR 63-112); refreshed in H28 |
| Recovery over three hours | 7.9% | `pacu_hold_rate` | ASSUMPTION: 5% of PACU patients |
| Clinic wait from the later of check-in and slot, median | 8.8 min | `clinic_wait_time` | median 4.1 min; 22.4% over 15, 9.1% over 30, 5.5% over 40 min |
| Clinic patients who did not come | 6.0% | `no_show_rate` | 7% |

## Outside the register's figures, listed and not tuned

- **ED stays are shorter** than the national medians (136 against 183 minutes sent home, 265
  against 357 admitted), and fewer leave without being seen (0.4% against 1.8%). As in part 1:
  this department is quicker than the national figures. Known causes are in `PROGRESS.md` H26.
- **Boarding is longer** (103 against 63 minutes): a bed is found and a porter comes, both
  modelled now.
- **Ward occupancy** reads 58.9% here because of the empty start (above).
- **Laboratory and imaging turnarounds are short** against the busy sources (H42).
- **Operating lists overrun more often** (73% of days against 59%; H43).
- **Cancellations on the day** are 1.0% against 5%: only the patient-side 3% is drawn, and over
  three weeks that was a handful of cases (H43).
- **Clinic waits** are a little longer here (8.8 minutes) than in H43's plain run (5.8), with the
  scripted client and the disruptions; both are near the row's 4.1.
