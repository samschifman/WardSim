# H105: the paper check — what a week holds, and what five seeds can show

Written 29 December 2026. **This is arithmetic about the hospital. It does not say whether a rule, or a system of
agents, would do better than the hospital, and nothing in the model was set by asking that.** Not clinically
reviewed.

The plan put this check before the building. It was worked out twice: from the rates H104 found, to fix the design
(decisions 472 to 485), and again from the hospital as built, which is what stands here. Set-ups: `hospital-week-wards` and
its demonstration, fourteen days' warm-up, one week measured, seeds 1 to 5, nothing attached.
Scripts: `scripts/wards_week.py`, `scripts/what_five_seeds_show.py`.

## Scenario 1: patients getting worse on a ward

| In a week, mean of five seeds | Sourced rates | Demonstration |
|---|---|---|
| Patients on a ward at some time | 254 | 253 |
| Serious episodes | 7.6 (4–10) | 12.2 (10–14) |
| Response-team calls the hospital makes itself | 7.4 (4–11) | 10.6 (3–28) |
| Unplanned moves to intensive care | 5.0 (1–7) | 7.8 (6–9) |
| Harm (assumed) | 6.0 (3–8) | 9.4 (8–12) |

- **What the hospital does with them now.** Of 36 first signs in the five weeks, 19 had somebody come afterwards, at a
  median by seed of 2.7 hours; 16 had nobody; one had been seen before the sign.
  In the demonstration 25 of 65 had somebody, and 40 nobody.
- **There are few cases.** Seven or eight serious episodes a week is what sourced rates give a hospital of 172 ward
  beds. The demonstration has about 1.6 times as many, and is labelled so. What makes it bigger is sicker patients, not more of them.

## Scenario 2: getting home

| In a week, mean of five seeds | Sourced rates | Demonstration |
|---|---|---|
| Patients leaving | 139 (118–164) | 138 (118–160) |
| Bed-days spent fit to go | 129 (106–153) | 130 (113–153) |
| Gone a day or more after being fit | about 20 | about 19 |
| Waits for something with a name: therapy, advice | 42 | 41 |
| Waits on somebody outside: insurer, facility, family | 20 | 18 |
| Left with a sign out of its limits | about 22 | about 23 |
| Left with care still to have | about 5 | about 5 |
| Came back within the week | 1.2 (0–2) | 2.4 (1–3) |

- **What the hospital does with them now.** A doctor says on the morning round that a patient can go. What is in the way
  is then asked for, once, and nobody chases it (decision 481, an assumption).
- **Everybody leaving is a case**, so a week holds plenty. **Returns are the exception**: about one a week at
  sourced rates, half of them after the fourth day. A week cannot say whether a system sends people home too soon by counting
  returns. `left-with-signs-out` and `left-with-care-to-do` say it sooner.

## What five seeds can show

The second column is how well five weeks know the hospital's own figure: the half-width of a 95% interval, as a share of the mean. The
last is what a trial faces: the half-width of the *paired* difference between two arms, taken from the
acceptance arm that chases what patients wait for (`scripts/levers/s2_one_hold.py`). A smaller difference than that would not be shown.
Pairing helps where patients are not touched; how much depends on the system attached, so take the last column as a guide only: that arm barely touches
scenario 1, and in the arm that asks every doctor every day `harm-assumed` is known only to ±5.5, not ±2.

| Measure | Hospital's own, mean | Known to within | Paired difference known to within |
|---|---|---|---|
| **scenario-1** | | | |
| `sign-to-response` (hours, median) | 2.7 | ±74% | ±0.83 (±31%) |
| `unplanned-critical-care` (per 1,000 ward admissions) | 19 | ±57% | ±2 (±10%) |
| `harm-assumed` (per 1,000 ward admissions) | 24 | ±42% | ±2 (±9%) |
| `team-calls` (per 1,000 ward admissions) | 29 | ±48% | ±8.8 (±30%) |
| `team-calls-needless` (share of calls) | 0.37 | ±31% | ±0.15 (±41%) |
| **scenario-2** | | | |
| `fit-to-gone` (hours, median) | 16 | ±10% | ±1.1 (±7%) |
| `fit-days` (bed-days) | 129 | ±18% | ±6.8 (±5%) |
| `left-with-signs-out` (share of discharges) | 0.16 | ±22% | ±0.017 (±11%) |
| `left-with-care-to-do` (share of discharges) | 0.034 | ±89% | ±0.0086 (±26%) |
| `came-back` (per 100 discharges) | 0.91 | ±94% | ±0.35 (±38%) |
| `before-noon` (share of discharges) | 0.21 | ±31% | ±0.066 (±31%) |
| `ward-bed-wait` (hours, median) | 0.34 | ±9% | ±0.011 (±3%) |

## What this means for whoever attaches a system

This is the note for WardLab.

1. **Scenario 1 on sourced rates has seven or eight serious episodes a week.** Five weeks hold 38. A difference in harm or in
   unplanned moves has to be large to be shown. Use the demonstration, or more seeds, and say which.
2. **Scenario 2 has cases enough in a week** for time from fit to gone and for days spent fit. It does not for returns.
3. **`fit-days` moves with how many patients there are; `fit-to-gone` with how the night falls.** Read both.
4. **About a third of the named waits are outside the hospital and cannot be hastened by asking.** Therapy, advice and
   medicines can.
5. **The hospital does not chase.** A system that does is compared with a hospital that does nothing. No source
   says how often a real one does.
6. **Both scenarios are always there.** Nothing switches one off: a trial names those it is judged on.
7. **Asking for many looks no longer draws out concern**, and the words of a note have changed.
8. **The cost of asking** is in `shared`, once for both scenarios: the time of nurses, doctors and the response team, and beds.
