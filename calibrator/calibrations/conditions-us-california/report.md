# Calibration `conditions-us-california`

**1 of 2 required targets met** on the final seeds; the standard has figures for 3 of the 39 measures reported.

Ending: **partly-fitted**.
Identity `cf693591c88cdebd`. Seeds: tuning [400004726, 738700348, 1500920122, 1168175902, 1330988031], validation [803889963, 659130686, 1588284231, 1541381749, 1472022326], final [157682544, 1679781537, 1276382513, 1585622107, 2124821175].

| Seeds | Distance | Candidate |
|---|---|---|
| tuning | 0 | in |
| validation | 0 | in |
| final | 17.78 | in |

The tuning and validation distances leave out the figures out of reach; the final one counts every required figure.

## Tuned

| Address | From | To | Screening |
|---|---|---|---|
| `population/inpatient-length/median` | 3.17 | 3.17 | has-effect (1.897815215747221) |
| `population/direct-inpatient-length/median` | 2.39 | 2.39 | has-effect (1.8291182389600456) |
| `hospital/ward-round-review/value` | 10 | 10 | has-effect (0.845825442918863) |
| `hospital/icu-admission-duration/median` | 30 | 30 | has-effect (0.6224236811961438) |
| `hospital/staff-icu-1-intensivist-day/value` | 1 | 1 | has-effect (0.48256478303988115) |

Screened and left alone: `population/inpatient-length/sigma` (no-observable-effect), `hospital/ward-discharge-duration/median` (no-observable-effect), `hospital/take-up-duration/median` (no-observable-effect), `hospital/staff-medicine-team-1-inpatient-physician-day/value` (no-observable-effect), `hospital/staff-transport-1-porter-day/value` (no-observable-effect), `hospital/staff-evs-1-cleaner-day/value` (no-observable-effect), `hospital/icu-discharge-duration/median` (no-observable-effect).

An effect is a move past the seeds' own spread (decision 346): critical-care-occupancy 0.005, ward-occupancy 0.0328.

Out of reach (decision 347): no screened setting moved `critical-care-occupancy` toward its band, so the search left it out of its distance; the ending is judged on every required figure.

Tuned 5 values against 2 required targets.

## Cost

59 runs (0 in the search), 32 evaluations; the most it could cost was 180 runs.

## Final seeds, every outcome and guard

| Measure | Role | Status | Mean | Figure | Band |
|---|---|---|---|---|---|
| Ward beds held, time-weighted | outcome | compared | 0.7552 | 0.789 | 0.755–0.809 |
| Critical-care beds held, time-weighted | outcome | compared | 0.4932 | 0.728 | 0.704–0.754 |
| Received into a critical-care bed to leaving it, median, days | outcome | too_few | 1.44 | 1.57 | 1.2–2 |
| Staff breaks missed, a day | guard | no_figure | 58.1 | — | — |
| A patient met the calling criteria and no call was made, a day | guard | no_figure | 0.2857 | — | — |
| Clinic bookings not attended | outcome | no_figure | 0.0775 | — | — |
| Clinic wait from the later of check-in and the booked time to being seen, median | outcome | no_figure | 34.91 | — | — |
| Devices taken out of service, a day | guard | no_figure | 0.9 | — | — |
| Recurring work due on a patient dropped, a day | guard | no_figure | 0 | — | — |
| Emergency arrivals admitted to a ward bed | outcome | no_figure | 0.1359 | — | — |
| Emergency arrival to the first clinician's assessment, median | outcome | no_figure | 47.85 | — | — |
| Emergency arrival to the first clinician's assessment, 90th centile, triage 3-5 | guard | no_figure | 152.5 | — | — |
| Emergency arrival to the first clinician's assessment, 90th centile, triage 1-2 | guard | no_figure | 74.42 | — | — |
| Emergency arrivals a day | outcome | no_figure | 105.3 | — | — |
| Disposition decision to leaving the emergency department, admitted, median | guard | no_figure | 160.9 | — | — |
| Emergency arrivals admitted to critical care | outcome | no_figure | 0.01887 | — | — |
| Emergency arrivals who left before a clinician saw them | outcome | no_figure | 0.01968 | — | — |
| Emergency arrival to departure, disposition admit, critical care or transfer, median | outcome | no_figure | 374.7 | — | — |
| Emergency arrival to departure, patients admitted to a bed, median | outcome | no_figure | 401.7 | — | — |
| Emergency arrival to departure, patients not admitted, median | outcome | no_figure | 198.3 | — | — |
| Facts lost when work changed hands, a day | guard | no_figure | 15.3 | — | — |
| First cases of the day in the room within 5 minutes of their booked start | outcome | no_figure | 0.4655 | — | — |
| A patient came to harm after waiting for a response, a day | guard | no_figure | 0.05714 | — | — |
| Received into a critical-care bed to leaving it, mean, days | outcome | no_figure | 2.11 | — | — |
| Imaging examination done to reported, median | outcome | no_figure | 79.81 | — | — |
| Intentions read and not acted on, a day | guard | no_figure | 25.91 | — | — |
| Intentions open at once, on average over the window | guard | no_figure | 3203 | — | — |
| Staff interrupted by a message, a day | guard | no_figure | 0 | — | — |
| Staff interrupted at work, a day | guard | no_figure | 0 | — | — |
| Specimen received in the laboratory to result ready, median | outcome | no_figure | 22.76 | — | — |
| Days on which the last case left an operating room after 15:30 | outcome | no_figure | 0.74 | — | — |
| Patients placed outside their service, a day | guard | no_figure | 0.7286 | — | — |
| Out of the operating room to leaving recovery, median | outcome | no_figure | 115.8 | — | — |
| Recovery stays of three hours or more | outcome | no_figure | 0.1255 | — | — |
| Booked slots lost because what they needed was not ready, a day | guard | inactive | — | — | — |
| Tasks meant to be done together done apart, a day | guard | no_figure | 2.057 | — | — |
| Booked operations cancelled on the day | outcome | no_figure | 0.03274 | — | — |
| Received into a ward bed to leaving it, mean, days | outcome | no_figure | 2.98 | — | — |
| Received into a ward bed to leaving it, median, days | outcome | no_figure | 2.312 | — | — |
