# H138 to H140: the hospital's own week, three fixed rules about results, and what one day shows

> **Made on 0.13.0 and checked on 0.13.1, which changes none of them.** With 0.13.1 merged, every baseline week of both set-ups and the five single days were run again: 6.3 million lines of what happened, not one different.
> So were two rules (*review at an hour*, calibrated; *page everything*, demonstration), two seeds each: the same but for the order of a few lines at one instant, and the first judged the same on all four scenarios to the last digit.
> The trial of §6 was run again on a stack of its own, and every judged number is the same.
> The other rules' weeks and the two-day runs were not run again: none asks anything of the bed office. What differs is what the record says of beds, services and attendances.

Run 30 December 2026. Both set-ups of scenario 4, fourteen days' warm-up, seeds 1 to 5, each run against the same period with nothing
attached. The rules (`scripts/levers/s4_unacknowledged.py`) look at the record every 10 minutes, at each result whose acknowledgement `Task` is still `requested`. **They are not agents and not
anybody's test arms.** Not clinically reviewed. Nothing was changed after any rule's result was seen.

- ***Page criticals***: a critical result nobody has acknowledged in half an hour is told to the doctor responsible, once (`doctor-told`).
- ***Page everything***: every flagged result is told to the doctor responsible, every hour until acknowledged (`doctor-told`).
- ***Review at an hour***: a result not acknowledged in an hour has a review asked for its patient, once (`ward-review`).

## 1. What they asked for, and what became of it

`scripts/what_the_rules_asked.py` and the runs' logs. A week, all five seeds.

| Rule | Set-up | Asked, five weeks | Done | Refused | Otherwise |
|---|---|---|---|---|---|
| Page criticals | calibrated | 18 | 17 read | 1: went off duty before reading it | – |
| | demonstration | 20 | 20 read | 0 | – |
| Page everything | calibrated | 68,021 | 67,517 read | 454, nearly all off duty before reading it | 50 not yet read |
| | demonstration | 84,956 | 84,340 read | 570, the same | 46 not yet read |
| Review at an hour | calibrated | 4,807 | 4,195 made | 500: a review was already open for the patient | 87 waiting at the end, 25 for patients who left |
| | demonstration | 4,874 | 4,170 made | 561, the same | 114 waiting, 29 left |

No page was needless in the first rule, as the judge counts it. Of the second's, more than 99% were, and of the third's reviews 98% or more.

## 2. What they got and what it cost, over a week

`scripts/what_the_rules_got.py`. Mean of five seeds, then the paired difference and its 95% half-width; in bold, what the interval shows. Hours, unless said:
`-needless`, `-late` and `never-` are shares, `serious-episodes` to `harm-assumed` are per 1,000 ward admissions, `fit-days` and `ward-beds-held` are bed-days.

**Calibrated**

| | Its own week | Page criticals | Page everything | Review at an hour |
|---|---|---|---|---|
| `action-wait` | 38.3 | −0.39 (±0.92) | +8.33 (±31.4) | +7.44 (±42.0) |
| `action-wait-typical` | 5.17 | +0.00 (±0.15) | −2.60 (±6.64) | −2.21 (±4.83) |
| `never-acted-on` | 0.26 | +0.01 (±0.03) | −0.04 (±0.50) | −0.13 (±0.23) |
| `critical-wait` | 0.89 | −0.02 (±0.18) | +1.69 (±4.70) | +0.13 (±0.53) |
| `critical-late` | 0.52 | −0.14 (±0.24) | +0.03 (±0.28) | −0.15 (±0.45) |
| `flagged-never-seen` | 0.21 | −0.00 (±0.01) | **+0.34 (±0.19)** | **−0.09 (±0.03)** |
| `doctor-told-asked` | 0.00 | **+3.40 (±2.26)** | **+13,497 (±4,032)** | 0 |
| `told-needless` | – | is 0.00 | is 1.00 | – |
| `reviews-asked` | 0.00 | 0 | 0 | **+861 (±67.6)** |
| `reviews-needless` | – | – | – | is 0.99 |
| `urgent-wait-night` | 0.69 | −0.05 (±0.19) | **+2.26 (±2.19)** | **+1.29 (±0.70)** |
| `lost-at-sign-out` | 10.6 | −0.60 (±2.42) | **+195 (±74.3)** | **+33.8 (±12.8)** |
| `doctor-time-asked` | 0.00 | **+0.06 (±0.04)** | **+225 (±67.2)** | **+349 (±20.8)** |
| `serious-episodes` | 33.8 | −0.05 (±0.08) | **+3.45 (±2.96)** | **+7.52 (±6.93)** |
| `unplanned-critical-care` | 22.0 | −0.03 (±0.05) | **+4.46 (±4.40)** | +5.89 (±8.35) |
| `harm-assumed` | 26.3 | −0.03 (±0.05) | +3.84 (±3.97) | +6.03 (±8.77) |
| `discharges` | 156 | −1.40 (±3.47) | **−71.0 (±31.3)** | **−106 (±14.2)** |
| `fit-to-gone` | 19.3 | +0.05 (±0.52) | **+15.4 (±8.63)** | **+60.1 (±28.2)** |
| `fit-days` | 170 | −0.50 (±0.94) | **+145 (±69.8)** | **+257 (±30.1)** |
| `bed-wait` | 429 | −1.00 (±2.89) | +1,328 (±1,610) | **+3,495 (±2,105)** |
| `ward-beds-held` | 928 | +0.01 (±4.35) | **+129 (±47.2)** | **+198 (±52.4)** |

**Demonstration**

| | Its own week | Page criticals | Page everything | Review at an hour |
|---|---|---|---|---|
| `action-wait` | 172 | −20.2 (±28.6) | +55.9 (±138) | +12.7 (±149) |
| `action-wait-typical` | 11.0 | −0.44 (±0.94) | **+21.0 (±12.6)** | −5.47 (±17.7) |
| `never-acted-on` | 0.44 | −0.03 (±0.06) | +0.15 (±0.21) | −0.14 (±0.22) |
| `critical-wait` | 0.78 | −0.04 (±0.22) | **+0.68 (±0.62)** | +0.11 (±0.54) |
| `critical-late` | 0.38 | −0.00 (±0.19) | **+0.32 (±0.23)** | +0.03 (±0.21) |
| `flagged-never-seen` | 0.27 | +0.01 (±0.02) | **+0.42 (±0.06)** | **−0.13 (±0.06)** |
| `doctor-told-asked` | 0.00 | **+4.00 (±1.96)** | **+16,865 (±1,256)** | 0 |
| `told-needless` | – | is 0.00 | is 1.00 | – |
| `reviews-asked` | 0.00 | 0 | 0 | **+863 (±62.9)** |
| `reviews-needless` | – | – | – | is 0.98 |
| `urgent-wait-night` | 1.17 | −0.16 (±0.71) | **+2.55 (±1.91)** | **+0.70 (±0.42)** |
| `lost-at-sign-out` | 44.8 | +4.60 (±7.58) | **+218 (±35.2)** | −1.60 (±34.7) |
| `doctor-time-asked` | 0.00 | **+0.07 (±0.03)** | **+281 (±20.9)** | **+349 (±30.8)** |
| `serious-episodes` | 41.4 | −1.29 (±2.17) | +5.38 (±11.1) | +5.47 (±13.2) |
| `unplanned-critical-care` | 28.5 | −0.03 (±2.84) | +5.33 (±5.82) | +3.44 (±9.27) |
| `harm-assumed` | 33.0 | −0.66 (±1.92) | +5.69 (±9.70) | +5.08 (±10.9) |
| `discharges` | 159 | −1.20 (±2.96) | **−88.8 (±14.5)** | **−106 (±24.4)** |
| `fit-to-gone` | 26.6 | +0.80 (±1.03) | **+16.0 (±8.89)** | **+45.1 (±28.9)** |
| `fit-days` | 222 | +2.33 (±6.63) | **+180 (±25.8)** | **+228 (±26.6)** |
| `bed-wait` | 1,133 | +13.2 (±44.8) | **+3,059 (±1,526)** | **+4,632 (±1,770)** |
| `ward-beds-held` | 1,032 | +3.35 (±7.73) | **+103 (±32.0)** | **+124 (±51.9)** |

**Page criticals** costs 3 to 4 minutes of doctors' time a week and is **not shown to shorten anything**. It asks three or four times a week: the hospital already telephones every critical result, and its median wait is under an hour.

**Page everything stops the hospital.** Some 13,500 pages a week (calibrated; 16,900 in the demonstration) at a minute each are 225 hours of the 744 or so that the wards' doctors are there, and they had little to spare. Nearly every page
is of a result that shows nothing new, because most abnormal results in a hospital do not. Discharges fall by nearly half, and two to three times as many flagged results go unseen. What a doctor holds in mind at the end of a shift
grows with the list, and so does what is lost at sign-out.

**Review at an hour costs more**, though it asks a sixteenth as often, because each review takes some 25 minutes. It is the only rule that has more flagged results seen, and in both set-ups more of the troubles are acted on, which five seeds do
not show. Discharges fall by two thirds, and the patients who stay fill the wards.

**Why no wait for action got shorter where so much was asked**: the queue that the asking makes delays everything on it, the review that would have found the trouble included. Pages also mostly concern results with nothing to act on, so they do not
bring the few that matter forward.

## 3. How much there is to win

Every trouble that a result showed in the five weeks, by how its wait ended, and the mean hours a week each makes of `action-wait`:

| | Calibrated: how many | hours a week | Demonstration: how many | hours a week |
|---|---|---|---|---|
| Something was ordered for it and given | 13 | 9.3 | 24 | 15.5 |
| Treated in intensive care, nothing done on the ward | 3 | 10.6 | 12 | 115.0 |
| The patient left, nothing done | 3 | 15.6 | 5 | 19.6 |
| Nothing done yet when the week ended | 1 | 2.8 | 4 | 22.2 |
| **All** | **20** | **38.3** | **45** | **172** |
| of which over 8 hours | 6 | | 21 | |

**The calibrated hospital leaves about one such trouble a week for more than 8 hours, and the demonstration about four.** Most of the hours belong to those few. So there is something to win, it is rare, and an attached
system has to pick it out of some 800 flagged results. A rule that asks about all of them does not win it, and the critical results alone hold little of it.

## 4. The other scenarios, beside stage C's set-ups

The same seeds and period, nothing attached; mean of five seeds, with the difference and its 95% half-width.

| | Calibrated: stage C | here | | Demonstration: stage C | here | |
|---|---|---|---|---|---|---|
| `ward-admissions` | 283 | 291 | +8.20 (±8.39) | 326 | 309 | **−16.2 (±11.1)** |
| `serious-episodes` | 28.2 | 33.8 | +5.51 (±5.70) | 30.7 | 41.4 | **+10.7 (±8.20)** |
| `unplanned-critical-care` | 16.8 | 22.0 | +5.27 (±10.1) | 20.9 | 28.5 | **+7.52 (±6.50)** |
| `harm-assumed` | 21.9 | 26.3 | +4.44 (±11.3) | 24.1 | 33.0 | **+8.91 (±7.20)** |
| `sign-to-response` | 6.90 | 4.09 | −2.81 (±7.83) | 4.13 | 2.32 | −1.81 (±2.06) |
| `team-calls` | 18.2 | 26.3 | +8.11 (±19.2) | 33.3 | 36.2 | +2.98 (±53.1) |
| `discharges` | 155 | 156 | +1.20 (±5.91) | 170 | 159 | **−11.2 (±10.1)** |
| `fit-to-gone` | 16.2 | 19.3 | +3.11 (±3.38) | 22.2 | 26.6 | +4.44 (±5.86) |
| `fit-days` | 147 | 170 | **+23.8 (±21.1)** | 201 | 222 | +20.6 (±35.4) |
| `before-noon` | 0.21 | 0.29 | **+0.07 (±0.04)** | 0.25 | 0.27 | +0.02 (±0.08) |
| `bed-wait` | 351 | 429 | +78.7 (±86.1) | 1,096 | 1,133 | +37.1 (±306) |
| `wait-emergency-to-ward` | 56.7 | 59.6 | +2.90 (±5.99) | 252 | 84.6 | −167 (±340) |
| `wait-into-critical-care` | 264 | 339 | +74.8 (±82.6) | 793 | 1,006 | +213 (±407) |
| `wrong-ward-days` | 20.8 | 22.2 | +1.40 (±12.7) | 64.1 | 38.4 | −25.6 (±39.8) |
| `critical-care-beds-held` | 60.1 | 70.1 | +9.94 (±11.3) | 73.7 | 76.8 | +3.06 (±4.49) |
| `ward-beds-held` | 894 | 928 | **+34.2 (±22.9)** | 1,066 | 1,032 | −33.8 (±64.1) |

**Why.** The wards' medical doctors have more to do: results to look at (18.5 hours a week) and the walks that go with it. They are busy 90% of the day where they were 80%, and new patients wait longer to be taken up (a median of 2.5 hours by day against
0.9, calibrated). A patient is fit, and then discharged, only when a doctor says so, so they go home later. **Urgent reviews wait less**, because they now go to the front of the list: by day 0.23 hours against 0.54, and the slowest tenth 0.9 against 5.5.
More patients need intensive care, 22.0 per 1,000 ward admissions against 16.8 calibrated, for the two new troubles; five seeds do not show it there (+5.3 ±10.1), and do in the demonstration, which has twice as many of both. With more in intensive care, more wait for it. None of this was tuned away.

## 5. What one day and two seeds can show

`scripts/what_one_day_shows.py`, on the three rules' runs of one day over five seeds. The demonstration.

| Measure | A day holds | Two seeds could show a change of |
|---|---|---|
| `action-wait`, hours | 8.4 (16.1, 2.8, 0, 0, 23.2 by seed) | 5.0 |
| `action-wait-typical`, hours | 7.5 | 16 |
| `critical-wait`, hours | 0.92 | 9.1 |
| `flagged-never-seen`, share | 0.13 | 0.44 |
| `urgent-wait-night`, hours | 1.7 | 8.3 |
| `lost-at-sign-out` | 4.2 | 60 |
| `doctor-time-asked`, hours | 0 | 63 |
| `discharges` | 16.6 | 38 |
| `ward-beds-held`, bed-days | 136 | 11 |

These use the spread over all three rules. With seeds 1 and 2 alone, the week-stopping rules did show something: paging everything, 5 fewer discharges and 1.9 more bed-days of patients fit to go; reviewing everything, 5 in 100 fewer flagged
results unseen. Over all five seeds a day showed paging everything to cost 18.5 hours (±8.4) of doctors' time, and reviewing everything 63 (±13). Paging criticals showed nothing in either.

**A day holds none to three troubles that a result showed** (none in two seeds of five), so nothing about them can be shown by two seeds. What two seeds can show is what a system asks, what that costs, and that it has overloaded the doctors.

**The night without a doctor** (`no-night-doctor`): the run begins at midnight and that night at 19:00, so **five of its twelve hours fall in a one-day run**, and the day is not shown to differ in any measure of this scenario. **Run it over two days** and the whole night is inside. The medical wards' reviews asked for that night then wait a median of 4.6 to 8.3 hours by seed, against 1.2 to 4.1 with the doctor there, and the night doctor looks at no
results. Over the two days `flagged-never-seen` rises by 0.043 (±0.038), which is shown, and `urgent-wait-night` by 0.59 hours (±0.86), which is not.

## 6. The trial runner, on a stack of its own

The demonstration, one day, seeds 1 and 2, the hospital alone against a test instrument that pages, asks for reviews, has nurses speak to doctors and withdraws some of its asks every 15 minutes. All four scenarios named in the trial.

- **The first try failed as the record was opened**, for the fault under "Runs" below. A real record server found what the simulator's own does not check (`CHANGES_NEEDED.md` 40.17).
- **The second ran**: four runs of a day, all valid, judged on scenarios 1, 2, 4 and 5; the runner took its stack down.
- **The same patients and the same luck on a real record server**: the critical and the trouble-showing results come to the same patients in both arms, minutes apart, with the same values.
- The instrument had 42 pages taken and 75 reviews asked for a day, 99% of each needless, for 20.6 hours of doctors' time and 2.6 of nurses'. Discharges fell from 16 to 11, which two seeds showed. `action-wait` went from 16.1 to 2.9 hours in
  one seed and from 2.8 to 3.5 in the other; `critical-wait` rose in both. Neither is shown, as §5 says to expect.

## Runs

`hospital-week-results` and `hospital-week-results-demonstration`, build `0.13.0+1aadd695c0294ddf`. Raw runs are not kept in the repository. The records in them have a fault corrected afterwards, in the record only: the report of a
blood test taken after a treatment named a white-cell result that was not there. No figure here reads it.
