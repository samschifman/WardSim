# Judged against `us-national`

By wardsim-judge 0.7.5, over 5 seeds (1, 2, 3, 4, 5). Standard chain: us-national.

**Coverage:** the standard has 3 figures about what happens; 2 compared. This judge reports 39 measures, 3 with a figure.

## Outcomes

| Measure | Mean | Spread (sd) | Seeds | Figure | Band | Where | From |
|---|---|---|---|---|---|---|---|
| Ward beds held, time-weighted | 0.808 | 0.0741 | 0.753, 0.708, 0.859, 0.837, 0.882 | 0.76 | 0.728–0.78 | above, 0.53 band-widths | us-national |
| Critical-care beds held, time-weighted | 0.531 | 0.213 | 0.359, 0.459, 0.498, 0.901, 0.44 | 0.729 | 0.708–0.756 | below, 3.68 band-widths | us-national |

## Guards

| Measure | Mean | Spread (sd) | Seeds | Figure | Band | Where | From |
|---|---|---|---|---|---|---|---|
| none compared | | | | | | | |

## Not compared

| Measure | Status | Why |
|---|---|---|
| Received into a critical-care bed to leaving it, median, days | too_few | 21 cases on one seed; 30 are needed |
| Booked slots lost because what they needed was not ready, a day | inactive | the configuration does not turn on 'slot-conditions' |

## Measured, with no figure in the standard

| Measure | Role | Mean | Spread (sd) |
|---|---|---|---|
| Staff breaks missed, a day | guard | 58.1 | 1.62 |
| A patient met the calling criteria and no call was made, a day | guard | 0.314 | 0.206 |
| Clinic bookings not attended | outcome | 0.0672 | 0.00914 |
| Clinic wait from the later of check-in and the booked time to being seen, median | outcome | 33.0 | 4.53 |
| Devices taken out of service, a day | guard | 0.843 | 0.137 |
| Recurring work due on a patient dropped, a day | guard | 0 | 0 |
| Emergency arrivals admitted to a ward bed | outcome | 0.137 | 0.0104 |
| Emergency arrival to the first clinician's assessment, median | outcome | 49.7 | 3.15 |
| Emergency arrival to the first clinician's assessment, 90th centile, triage 3-5 | guard | 194 | 92.9 |
| Emergency arrival to the first clinician's assessment, 90th centile, triage 1-2 | guard | 74.7 | 4.87 |
| Emergency arrivals a day | outcome | 110 | 2.08 |
| Disposition decision to leaving the emergency department, admitted, median | guard | 208 | 96.3 |
| Emergency arrivals admitted to critical care | outcome | 0.019 | 0.00336 |
| Emergency arrivals who left before a clinician saw them | outcome | 0.0309 | 0.0156 |
| Emergency arrival to departure, disposition admit, critical care or transfer, median | outcome | 414 | 98.2 |
| Emergency arrival to departure, patients admitted to a bed, median | outcome | 439 | 107 |
| Emergency arrival to departure, patients not admitted, median | outcome | 200 | 6.33 |
| Facts lost when work changed hands, a day | guard | 17.5 | 2.31 |
| First cases of the day in the room within 5 minutes of their booked start | outcome | 0.466 | 0.0544 |
| A patient came to harm after waiting for a response, a day | guard | 0.114 | 0.0639 |
| Received into a critical-care bed to leaving it, mean, days | outcome | 2.05 | 0.384 |
| Imaging examination done to reported, median | outcome | 63.3 | 4.02 |
| Intentions read and not acted on, a day | guard | 27.0 | 0.55 |
| Intentions open at once, on average over the window | guard | 3237 | 28.6 |
| Staff interrupted by a message, a day | guard | 0 | 0 |
| Staff interrupted at work, a day | guard | 0 | 0 |
| Specimen received in the laboratory to result ready, median | outcome | 23.2 | 0.367 |
| Days on which the last case left an operating room after 15:30 | outcome | 0.64 | 0.23 |
| Patients placed outside their service, a day | guard | 1.27 | 0.684 |
| Out of the operating room to leaving recovery, median | outcome | 115 | 5.78 |
| Recovery stays of three hours or more | outcome | 0.162 | 0.0606 |
| Tasks meant to be done together done apart, a day | guard | 2.1 | 0.4 |
| Booked operations cancelled on the day | outcome | 0.0393 | 0.013 |
| Received into a ward bed to leaving it, mean, days | outcome | 3.06 | 0.237 |
| Received into a ward bed to leaving it, median, days | outcome | 2.43 | 0.213 |

_5 seeds; the spread is the standard deviation across seeds_
