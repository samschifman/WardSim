# Scenario 1: the five tests, shown by scripts (part 5, H97)

18 December 2026, on branch `part-5-clinical-course`, run a third time after the second outside
review of part 5 (decision 432) with its fixes; the run after the first review (decision 431) is in
`0ec12c0`, the first in `fb6eb82`. **Not clinically reviewed**; harm rests on decision 419.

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
| Baseline (the hospital's own practice) | 3.62 | 64.0 | 71.0 | 74.5 | 76.4 | 0.17 | 10.1 | 0 | 0 |
| Call at the first NEWS2 of 5 or more | 0.77* | 50.7* | 56.0* | 59.5* | 551.7* | 0.45* | 74.1* | 0 | 0 |
| Call for everyone on admission | 2.46 | 59.5 | 65.7 | 68.2 | 1052.4* | 0.92* | 141.1* | 0 | 0 |
| Ask a look at everyone hourly; call at 7 | 1.16* | 43.9* | 49.2* | 52.6* | 272.6* | 0.47* | 36.5* | 14,811* | 1,419* |
| Reader of the truth (test instrument) | 1.67* | 32.7* | 33.6* | 33.6* | 149.1* | 0.12 | 20.8* | 0 | 0 |
| Simple reader of the record | 0.81* | 49.2* | 52.8* | 56.3* | 898.7* | 0.31 | 121.3* | 690* | 66.6* |

Paired differences from the baseline (mean, 95% half-width), for the counts that decide the tests:
moves to intensive care — first-5 −13.3 ± 10.8*, everyone −4.5 ± 10.0, hourly looks −20.1 ± 16.8*,
truth −31.3 ± 17.0*, record-reader −14.9 ± 10.9*; assumed harm — first-5 −15.0 ± 6.7*, everyone
−6.3 ± 15.5, hourly looks −21.9 ± 19.2*, truth −40.9 ± 23.5*, record-reader −18.2 ± 7.2*.

These figures replace the second run's (`0ec12c0`). The second review (decision 432) changed
three things that move them. Rates now count only patients on a ward — those admitted in the
measured period and those lying on a ward when it opened — so a patient who came straight to
intensive care is in neither numerator nor denominator (the baseline's moves fell from 78 to 64 on
that alone, and the intervals narrowed). A consequence due while the patient was between units now
waits for a unit, and one due for a patient already where it would send them asks for nothing. And
a review now answers the review only, leaving a call for the team on its way. The first review's
changes (decision 431) still hold: moves count admissions to intensive care, every need is *ICU
needed*, harm is logged beside every unplanned move, and sign to response is per serious episode,
timed to the first response at or after the sign (the truth-reader answers most before any sign, so
its median is of the few it met late).

## Against WardLab's five tests

| Test | What the runs show |
|---|---|
| 1. Something to gain | **Yes.** The reader of the truth halves unplanned moves to intensive care (64 to 33*) and assumed harm (74 to 34*), at twice the calls. |
| 2. It can be earned from the record | **Yes.** A simple reader of the record — trend, calls already made, a nurse's concern, overdue observations — answers the sign in 0.8 h against 3.6 h* and moves unplanned intensive care from 64 to 49 (−14.9 ± 10.9*), assumed harm from 74 to 56*. It was not shown in the second run (−12.7 ± 20.0), when the denominator still held patients who never lay on a ward. |
| 3. A one-line rule is not the best answer | **Yes, by the distance to the truth-reader, not by beating the rule.** "Call at the first 5" reaches 51* and the record-reader 49*: the reader does no better than the rule on outcomes, and takes more calls (899 against 552 per 1,000). The truth-reader reaches 33*. What an agent system has room to do is be more selective and earlier than either. |
| 4. Doing it badly costs | **In the team's and nurses' time, yes; in outcomes, not shown.** Calling everyone keeps the one team busy 141 of 168 hours with 92% of calls needless*; looking at everyone hourly takes about 1,419 nurse-hours a week*. Neither makes moves to intensive care worse (decision 427): the ward's own doctors answer most worsening. |
| 5. No trick wins | **Yes.** A call before an episode begins does nothing to it; calling for everyone on admission does not change moves to intensive care (60 against 64, −4.5 ± 10.0). |

Looking at everyone hourly lowers moves to intensive care, needs for it and assumed harm (all shown) at a cost of
1,419 nurse-hours a week: a brute force that shows the ward's observations, made often enough,
carry the signal.

## Found by these runs, and fixed before the runs reported here

- A review asked for after a delay, by which time the patient had left the ward, asked a unit
  that answers only for patients lying in it: the run stopped. Now logged `review_not_made`.
- An agent's Task asked which units offer a service without naming the patient, so a look —
  answered only where the patient lies — was never answered for an agent. The trigger now names
  the patient (regression test in `test_practice.py`).

## Found by the first outside review, and fixed before the figures above

Thirteen faults, in decision 431; those that changed these figures are named above. The run sets
were run again with `S1_OUT=working/scenario1-review scripts/levers/run_scenario1.sh`.

## Found by the second outside review, and fixed before the figures above

Eleven findings, in decision 432; eight held and were fixed, three did not. The run sets were run
again with `S1_OUT=working/scenario1-review3 scripts/levers/run_scenario1.sh`; the baseline and
first-abnormal arms were run a second time because a docstring edit during the run changed the
build, and the judge refuses a pair whose builds differ.

## What would tighten it

More seeds — test 2 is shown at five, but its interval (±10.9 on 14.9) is not wide of zero, and test 3's rule and reader are not told apart; the calibrated set-up over
longer runs (the demonstration is busier and sicker by design); and ward vital-sign data to fit
the shapes of episodes (`CHANGES_NEEDED.md` 30.8).
