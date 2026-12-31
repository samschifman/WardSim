# Progress, part 6

Plan: [`history/plans/DEVELOPMENT_PLAN_PART6.md`](./history/plans/DEVELOPMENT_PLAN_PART6.md). Stage A
(H99 to H103) was built on the branch `part-6a-foundations`, cut from `main` at 0.10.2 (`1371b9c`), and
released as 0.11.0 on 29 December 2026; stage B (H104 to H117) was built on `part-6b-wards-and-home`, cut from 0.11.1, and released as 0.12.0 on 29 December 2026. Decisions from 462 (`DECISIONS.md` §39), assumptions from 313, `CHANGES_NEEDED.md` §35.

## Summary

| Phase | Status | Checkpoint commit |
|---|---|---|
| H99 | done | `c8f4bd0` |
| H100 | done | `c8f4bd0` |
| H101 | done | H101–H103 commit |
| H102 | done | H101–H103 commit |
| H103 | done | H101–H103 commit |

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

## H101 — A set-up that has settled

Built: `hospital-week-clinical-settled` and `hospital-week-clinical-demonstration-settled` (decision
464), the second on a new population, `level-weeks.json` beside them, a slow test, and in `SCENARIO_1.md` which manifest for what with
the census and scarcity tables.

**Acceptance.**
- Six seeds each, start to end of the week: the wards 102 to 108 and 102 to 107; the emergency department
  15 to 13 and 18 to 16. The slow test holds both on seeds 1 to 3, and passes: ten minutes for each set-up, six processes at once, so
  it has its own time limit in place of the ten minutes that stop a hung test.
- **The plan's course for a demonstration that cannot settle was run and was not enough**: with the
  calibrated arrivals and three times the episodes, intensive care stays full (11.6 of 12) and the
  emergency department ends about 35 patients higher in two seeds of six. Twice the episodes settles.
- The first reading of the runs, from the wards alone, said the demonstration was nearly level. It was
  wrong; one run ten times slower than the rest led to the queue.

## H102 — Seeds side by side

Built: `stack.managed.lanes` (decisions 465–468); `TRIALS.md`, *Seeds side by side*. Also the log's
lines are flushed, WardLab's item 25.

**Acceptance**, on real stacks with the repository's sample system, seeds 11 to 14, two days after a
two-day warm-up:
- **Four seeds on two lanes give the same judgement as on one, to the digit**: every value of the
  report's judgement is equal but the bundles' paths and digests. The hospital's own log of all four
  runs is the same entry for entry (74,478 to 78,286 entries a run). The two trials took 10 and 15
  minutes, with other work on the machine.
- Both stacks were up side by side: 1.7 and 2.2 GB of memory.
- **A crash.** The runner was killed (`kill -9`) with a run in hand on each of two lanes, and resumed
  with **one** lane. It took down the second lane's stack, settled both unfinished runs as
  `interrupted`, made both again and judged. The hospital's own log of each run (74,478 and 77,324
  entries, one of the two made on lane 2 the first time) is the same entry for entry as the same seed's
  in the two-lane trial, but for the number the FHIR server gave each request. Two lanes resuming on
  two is held by a unit test, not done on real stacks.
- **What a killed runner leaves**, as before lanes: the attached system's own processes, which it
  started, go on. Here one of two exited by itself; the other was stopped by hand.

The simulation digest of a run with a system attached differs between two makings of it: it covers
request ids, trace ids and the record server's numbers. The baselines' do not.

## H103 — What is published about the arms, and the close

Built: `SCENARIO_1.md`, *What is the same for a patient in every arm, and what is not*, with the wrong
sentence corrected; the regression test on the clinical content (decision 469).

**Acceptance.** Documents, decisions 462–469, assumptions 313–319, `CHANGES_NEEDED.md` §35, the
changelog and the hand-over are written; the parts of `make ci` were run
apart and at once, all green (licences, links, lint, types, the fast Python suite with the shipped runs'
digests unmoved, and 152 UI tests). `make schema` run. The version number is unchanged.

## After the review of stage A

The review found nothing important and two minor faults in the judge's case detail; both are fixed, with
tests, and no measure changed (`history/reviews/REVIEW_PART6A.md` §4; decision 463; `CHANGES_NEEDED.md`
35.6 is new). `make ci` was run whole and passed.

**Before the release** the whole slow tier was run and passed: 22 tests in twenty minutes, half of it the
two level weeks. Sam confirmed decision 464.


# Stage B

Built on `part-6b-wards-and-home`, cut from `main` at 0.11.1 (`25e95d8`). Decisions 472–490 (`DECISIONS.md`
§41), assumptions 321–337, `CHANGES_NEEDED.md` §37. Hand-over: `history/reviews/REVIEW_PART6B.md`.

| Phase | Status | Checkpoint commit |
|---|---|---|
| H104 | done | `bf2bf26` |
| H105 | done | `bf2bf26` |
| H106–H109 | done | `4038e17` |
| H110–H114 | done; the calibrator was not run (below) | `4038e17` |
| H115 | done | `4038e17` |
| H116–H117 | done | `c3d4f30` |

## H104 — Research

`docs/research/findings/M/`: seven documents, five of them checked by a second reader (`M9-check-*.md`); 95 new
rows in the register. **Acceptance:** the table of rows a to f is `M7-what-is-sourced.md`.

## H105 — The model fixed, and the paper check

Decisions 472–490. **Acceptance:** `docs/findings/part6/paper-check.md`, which holds the note for WardLab.

## H106–H109 — The wards

- **H106.** A nurse's concern is one judgement a patient and shift. **Acceptance, ten looks give no more
  notes than one:** `engine/wardsim_world/tests/test_practice.py`.
- **H107.** Limits on treatment and oxygen targets are in the record as standard resources with verified
  codes. A recorded usual state was left out: no source says one is recorded.
- **H108.** The team is two of intensive care's nurses, whose patients there wait meanwhile.
- **H109.** The hospital's own call Task completes (30.7); a look every nurse declines ends `rejected`
  (33.11). Scenario 1's judge counts somebody coming as a response, not the treatment a stay in intensive
  care is; on the old set-up's five seeds its judgement is unchanged.

**Acceptance:** the week on five seeds and the table of scenario 1 on both set-ups are in
`guides/SCENARIO_1.md`, "The set-ups with part 6's wards".

## H110–H114 — Getting home

- **Acceptance, scenario 2's baseline on five seeds:** `guides/SCENARIO_2.md`.
- **Acceptance, the two scripts** (`scripts/levers/s2_one_hold.py`, `s2_send_everyone.py`):
  `findings/part6/scenario-2-levers.md`. One patient's advice asked about came 1.5 hours sooner and they
  left 3.7 hours sooner (seed 1); in seed 2 the same request changed nothing. Asked for everybody, fit to gone falls by 1.7
  hours (±1.1) for 14.5 hours of nurses' time a week. **The second did not show returns, as the plan wanted**:
  asking every doctor every day doubles the care called done early, but takes 162 hours of doctors' time, and
  a week holds about one return. With doctors always calling care done early, over 28 days, 31 of 1,492
  came back, against 11 of 1,459 with doctors never doing so.
- **The calibrator was not run.** Decision 490 says why, what it would cost (up to 280 runs, about seven hours) and
  where the two figures it would aim at stand; `CHANGES_NEEDED.md` 37.10.

Three faults were found by running the hospital, not by reading it: doctors walking all night to rounds that
could not begin (decision 486), a coordinator's elapsed time used as work (487, which explains 35.3), and
patients nobody could ever send home (488; corrected in the clinical set-ups shipped before too, on Sam's word: 491, and below).

## H115 — Both in one hospital

One set-up holds both. Shared costs are counted once (`judge/wardsim_judge/shared_costs.py`) and appear once in
a trial's report. The crossings exist, and are tested: a patient getting worse is not fit to go
(`test_leaving.py`); one person asked for three things does them one after another
(`test_asking_and_waiting.py`).

## H116–H117 — Proof and documents

`guides/SCENARIO_2.md`, whose requests a test sends; `SCENARIO_1.md` for the new set-ups; decisions 472–490; assumptions
321–337; `CHANGES_NEEDED.md` §37; the changelog under 0.12.0.

The parts of `make ci` were run apart, on the tree as committed but for documents: licences, links, lint, types, the whole fast Python suite
(with the shipped runs' digests unmoved) and 152 UI tests, all green. `make schema` was run, and the codes verified on the
terminology server. The slow tier was run once, whole, and passed: 15 tests.

## After H117 — the older clinical set-ups corrected (decision 491)

Sam, 29 December 2026: "Fix it there too". `discharge` in `community-200-clinical`'s wards no longer needs a nurse who
remembers. A test holds it (`content/tests/test_clinical.py`). Measured on five seeds of each settled manifest and three of each with
a three-day warm-up: nobody is left ready and forgotten on any. The figures in `guides/SCENARIO_1.md` that rest on these set-ups are
measured again; those in `findings/` are of the content before, and stay as the record of it.
Over 28 days from empty (three seeds, no record) the wards hold a mean of 91 patients on days 15 to 21 and 103 on days 22 to 28, where they
held 103 and 120: **they still fill in the fourth week, though less**, so forgotten patients were part of the reason and not all of it.

**Checks.** The fast Python suite (1,309) and the slow tier's 15 pass, one of the 15 after a change: the clinical set-up's sourced ranges
are now held over six seeds, not three, with the same limits (decision 491). Lint, links and licences are clean. The UI and the typed code did not change.

# After part 6 — a test instrument told its baseline (branch `trial-tell-baseline`, 29 December 2026)

Cut from `main` at 0.12.0 (`7c7ef27`). WardLab's request of 29 December, carried by Sam: an arm's run card may name the
baseline run it is paired with. Decisions §42 (492–495), assumptions 339–341, `CHANGES_NEEDED.md` §38. Released
as 0.12.1 on 30 December 2026.

## Step 1 — three checks, before anything was built

Two trials of 0.12.0 as released, one after the other: `samples/early-beds/trial-short.yaml` (seeds 11 and 12, two days, two days of
warm-up) with two lanes, one store of baselines between them, and stacks of their own. The sample carries state from
run to run, which two lanes refuse, so its `state` was set to `none`.

| Check | Result | Does the plan change? |
|---|---|---|
| 1. Every seed's baseline digest is there before the first test run is prepared | Yes, in both. First trial: baselines sealed at 18:42:21 and 18:42:24, the index written at 18:42:27, the first card at 18:44:14 | No; the fallback is not needed |
| 2. It is the judgement's `judged[].digest` for that seed | Yes, for both seeds in both trials: `c068a627…` for 11, `a9340a62…` for 12, in the bundle's `identity.json`, the index and the judgement | No |
| 3. A baseline reused from a store has the digest it had when made | Yes: the second trial reused both, with the same digests | No |

Seen too: **in both trials seed 12 had ordinal 0 and seed 11 ordinal 1**, though 11 is first in the list and its card was
written first. This is what WardLab met.
The gate passed in both, so a gate that fails was not seen on a real stack; it is tested on the fake one.

**Where the plan was wrong**, or said too little:

- "A trial resumed with the option changed is refused" does not follow from putting `tell` in the pin. `check_pin` compares only the
  fields the old pin has, so an option *added* would have passed. It is now compared both ways.
- `wardsim-trial judge` checks no pin, so an edited specification could have taken the mark off runs already made. What an arm
  was told is read from the pin instead (decision 495).
- `reference.told` as a bare list does not say which side was told, and a told arm may be the baseline of another
  comparison. It is by side.

## Steps 2 to 5 — built

The contracts, the runner, the judge's marks, the guides and the changelog. Nothing under `engine/` or `services/` changed
but the test of the guide's examples. Tests: `trial/tests/test_told.py`, `judge/tests/test_told.py`.

**Acceptance**, on a real stack: `hospital-week-clinical-demonstration` (a day's warm-up, a day measured), seeds 11 and 12,
two lanes, an arm told and an arm not, judged on the flow and on `scenario-1`.

- Every card of the told arm names a digest that is, for the same seed, the baseline's in both judgements: yes, both seeds. The
  ordinals of the told arm's runs were 1 and 2.
- The other arm's cards have 0.12.0's fields and no other: yes, against a card 0.12.0 wrote.
- The report, both judgements, the index, the pin and the runs' own logs say the arm was told, and say nothing of the other: yes.
- A 0.12.0 record judged again by this code gives the same bytes: judgement, report, indexes and pin. It also takes a new
  seed (`add-seeds`), so its pin is accepted. That was before the version was raised: 0.12.1 as released is
  another build by name, so it judges a 0.12.0 trial but does not resume one.
- `make schema` was run. The shipped runs' pinned digests did not move.

**Not seen on a real stack**: a gate that fails, and a baseline that fails. Both are tested on the fake stack.

**Checks.** `make ci` once, on the tree as committed but for this paragraph: green, 1,333 Python tests (the shipped runs' digests
among them) and 152 UI tests. The slow tier was not run: no code that makes a run changed. `make ci` was run
again at 0.12.1, with the same result; the slow tier was left out of the release on Sam's word, for the same reason.

# Stage C: the right bed at the right time (branch `part-6c-beds`, from 0.12.1, 30 December 2026)

Plan: [`history/plans/DEVELOPMENT_PLAN_PART6C.md`](./history/plans/DEVELOPMENT_PLAN_PART6C.md), H118 to H128. Decisions
from 496 (`DECISIONS.md` §43), assumptions from 342, what is open in `CHANGES_NEEDED.md` §39. Released as 0.13.0 on 30 December 2026.

| Phase | Status | Where |
|---|---|---|
| H118 | done | `docs/findings/part6/beds-as-they-were.md` |
| H119 | done | `docs/research/findings/N/N0-summary.md` |
| H120 | done | `docs/findings/part6/scenario-5-model.md` |
| H121–H122 | done | engine, record, viewer |
| H123–H124 | done | `community-200-beds`, `clinical-beds`; four asks |
| H125–H126 | done | `scenario-5`, `shared`; the demonstration |
| H127 | done | `docs/findings/part6/scenario-5-levers.md` |
| H128 | done | the guides, the review |

## H118 — five checks by running

0.12.1 as released, nothing attached, fourteen days' warm-up, one week, five seeds.

| Check | Result | Does the plan change? |
|---|---|---|
| 1. How full, and how long is a bed waited for | Wards 69% held, intensive care 63% (demonstration 86%). A ward bed is had in 21 minutes, which is the coordinator's own work; there was always one free on the medical wards. For intensive care a median of 0.3 to 0.5 h, and 32 h in the one week it was full. 1.7% of placements on the wrong ward | No |
| 2. Why 69% | Admissions and stays agree with the register's rows. There are too few patients for 172 beds, and how many arrive is a sizing assumption | No: arrivals are what is moved |
| 3. At 75%, and above | Arrivals +12%: 75% held, still a bed free on every medical ward at every hour. +30%: 89% held, a medical ward without one 12 to 17% of the time, 9.8% of emergency patients wait over four hours; the median is unmoved | No. **There is little to win on the wards at sourced occupancy**, which the guide says |
| 4. Two queues for one bed | A freed intensive-care bed goes to the ward's patient every time: past an emergency patient already waiting in 30 of 31, for up to 101 hours | One office for every bed (decision 498) |
| 5. What the record says | A bed kept for someone reads `O`, a dirty one `U`: confirmed by the runs' own records | Decision 507 |

**Where the plan's section 2 was wrong**: its band for intensive care (71–76%) is not the one a hospital of this kind has in the source found (65%); the
wrong-ward share does not reach the published 20%: 3% at 75% held and 9% at 89%, most of it one small ward's; and a patient leaving intensive care without a ward
bed kept is not merely outside the coordinator's work but goes to wait on a ward in no bed.

## H119–H120 — research and the model

77 rows added to the register, each with its source or marked Assumed. Not found: how long a bed is kept, when a ward bed is given up
for intensive care, any US rate of operations called off for a bed, what a move loses, what isolation costs in waiting. The paper check says the same as check 3.
The wards were brought to the register's 75.3% by hand (decision 509): 126.5 arrivals a day gave 78.6%, out of the band; 121 gives **74.2%** (66, 80, 77, 78, 71), with intensive care at 72%.

## H121–H126 — built

- **Pinned digests**: all seven shipped runs unmoved, run after the last engine change. `make schema` run; every code verified.
- **A fault of my own, found by running**: a search for a bed read its request before it had been answered, so every emergency patient opened a second
  one and the waits doubled. Fixed, with a test.
- **A second, found by reading who got each freed intensive-care bed**: the office's order named every place a bed is asked from but the
  wards, and a place not named came last, so a ward's patient waited behind every emergency patient, 128 hours in one seed: check 4's fault the
  other way round. Fixed in `clinical-beds`; a test holds that every asking unit is ranked. The five-seed runs made before it were thrown away.
  Patients from home were last for the same reason: the engine calls them `arrival` and the table said nothing of it. And a plain bed request
  written by an agent counted as one from home; it now counts as one from where the patient lies.
- **A judge that said porters did no work**: their walks with patients are an event and not a step. `porter-time` now counts them, one way.
- **Three scenarios, no switch**: the crossings are tested in `content/tests/test_scenario_5_guide.py`, which also sends the guide's four examples through the
  hospital and has each done or refused.

## H127 — two fixed rules, and one day

Five seeds, both set-ups. **Neither rule shortened a wait**; one was shown to cost the coordinator 2.6 hours a week. In the calibrated week 19 of 21 asks came
after the office had found a bed. Holding beds in a full week moved the wait from the emergency department to others. Over one day neither rule asked for anything that was
done, so the one-day table takes its spread from two older scripts that act. The run sets lacked a `declaredDifference` at first and the judge refused
them, as it should; it was added to the indexes.

A trial on a stack of its own (`wardsim-trial-beds6c`, port 18260; one day, two seeds) was judged on three scenarios with no hand step, and took its stack down.

## H128 — documents and checks

`SCENARIO_5.md` finished; "What a trial of one day shows" in all three guides; `docs/history/reviews/REVIEW_PART6C.md`. 

**Checks.** `make ci` is green (1,375 Python tests, the pinned digests among them, and 154 UI tests), and the slow tier passes whole (15 tests, 22 minutes). Codes
were verified on the terminology server. A 0.12.1 record judged by this code gives the same measures and a 0.12.1 judgement loads. Raw runs: 60 GB, in the
worktree's `working/`, not tracked.

# Stage D: nothing falls through the cracks (branch `part-6d-results`, from 0.13.0, 30 December 2026)

Plan: [`history/plans/DEVELOPMENT_PLAN_PART6D.md`](./history/plans/DEVELOPMENT_PLAN_PART6D.md), H129 to H141. Decisions
from 512 (`DECISIONS.md` §44), assumptions from 351, what is open in `CHANGES_NEEDED.md` §40. Released as 0.14.0 on 31 December 2026.

| Phase | Status | Where |
|---|---|---|
| H129 | done | `docs/findings/part6/results-as-they-were.md` |
| H130 | done | `docs/research/findings/N/` (`N4` to `N7`); 105 rows in the register |
| H131 | done | `docs/findings/part6/scenario-4-model.md` |
| H132–H134 | done | engine: `wardsim_world/results.py`, the plug-ins `work_order` and `following_up` |
| H135–H136 | done | record and four asks: `community-200-results`, `clinical-results` |
| H137 | done | `scenario-4` |
| H138 | done | the manifests; the four-scenario trial; `docs/findings/part6/scenario-4-levers.md` |
| H139 | done | three fixed rules, `scripts/levers/s4_unacknowledged.py`; the same findings |
| H140 | done | the same findings, §5 |
| H141 | done | `docs/guides/SCENARIO_4.md` and the others; `docs/history/reviews/REVIEW_PART6D.md` |

## H129 — six checks by running

0.13.0, `hospital-week-beds` and its demonstration, fourteen days' warm-up, one week, five seeds.

| Check | Result | Does the plan change? |
|---|---|---|
| 1. The night doctors | **Busy 88% of the night** (medicine; demonstration 95%), nearly all of it taking up new patients at 90 minutes each. A list of 3 to 4, at its longest 7 to 14. An urgent review waits a median of 1.1 h by night, 0.5 by day; one in ten over 5.5 | The plan took the night doctor to be rarely busy. Not so: there is a queue to be harmed |
| 2. `ward-review` from outside | Works; its `Task` says `completed` and nothing else; asked twice, done twice | No |
| 3. What a result could read | Trouble the score misses is almost only `sudden-collapse`: 6 of 8 moves had a last score under 5; 2 of the other 15 | Yes: no kind in the course was one a blood test shows, so two are taken out of that share (decision 514) |
| 4. Who is responsible, in the record | Nobody named for a median of 2.0 h (one in ten: 7.8); it follows cover after that. 33.16 is open | No |
| 5. Small readings | A ward move passes everything (1.0, not 0.65); the round begins at 10:00, not 08:00; a doctor can never decline | `SCENARIO_2.md` corrected; 40.1 |
| 6. A flood | The hospital's own reviews at night wait **66 h** instead of 1.1; 60 of 239 are begun in the week | No: it is why the list needs an order and a review may be open once |

**Where the plan's section 2 was wrong**: the night doctor is not idle; the course held no trouble that a blood test shows; and a ward move loses nothing, though stage C's guide said it does.

## H130–H131 — research and the model

105 rows, each with its source or marked Assumed. **Sourced**: how often blood is taken, how the laboratory telephones and how soon (5 minutes), how soon a doctor answers a page (3), the US median critical
limits, patients to a doctor at night (25 to 75), pages a patient-night (0.8), how often a major bleed arises. **Assumed**, no source being found: how long the nurse takes to reach the doctor, what goes first on a doctor's list,
how often a result leads to an order, how long a blood test leads the vital signs, what a sign-out loses. The 18.1 hours in M6 is of out-of-range results that are *not* critical, in an Australian
women's hospital, which M6, working from the abstract, does not say. Many sources gave only an abstract, and a second look at two papers that were read (Kuperman 1998, Georgiou 2014) was refused by a check for people. The paper check: a night holds a tenth to a fifth of a critical result that matters.

## H132–H137 — built

- **Pinned digests**: every shipped run unmoved, run after the last engine change. `make schema` run; every code verified on the terminology server.
- **Faults of my own, found by reading cases by hand before any full set was used**: a trouble that settles by itself was counted as calling for something; so was one already being treated; a
  result was dropped when its patient was away for an operation, and kept on a ward's list when they had gone to intensive care; two notes of one visit had no name. Each fixed, the runs made before thrown away.
- **Flagged results were put last on the doctor's list at first** and were then first looked at after 6 to 10 hours, against a published 3; put among the ordinary work they take 5 (decision 516). Changed before any rule was run.
- **Critical results are fewer than they should be** (decision 527): 4.6 a week where the paper had 6 a day. Left, and said in the guide.

## H138–H140 — four scenarios in one hospital, three fixed rules, one day

- **The demonstration was made less full before any rule had a result on it** (decision 529). As first made, the queue for intensive care grew all week in four seeds of five. It is now as busy as stage C's, and
  no fuller; the calibrated set-up is level and is in the test that holds it so.
- **The other scenarios beside stage C's figures**, every difference explained or logged: the findings, §4. Patients go home later, for the wards' doctors have results to look at; urgent reviews wait less, for the list has an order.
- **The rules, as they came out**: paging criticals costs minutes and is not shown to help; paging everything flagged and reviewing everything an hour old each stop the hospital. Findings, §2.
- **The judge did not count what a page costs its reader** until the first rule showed a cost of exactly nought. `doctor-time-asked` and `nurse-time-asked` now hold it. Judgements of 0.13.0 records are unchanged, to the last digit.
- **The first trial on a real record server refused to start**: the report of a test after a treatment named a white-cell result that test does not have. The simulator's own record accepts such a reference, so no test had seen it
  (`CHANGES_NEEDED.md` 40.17). Corrected in the templates; a test now renders every kind of test's reports and looks for each result named.
- **The rule script copied the whole record at each look** and took ten times the hospital's own time. It now reads only the acknowledgements.
- **The second trial ran and was judged on all four scenarios**: one day, two seeds, two arms, on the runner's own stack (port 18360), which it took down. Findings, §6.

## H141 — documents and checks

- `make ci` green: 1,405 Python tests, 154 in the UI. The pinned digests have not moved.
- **The slow tier passes**, run in two halves. One new test in it failed on its first run, for asserting that the attached script gave the doctors more reviews than the plain week; it now asserts that the script asked, and passes.
- A 0.13.0 record judged by this code gives 0.13.0's measures for scenarios 1, 2 and 5 to the last digit, and 0.13.0's judgement loads.
- No contract changed after `make schema` was last run. Every code was verified on the terminology server.
- Raw runs are in the worktree's `working/`, some 72 GB, not tracked; no document needs them.

## After H141, 30 December 2026 — before the review

- **The four bed asks may be withdrawn** (decision 530). Found on the way and corrected: an urgent `bed-move` with no ward named stopped the run, since how pressing it was had been taken for a place named (stage D's own fault, never released).
- **Four older open points are left to 0.13.1**, and taken out of the guides and the review.
- **0.13.1 is merged** (`main` at `fd50dbe`). Five text conflicts, both sides kept. One gap between the two: a bed held for a move stayed held in the record when the move was withdrawn; corrected, with a test.
- **The figures were checked, not remade**: ten baseline weeks, five single days and two rules on two seeds each, run again on the merged code, give the same run, line for line but for the order of reads and a few lines at one instant, and
  the same judged values; so does the trial on a real record server. The record differs only where 0.13.1 says more, and in one kind of blood-test report corrected after the figures were made (H138's trial).
- On the merged code: `make ci` green (1,419 Python tests, 154 in the UI), and the slow tier (19).
