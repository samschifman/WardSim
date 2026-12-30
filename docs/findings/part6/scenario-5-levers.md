# H127: two fixed rules about beds, and what one day shows

Run 30 December 2026. Both set-ups of scenario 5, fourteen days' warm-up, seeds 1 to 5, each run against the same period with nothing
attached. The rules (`scripts/levers/s5_*.py`) look at the record every 15 minutes. **They are not agents and not anybody's test arms.** Not
clinically reviewed.

- ***Wrong ward at once***: where no ward of the patient's service shows a bed ready, ask for the ward that shows most (`bed-choice`).
- ***Hold for the order***: there, keep for whoever has waited longest the bed of the patient whose order to go home was written first (`bed-hold`).

## 1. What they asked for, and what became of it

`scripts/what_the_rules_asked.py`. A week, all five seeds.

| | Calibrated: done, refused | Demonstration: done, refused |
|---|---|---|
| Wrong ward at once | 2, 14 | 25, 67 |
| Hold for the order | 0, 5 | 49, 30 |

**Nearly every refusal says that no request is open any more**: the coordinator had found a bed before reading what was asked. The office already
gives another service's ward at once unless a bed is being cleaned (decision 500), so the first rule asks mostly for what is about to happen.

## 2. What they got, over a week

Mean of five seeds, with the paired difference and its 95% half-width. Hours, unless said.

| | Calibrated | Wrong ward | Hold | Demonstration | Wrong ward | Hold |
|---|---|---|---|---|---|---|
| `bed-wait` | 351 | −2.5 (±11.6) | +0.8 (±2.2) | 1,096 | +9.3 (±16.1) | +3.2 (±21.0) |
| `wait-emergency-to-ward` | 57 | +0.4 (±1.3) | +0.6 (±1.7) | 252 | −6 (±45) | −48 (±87) |
| `wait-home-to-ward` | 21 | +0.1 (±0.4) | +0.0 (±0.1) | 38 | −0.1 (±5.3) | +19 (±35) |
| `wait-into-critical-care` | 264 | −3.3 (±10.3) | +0.2 (±0.5) | 793 | +17 (±43) | +28 (±48) |
| `usable-bed-idle` | 93 | +0.5 (±3.0) | +0.9 (±2.1) | 112 | +5.5 (±12.9) | +5.9 (±7.4) |
| `wrong-ward-days`, bed-days | 21 | −0.0 (±1.1) | −0.0 (±0.0) | 64 | +1.7 (±3.5) | −2.5 (±10.8) |
| `coordinator-time` | 52 | +0.5 (±0.8) | +0.2 (±0.5) | 58 | **+2.6 (±1.4)** | +2.3 (±2.4) |
| `coordinator-time-asked` | 0 | +0.5 (±0.8) | +0.2 (±0.5) | 0 | **+2.5 (±1.8)** | +2.1 (±2.4) |

In bold, what an interval shows. **Neither rule is shown to shorten any wait, in either set-up. What is shown is a cost**: the coordinator's time, for *wrong ward at
once* in the demonstration.

**Holding moves a wait, it does not remove one.** In the two demonstration weeks when the wards were full (seeds 1 and 3), the emergency department's
patients waited 99 and 146 hours less in all; patients from home waited 30 and 63 more, and those for intensive care 39 and 90 more. The sum moved by −22 and
+17. A system that reports only its own patients' wait would call this a win.

**In the calibrated set-up there was nothing to do.** No medical ward was ever without a bed. Nothing was tuned to change that.

`scenario-1` and `scenario-2` were judged on the same runs. Apart from the time asked for, one difference is shown there: with *hold for the order* in the demonstration,
`left-with-signs-out` rose by 0.02 of discharges. With some twenty-five measures a pair, one in twenty is shown by chance.

**Not tried**: `bed-first` and `bed-move` as rules over a week. The trial below asks for the first.

## 3. The trial runner, on a stack of its own

One day, seeds 1 and 2, two days' warm-up (**not settled**: it checks the machinery), the demonstration, and an arm that asks for every emergency patient to be put first.
It was judged on scenarios 1, 2 and 5 with no step by hand. Of 270 asks 6 were done; 264 were refused, no request being open. Each took the coordinator some minutes:
17.6 hours in all, and `bed-wait` went from 8 hours to 41 (+33.7 and +32.1). **An ask that is refused still costs a look, and one person
arranges every bed.**

The report gives **no interval**, because the arm keeps what it learns from one run to the next (`state: {mode: within-trial}`): such runs are not independent. An
arm that is to show anything needs `state: {mode: none}`.

## 4. What one day and two seeds can show

`scripts/what_one_day_shows.py`. The judge's interval over two seeds is the mean difference ± 9.0 times the standard deviation of the two differences. **So two seeds
show a difference only if they agree to within about 15%.** The last column is the difference that would usually be needed, from how far the
pairs of five seeds spread. For scenario 5 the two rules above asked for nothing that was done in any one-day run, so the spread is taken from two blunt scripts that act:
*look at everyone* (scenario 1, `s1_look_at_everyone.py`) and *ask about every open thing* (scenario 2, `s2_one_hold.py`). A system that works on
beds would spread them more, so read scenario 5's as **at least**.

Demonstration, one settled day.

| Measure | A day holds | Between seeds (SD) | Two seeds would need |
|---|---|---|---|
| **Scenario 5** `bed-wait`, hours | 67 | 93 | 20 or more |
| `wait-emergency-to-ward`, hours | 9.9 | 7.1 | 17 or more: more than there is |
| `wait-into-critical-care`, hours | 54 | 91 | 14 or more |
| `usable-bed-idle`, bed-hours | 14 | 9.4 | 15 or more: more than there is |
| `wrong-ward-days`, bed-days | 4.1 | 4.0 | 2.4 or more |
| `moves` | 0 | 0 | any: there are none unless asked for |
| **Scenario 2** `discharges` | 20 | 7 | 10 |
| `fit-to-gone`, hours | 22 | 12 | 18 |
| `fit-days`, bed-days | 23 | 9 | 4.4 |
| `left-with-signs-out`, share | 0.16 | 0.11 | 0.24: more than there is |
| `came-back` | 0 | 0 | cannot: nobody has had time to |
| **Scenario 1** `serious-episodes`, per 1,000 | 6.8: none to two patients | 7.1 | – |
| `sign-to-response`, hours | 3.7 | 1.4 | 8.4: more than there is |
| `unplanned-critical-care`, `harm-assumed`, per 1,000 | 2.9; 6.8 | 6.6; 7.1 | 58: many times what there is |
| **Shared** `coordinator-time`, hours | 7.7 | 2.4 | 1.1 or more |
| time asked for, any staff | 0 | 0 | shown when an arm asks for much the same in both |

What five seeds did show over the one day, against the same day untouched: *look at everyone*, its own cost (317 hours of nursing) and more calls, and nothing for a patient; *ask about
every open thing*, 2.6 more patients gone and 3 hours asked for. The calibrated set-up gave the same two pictures.

**A one-day, two-seed trial shows that a system runs, what it asks, what is refused, and what it costs. It can show a large change
in how much waiting there is. It cannot show that patients are safer, nor a gain of the size the blunt scripts get.** For that: a week, and five seeds.

## Runs

`hospital-week-beds` and `hospital-week-beds-demonstration`, build `0.12.1+e187bcb7b6002640`. Raw runs are not kept in the repository.
