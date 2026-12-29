# H110–H114: does asking do anything? The two acceptance scripts

Run 29 December 2026: `hospital-week-wards`, fourteen days' warm-up, one week, seeds 1 to 5, each against the same week with
nothing attached. The scripts (`scripts/levers/s2_*.py`) are fixed rules that prove the hospital's mechanism. **They
are not agents and not anybody's test arms.** Not clinically reviewed.

## 1. Asking for one outstanding thing, for one patient

`s2_one_hold.py` with `most: 1`: one request that a ward nurse ring round about one open hold.

| | Specialist's advice came | The patient left |
|---|---|---|
| Seed 1, nothing asked | hour 345.9 | hour 349.5 |
| Seed 1, asked at hour 337.0; the nurse took 20 minutes | **344.4** | **345.8**, 3.7 hours sooner |
| Seed 2, nothing asked | hour 344.6 | hour 347.1 |
| Seed 2, asked at hour 337.0 | 344.6 | 347.1, no change |

Asking brings a wait forward when there is a queue to go to the front of. In seed 2 it cost a nurse's time and gave nothing.

## 2. Asking for every open thing, for everybody

The same script with no limit. Mean of five seeds, with the paired difference and its 95% interval.

| | Nothing attached | Asking | Difference |
|---|---|---|---|
| `fit-to-gone`, hours, median | 15.6 | 13.9 | −1.7 (±1.1) |
| `fit-days`, bed-days | 129 | 114 | −15 (±7) |
| Patients leaving in the week | 139 | 144 | +5.6 (±3.9) |
| Nurses' time asked for, hours | 0 | 14.5 | +14.5 (±1.5) |

Nothing else in `scenario-2` was shown to move, and nothing in `scenario-1`.

## 3. Asking every doctor about every patient, every day

`s2_send_everyone.py` was meant to send people home too soon and show them coming back. **It did not show that in a week, and
the reason is worth knowing.**

| | Nothing attached | Asking | Difference |
|---|---|---|---|
| Care called done early, a week | 13.8 | 30.2 | up on every seed |
| Doctors' time asked for, hours | 0 | 162 | +162 (±19) |
| `fit-to-gone`, hours, median | 15.6 | 26.1 | +10.5 (±11.4), not shown |
| `fit-days`, bed-days | 129 | 182 | +52 (±58), not shown |
| `left-with-care-to-do` | 3.4% | 4.6% | +1.2 points (±1.8), not shown |
| `came-back`, per 100 leaving | 0.9 | 0.8 | not shown |

- **It uses up the doctors.** 162 hours a week goes on visits, and from being told they can go to leaving takes patients
  a median of 19 hours in place of 6. The likely link is the order, which waits for the same doctors.
- **By the time patients leave, their care has mostly caught up**, so few more leave too soon.
- **A week could not have shown returns anyway**: about one a week (`paper-check.md`).

**So the link from leaving too soon to coming back was tested by itself**, in the same hospital with no record and nothing attached: 28 days from empty, seeds 1 to 3, with
doctors never calling care done early, and doing so whenever it was within a day of its end.

| Three seeds together | Never early | Always early |
|---|---|---|
| Left | 1,459 | 1,492 |
| Left with care still to have | 0 | 513 |
| Came back | 11 (4, 6, 1) | 31 (13, 10, 8) |
| … because care was cut short | 0 | 23 |
| … with a sign that was out as they left, or an episode that went on | 11 | 8 |

About one in twenty-two of those sent home up to a day early came back for it. The chance is an assumption
(`p6_too_soon_return_per_day`), so this shows that the mechanism works, not how often it happens in life.
