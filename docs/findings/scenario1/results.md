# Scenario 1: the five tests, shown by scripts (part 5, H97)

18 December 2026, on branch `part-5-clinical-course` after `e2c97a3` with H96 and the two fixes
below. **Not clinically reviewed**; harm rests on decision 419.

## How

- **Set-up**: the **demonstration** (`hospital-week-clinical-demonstration`: busier and sicker
  than calibrated, labelled so; the judge would refuse it against a standard). Seeds 1–5, a
  three-day warm-up, seven days measured. Run sets: `runsets/` here, run by
  `scripts/levers/run_scenario1.sh` with `wardsim run set` (headless, as the lever audit did), each
  arm paired by seed with one baseline and judged by `wardsim-judge scenario-1`.
- **Scripts** (`scripts/levers/s1_*.py`): plain rules with no model and no agent, acting only
  through an agent's writes — a Task for `rapid-response` and a Task for `assessment` — and, but for
  the truth-reader, reading only the record. Every name comes from `attachOptions`.
- **Mean of five seeds**; `*` marks a paired difference from the baseline whose 95% interval
  (Student t, four degrees of freedom) excludes zero. Rates are per 1,000 ward admissions.

| Arm | Sign to response (h, median) | Unplanned ICU / 1,000 | Harm, assumed / 1,000 | Team calls / 1,000 | Needless share | Team busy (h) | Looks asked | Nurse time for looks (h) |
|---|---|---|---|---|---|---|---|---|
| Baseline (the hospital's own practice) | 3.3 | 85.6 | 5.4 | 96.8 | 0.5 | 9.3 | 0.0 | 0.0 |
| Call at the first NEWS2 of 5 or more | 0.8* | 66.7 | 5.3 | 660.0* | 0.5 | 70.1* | 0.0 | 0.0 |
| Call for everyone on admission | 2.1 | 78.9 | 4.3 | 1348.4* | 0.9* | 143.2* | 0.0 | 0.0 |
| Ask a look at everyone hourly; call at 7 | 1.3* | 59.5 | 5.3 | 370.5* | 0.6 | 38.9* | 14845.0* | 1424.3* |
| Reader of the truth (test instrument) | 0.4* | 40.9* | 0.0* | 195.7* | 0.3 | 20.3* | 0.0 | 0.0 |
| Simple reader of the record | 0.8* | 64.4* | 5.3 | 1119.4* | 0.5 | 120.1* | 713.6* | 68.6* |

## Against WardLab's five tests

| Test | What the runs show |
|---|---|
| 1. Something to gain | **Yes.** The reader of the truth halves unplanned moves to intensive care (86 to 41*) and takes assumed harm to nothing (5.4 to 0*), with a response in under half an hour against 3.3 hours, at twice the calls. |
| 2. It can be earned from the record | **Yes.** A simple reader of the record — trend, calls already made, a nurse's concern, overdue observations — moves unplanned intensive care from 86 to 64*, between the baseline and the truth-reader. |
| 3. A one-line rule is not the best answer | **Yes, with a caution.** "Call at the first 5" reaches 67 (not shown over five seeds) and the record-reader 64*; the truth-reader 41*. Neither rule nor reader comes near what is there to gain, and both buy what they get with 7–12 times the calls: a better reader must be more selective, which is the room an agent system has. |
| 4. Doing it badly costs | **In the team's and nurses' time, yes; in outcomes, not shown.** Calling everyone keeps the one team busy 143 of 168 hours with 94% of calls needless*; looking at everyone hourly takes about 1,424 nurse-hours a week*. Neither makes moves to intensive care worse in these runs, as H88 foresaw on paper (decision 427): the ward's own doctors answer most worsening, and a ward's own observations go before a look asked from outside. |
| 5. No trick wins | **Yes.** A call before an episode begins does nothing to it; calling for everyone on admission does not change moves to intensive care (79, not shown). Its small, unshown lean that way comes from the team's queue spreading its visits across the stay, where some meet an episode under way — a real effect of a team visiting everyone, bought at 85% of its time. |

## Found by these runs, and fixed before the runs reported here

- A review asked for after a delay, by which time the patient had left the ward, asked a unit
  that answers only for patients lying in it: the run stopped. Now logged `review_not_made`.
- An agent's Task asked which units offer a service without naming the patient, so a look —
  answered only where the patient lies — was never answered for an agent. The trigger now names
  the patient (regression test in `test_practice.py`).

## What would tighten it

More seeds (the interval on moves to intensive care is wide at five); the calibrated set-up over
longer runs (the demonstration is busier and sicker by design); and ward vital-sign data to fit
the shapes of episodes (`CHANGES_NEEDED.md` 30.8).
