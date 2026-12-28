# Progress, part 6

Plan: [`history/plans/DEVELOPMENT_PLAN_PART6.md`](./history/plans/DEVELOPMENT_PLAN_PART6.md). Stage A
(H99 to H103) is on the branch `part-6a-foundations`, cut from `main` at 0.10.2 (`1371b9c`); stage B is
not started. Decisions from 462 (`DECISIONS.md` §39), assumptions from 313, `CHANGES_NEEDED.md` §35.

## Summary

| Phase | Status | Checkpoint commit |
|---|---|---|
| H99 | done | H99–H100 commit |
| H100 | done | H99–H100 commit |

## H99 — Start, and four checks

Findings, with their scripts, in `docs/findings/part6/`. The plan was written by reading 0.10.2 with
nothing run. Does each check change it?

| Check | Result | Does the plan change? |
|---|---|---|
| 1. A patient's course across arms | Arrival-begun episodes: 269 and 270 the same to the second, none moved; the 4 and 5 in one arm only are patients who had left by the onset. Exposure-begun: 4 of 14 moved in each trial | No. No fault |
| 2. Does it settle | Calibrated: yes, with fourteen days. **The demonstration: at no warm-up; intensive care is full and the emergency queue grows without end** | **Yes, and further than it allowed for**: the calibrated arrivals alone were not enough; the settled demonstration has twice, not three times, the episodes (decision 464) |
| 3. How scarce | Neither the team nor a ward's nurse is waited for: 0 of 53 calls in six settled calibrated weeks found both responders busy, and a nurse has about three patients | Not stage A. **For stage B, yes**: rationing the team rations nothing anyone queues for |
| 4. Who asked | Every request an attached system wrote gives its writer back, 32 of 32 and all 553 of the agents' | No. The judge ties later steps by case, since they carry no cause |

**Where the plan was wrong**, or read more into the code than is there:

- §2.5: "every entry it causes carries that write's `seq`". The request does; none of its steps does.
- §2.2: the team's "fixed 30-minute attendance". In the logs an attendance has a median of 34 to 35
  minutes, near the register's sourced 35.
- §6 and `SCENARIO_1.md`: "about 30 response-team calls per 1,000 ward admissions" is the register's
  target, not what the calibrated set-up does. See check 3: 59 per 1,000 patients admitted in the week.
- §6: "WardLab can try `run.warmUp: 14d` on 0.10.2 today". On the demonstration that makes it worse:
  the emergency queue has longer to grow. Withdrawn.
- §2: only the demonstration was expected to be still filling after three days. The calibrated set-up is
  too.
- §6: a settled week was expected to put ward nurses "near one to five". They look after about three.
- H102: "about 1 GB of memory a stack". Measured on two running stacks: 1.7 and 2.2 GB, nearly all
  of it the FHIR server.
- H102: refuse a declaration whose keys are at one fixed path. `ward-watch`, named there as the
  supported form, declares exactly that, and so does this repository's sample (decision 467).

**Order.** H100's code was written while check 2's runs were going, before the findings files were.
Checks 1 and 4, which H100 rests on, had been run by then.

## H100 — A judgement that names its cases

Built: scenarios found by name (decision 462); the case detail (463); `JUDGE.md`, *What a scenario's
cases say*, its example made and checked by a test.

**Acceptance.**
- Scenario 1's judgement of WardLab's kept pairs carries the new detail: yes, both (rule, and agents).
- Every measure equals 0.10.2's: yes, eleven of eleven in both, to the last digit, with each case's old
  fields. A 0.10.2 judgement still loads (a test, on one its own code wrote).
- `make schema`: run.

**Found on the way** (`CHANGES_NEEDED.md` 35.1): a patient waiting for intensive care can be sent home
by the ward and be "admitted" to intensive care hours later. It is counted among the unplanned moves: 10
of 75 cases in the baseline and 5 of 59 with the agents. In 0.10.x and here; a fix would change shipped
runs, so it is for stage B.
