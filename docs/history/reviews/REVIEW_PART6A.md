# Part 6, stage A — foundations: hand-over for the review

Built 28 December 2026 on `part-6a-foundations`, from `main` at 0.10.2 (`1371b9c`), in two local commits
(H99–H100, H101–H103), with a third for the fixes after the review (§4). **Nothing is pushed, merged or tagged, and the version number is unchanged.** The
plan is `plans/DEVELOPMENT_PLAN_PART6.md` §3; each phase's acceptance is in `docs/PROGRESS.md`; decisions
462–469 (`DECISIONS.md` §39); assumptions from 313; findings in `docs/findings/part6/`.

## 1. What was built

- **Four checks, run** (H99): a patient's course across arms; whether a set-up settles; how scarce the
  team and the ward's nurses are; whether an act's asker can be recovered.
- **A judgement that names its cases** (H100), and scenarios the judge finds by name.
- **Two settled set-ups** beside the shipped ones (H101), with a slow test that the week is level.
- **Seeds side by side in a trial** (H102): one stack a lane.
- **What is the same for a patient in every arm** (H103), published with figures and held by a test.

## 2. What to look at first

1. **Decision 467 departs from the plan**: keys at a fixed path are allowed with lanes when an `up` hook
   makes them once a trial. Refusing them would have refused `ward-watch`.
2. **The demonstration never settles, and the plan's answer to that was not enough** (check 2, decision
   464). Intensive care is full and the emergency queue grows without end; with the calibrated arrivals
   it still does not clear. The settled one has twice, not three times, the calibrated chance of a serious
   episode. **This was the choice to confirm; Sam confirmed it on 29 December 2026.** The first reading, from the wards alone, missed all of
   it; a slow run gave it away.
3. **The calibrated set-up calls the team about twice as often as the guide said** (check 3;
   `CHANGES_NEEDED.md` 35.2). Nothing was tuned.
4. **An existing fault, not fixed** (35.1): patients sent home while waiting for intensive care, then
   "admitted" to it. About one in ten unplanned moves is such a patient.
5. **The scarcity WardLab asked about is not there** at either set-up: see check 3 before stage B
   builds on it.

## 3. What was not done or not checked

- Two lanes were run on real stacks with the repository's sample system, not with `ward-watch`, nor for a
  week, nor with a model behind it.
- A crash was made on real stacks and resumed with one lane; resuming with two is held by a unit test.
- Why patients wait for a ward bed with a third of the beds empty (35.3), and why a run slows with a long
  queue (35.5), were not traced.
- The measures of WardLab's kept trials were compared; no trial of WardLab's was run again.
- Nothing clinical was reviewed by a clinician; no number was tuned.
- `make test-integration` was not run: it empties a FHIR server it is given.

## 4. The review, and what was fixed after it

A review of the branch at `f790609` found nothing important, and two minor faults in the judge's case
detail. Both were confirmed first by a test that failed, then fixed. **No measure changes**: WardLab's
two kept pairs, judged again, give every measure and every case as `f790609` did, and the eleven
measures 0.10.2 gave.

1. **An act could be reported as finished while part of its work had not begun.** `finished` was taken
   from the steps already begun. Now it is given only when no step of the act's case is left to do; a step
   cancelled before it began holds nothing open (`Casework.act`, decision 463, `JUDGE.md`). Every act of
   the shipped content is one step, so no judgement made so far said it wrongly.
2. **Scenario 1 stopped with a bare `StopIteration` when its data's `acts` left out the response
   service.** The data is now refused as it is read, naming the field, if `acts` leaves out the response
   or the request service, and `acts` has no default (decision 463).

Found on the way, not fixed: `CHANGES_NEEDED.md` 35.6, an act's outcome in words assumes one step.

**Checks.** `make ci`, run whole and once with the fixes in: it passed, with 1,266 Python tests and 152
of the viewer's. The two slow files of stage A (`content/tests/test_level_week.py`,
`content/tests/test_same_course_in_every_arm.py`) were run and passed before `f790609` was committed.
They were not run again: they do not use the judge, and `engine/`, `services/` and `content/` have not
changed since. The rest of the slow tier was not run.

The reviewer read the branch and ran nothing, and did not read `docs/findings/part6/scripts/` or
`judge/tests/fixtures/scenario-1-by-0.10.2.json`: **those are still unreviewed**.
