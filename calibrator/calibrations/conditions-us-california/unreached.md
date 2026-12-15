# What `conditions-us-california` did not reach

## Outside their band on the final seeds

| Measure | Mean | Band |
|---|---|---|
| Critical-care beds held, time-weighted | 0.4932 | 0.704–0.754 |

## Settings at a bound

- `population/inpatient-length/median`
- `hospital/staff-icu-1-intensivist-day/value`

## Not compared, and why

| Measure | Status | Why |
|---|---|---|
| Received into a critical-care bed to leaving it, median, days | too_few | 22 cases on one seed; 30 are needed |
| Booked slots lost because what they needed was not ready, a day | inactive | the configuration does not turn on 'slot-conditions' |
