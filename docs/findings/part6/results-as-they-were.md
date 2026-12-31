# H129: doctors, results and hidden trouble as they were, six checks by running

Run 30 December 2026 on 0.13.0: `hospital-week-beds` and `hospital-week-beds-demonstration`, fourteen days' warm-up, one week, seeds 1 to 5, nothing
attached but in check 6. Scripts: `scripts/results_before.py`, `scripts/results_flood.py`. Means of five seeds, with each seed in brackets where it matters.
Not clinically reviewed.

## 1. The wards' doctors

**The plan expected a night doctor who is rarely busy. That is wrong.**

| Share of their time at work, busy | Calibrated | Demonstration |
|---|---|---|
| Medicine, 07:00 to 19:00 (four doctors) | 80% | 91% |
| Medicine, 19:00 to 07:00 (one) | **88%** (85, 84, 91, 93, 87) | **95%** |
| Surgery, day (two); night (one) | 78%; 65% | 81%; 73% |

Nearly all of it is taking up new patients, at a median of 90 minutes each (**Assumed**, from before this stage): 260 of medicine's hours a week. Discharge
orders take 39, reviews 28, the round 16.

The list of work that may begin at any hour holds 3 to 4 items at night on average (demonstration 7 to 9), and at its longest 14, 7, 10, 10 and 10 (28, 8, 32, 14, 14).

| Hours from an urgent review being asked for to the doctor beginning | n | Median | 9 in 10 within | Longest |
|---|---|---|---|---|
| Calibrated, day | 298 | 0.5 | 5.5 | 15.5 |
| Calibrated, night | 200 | 1.1 | 6.5 | 11.8 |
| Demonstration, day | 337 | 2.9 | 14.1 | 24.0 |
| Demonstration, night | 172 | 3.4 | 10.2 | 21.8 |

It waits because the list is first come, first served: of the 175 reviews that found their doctor at work, 102 found them taking up a new patient. The nurses asked for
64 to 129 reviews a week, and made 3 to 9 calls to the rapid response team.

## 2. `ward-review` asked from outside, in 0.13.0

It works. The doctor comes, and the `Task` reads `completed`. **It says nothing else**: no `output`, no outcome, nobody named. Asked twice for one patient, both
are taken on. It counts as an attendance, so the hospital's nurses do not ask again at that score. Whether that lowers the number the hospital makes for itself
could not be told from a flood (check 6), in which few of the asked visits were made.

## 3. What a result could have shown

A week, calibrated. Demonstration: a little more of each.

| Trouble | A week | Hours to a score of 5 | Moved to intensive care, five seeds | … with a last score under 5 |
|---|---|---|---|---|
| Settles by itself | 19.0 | – | – | – |
| Sudden collapse (described as "rhythm, a bleed") | 2.2 | – | 8 of 11 | **6** |
| Breathing fails | 1.8 | 4.2 | 5 | 1 |
| Infection acquired | 1.6 | 5.3 | 6 | 0 |
| Low glucose | 1.4 | – | – | – |
| Infection worsens | 1.2 | – | 3 | 1 |
| Circulation fails; infection after care missed | 0.4 each | – | – | – |

**The trouble a warning score misses is almost only the sudden collapse**, which gives no sign of any kind before it comes. Nothing in the course was a slow bleed or a kidney
failing, the two kinds the register says a score misses most (rows of `p5_news_low_share_by_kind`). So the model takes both out of the sudden collapse's share.

## 4. Who is responsible, in the record

A ward patient has no doctor named in the record for a median of **2.0 hours** after reaching the ward, and one in ten for 7.8 (demonstration 3.6 and 12.9): until the team has taken them
up there is no `CareTeam`. After that it follows cover. Item 33.16 was still open: a patient gone to intensive care keeps an `in-progress` ward stay.

## 5. Small readings

- **A ward move loses nothing** in the beds set-up: the chance that a fact is passed resolves to 1.0 there, not 0.65 as stage C's guide says (`CHANGES_NEEDED.md` 40.1).
- **The round is 10:00 to 18:00.** `SCENARIO_2.md` said 08:00. Discharge orders are written from 08:00 to 20:00.
- **A team's doctor can never decline.** `SCENARIO_2.md` read as if one could.

## 6. A flood

A review asked for every ward patient every two hours from 19:00 to 07:00.

| Calibrated, a week | As it was | Flooded |
|---|---|---|
| Doctors busy | 65 to 88% | 98 to 100% |
| Longest list (medicine) | 7 to 14 | 3,890 to 4,463 |
| The hospital's own reviews, by night: median wait | 1.1 h | **66 h** |
| … begun before the week ended | 195 of 200 | 60 of 239 |
| New patients taken up, wait by night | 2.2 h | 71 h |

A list with no order and no end to what may be asked is a hospital that stops. It is the worst case, and it shows the two things the model needs: urgent work goes first, and one
review at a time is open for a patient.

The demonstration was flooded the same way and stopped the same way: doctors busy all the time, a longest list of 4,297 to 4,650, the hospital's own reviews waiting a median of 52 hours by night
(56 of 226 begun in the week), new patients taken up after 74 hours. In both sets seed 5 ran under a later build than the other four, one that gives these manifests the same runs.
