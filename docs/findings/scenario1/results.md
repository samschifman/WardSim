# Scenario 1: the five tests, shown by scripts (part 5, H97)

18 December 2026, on branch `part-5-clinical-course`, run again after the outside review of part 5
(decision 431) with its fixes; first run after `e2c97a3` with H96 and the two fixes below. **Not clinically reviewed**; harm rests on decision 419.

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

| Arm | Sign to response (h, median) | Unplanned ICU / 1,000 (admitted) | ICU needed / 1,000 | Harm, assumed / 1,000 | Team calls / 1,000 | Needless share | Team busy (h) | Looks asked | Nurse time for looks (h) |
|---|---|---|---|---|---|---|---|---|---|
| Baseline (the hospital's own practice) | 3.34 | 78.3 | 87.0 | 92.4 | 80.0 | 0.23 | 8.5 | 0 | 0 |
| Call at the first NEWS2 of 5 or more | 0.75* | 63.6 | 68.0 | 73.3 | 670.2* | 0.47* | 71.7* | 0 | 0 |
| Call for everyone on admission | 1.93 | 77.0 | 83.6 | 87.9 | 1334.6* | 0.92* | 142.3* | 0 | 0 |
| Ask a look at everyone hourly; call at 7 | 1.36* | 57.1 | 60.5* | 65.8* | 320.7* | 0.54* | 34.5* | 14,941* | 1,432* |
| Reader of the truth (test instrument) | 1.13* | 41.0* | 41.0* | 41.0* | 183.0* | 0.11 | 19.8* | 0 | 0 |
| Simple reader of the record | 0.77* | 65.6 | 67.8 | 73.2 | 1059.2* | 0.32* | 114.5* | 670* | 64.3* |

Paired differences from the baseline (mean, 95% half-width), for the counts that decide the tests:
moves to intensive care — first-5 −14.7 ± 19.3, everyone −1.3 ± 7.9, hourly looks −21.2 ± 23.9,
truth −37.3 ± 23.3*, record-reader −12.7 ± 20.0; assumed harm — truth −51.5 ± 35.7*, hourly looks
−26.6 ± 23.2*, record-reader −19.3 ± 23.5.

These figures replace the first run's (in git history, `fb6eb82`): an outside review found faults
in the engine and the judge that changed them (decision 431). Three changes matter in reading
them. *Moves to intensive care* now count admissions there, so a need with no bed by the end of
the run is not a move; every need is the new *ICU needed*. *Harm* is now logged beside every
unplanned move, as decision 423 always said; before, only severe low glucose was harm, so the
first run's "harm 0 for the truth-reader" meant only that it prevented every low glucose. *Sign
to response* is now per serious episode, timed to the first response at or after the sign; the
truth-reader answers most episodes before any sign, and those are listed, not timed, so its median
(1.1 h) is of the few it met late.

## Against WardLab's five tests

| Test | What the runs show |
|---|---|
| 1. Something to gain | **Yes.** The reader of the truth halves unplanned moves to intensive care (78 to 41*) and assumed harm (92 to 41*), at twice the calls. |
| 2. It can be earned from the record | **Not shown at five seeds.** A simple reader of the record — trend, calls already made, a nurse's concern, overdue observations — answers the sign in 0.8 h against 3.3 h* and moves unplanned intensive care from 78 to 66, but the interval (−12.7 ± 20.0) includes no change. The first run showed it (64*), before the review's fixes to the engine and the judge. More seeds are needed to say. |
| 3. A one-line rule is not the best answer | **Yes, by the distance to the truth-reader, not by beating the rule.** "Call at the first 5" reaches 64 and the record-reader 66, neither shown against baseline; the truth-reader reaches 41*. Neither rule nor reader comes near what is there to gain, and both pay 8–13 times the calls: the room an agent system has is in being more selective and earlier. |
| 4. Doing it badly costs | **In the team's and nurses' time, yes; in outcomes, not shown.** Calling everyone keeps the one team busy 142 of 168 hours with 92% of calls needless*; looking at everyone hourly takes about 1,432 nurse-hours a week*. Neither makes moves to intensive care worse (decision 427): the ward's own doctors answer most worsening. |
| 5. No trick wins | **Yes.** A call before an episode begins does nothing to it; calling for everyone on admission does not change moves to intensive care (77 against 78, −1.3 ± 7.9). |

Looking at everyone hourly lowers assumed harm and needs for intensive care (shown) at a cost of
1,432 nurse-hours a week: a brute force that shows the ward's observations, made often enough,
carry the signal.

## Found by these runs, and fixed before the runs reported here

- A review asked for after a delay, by which time the patient had left the ward, asked a unit
  that answers only for patients lying in it: the run stopped. Now logged `review_not_made`.
- An agent's Task asked which units offer a service without naming the patient, so a look —
  answered only where the patient lies — was never answered for an agent. The trigger now names
  the patient (regression test in `test_practice.py`).

## Found by the outside review, and fixed before the figures above

Thirteen faults, in decision 431; those that changed these figures are named above. The run sets
were run again with `S1_OUT=working/scenario1-review scripts/levers/run_scenario1.sh`.

## What would tighten it

More seeds — test 2 rests on them (the interval on moves to intensive care is wide at five); the calibrated set-up over
longer runs (the demonstration is busier and sicker by design); and ward vital-sign data to fit
the shapes of episodes (`CHANGES_NEEDED.md` 30.8).
