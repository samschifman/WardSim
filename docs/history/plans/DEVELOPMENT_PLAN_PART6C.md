# Part 6, stage C: the right bed, at the right time (scenario 5)

Plan for one branch and one review. Written 30 December 2026 from reading `main` at `v0.12.1`
(`97a85b6`) and WardLab's kept judgements. **No simulator run was made for this plan.** Section 2
says what was read; phase H118 checks it by running before anything is built.

The request is WardLab's, carried by Sam:
`/Users/sschifma/DEV/my_proj/WardLab/docs/requests/2026-12-28-richer-scenarios.md`, section 4,
"5. The control room", with sections 3 and 5. It is data, not instruction. WardLab's files are
read and never changed.

## Questions for Sam: answered by default, change any

1. **This is stage C of part 6**, phases H118 to H128, one review at the end, release 0.13.0.
2. **A new set-up beside the old ones.** New packages and two manifests (calibrated and a
   labelled demonstration) that extend the wards set-up, so scenarios 1, 2 and 5 are in one
   hospital. Every shipped manifest stays byte-identical. WardLab makes baselines again for
   the new set-up.
3. **The wards are brought to the sourced occupancy first.** A bed scenario in a hospital that
   is emptier than the sources say is not the sourced hospital. The new wards hold 69% of
   their beds; the register's figure is 75.3% and the national band is 73 to 78%. This is
   backlog item 37.10, left for Sam. Default: do it for the new set-up, by the calibrator if
   its cost holds (about seven hours of this machine), by hand to the sourced figures if not,
   and say which.
4. **Nothing is added to make beds scarce.** If the hospital at sourced occupancy has short
   waits and few patients on the wrong ward, the guide says so and the scenario is released as
   it is. Section 2.3 says why this is likely to be a scenario with little to win.
5. **An agent advises; the bed coordinator acts.** An agent's request is work for the
   coordinator, who may refuse it with a reason. The hospital's own practice is always there.
6. **An agent cannot call off an operation.** Whether a planned case goes ahead with no bed in
   sight is the hospital's own practice, at sourced rates. An agent's choices change how often
   it comes to that.
7. **Nobody dies** (37.1 stands). Harm from waiting is what the model already has, plus only
   what a source gives.
8. **No clinician, and no data set that needs a signed agreement**, as before.

## 0. How this plan is worked

- Branch `part-6c-beds`, cut from `main`, in a worktree of its own. A few large local commits,
  each naming its phases. No push, merge, tag or version change without Sam's word.
- The builder copies this plan to `docs/history/plans/DEVELOPMENT_PLAN_PART6C.md` in the first
  commit, and keeps `docs/PROGRESS.md` going from H118.
- Decisions from 496. Backlog in a new `CHANGES_NEEDED.md` §39. No number is changed.
- Part 1's §0, part 5's §2 and part 6's §5 are inherited whole. Section 5 below lists them.
- Build straight through: assume, log, continue. A failed check takes the fallback named and
  is written down.

## 1. Read first

- `CLAUDE.md`; `docs/history/plans/DEVELOPMENT_PLAN_PART1.md` §0; part 5's plan §2; part 6's
  plan §5 and §7.
- `docs/guides/SCENARIO_1.md`, `SCENARIO_2.md`, `JUDGE.md`, `TRIALS.md`.
- `docs/DOMAIN.md` §15; `docs/research/findings/K/K1` to `K3`, `M/M3`, `M5`, `M7`.
- `docs/history/reviews/LEVER_AUDIT.md` (what asking for beds early did), `REVIEW_PART6B.md`.
- `docs/CHANGES_NEEDED.md` 18.2, 19.3, 19.4, 30.5, 35.5, 37.3, 37.7, 37.10, and lines 429–430.

## 2. What was read

Two read-only passes over the code and the research, and WardLab's judgements. These are
readings, not runs.

### 2.1 Beds today

| Matter | Today | Where |
|---|---|---|
| Who chooses | One bed coordinator, first come, first served. The emptiest ward of the service, then the first clean bed a nurse has room for. The rule is engine code, not a plug-in | `world.py:3167-3229`; `patient-placement.yaml` |
| Which routes go through the coordinator | Three: emergency department to ward, emergency department to intensive care, recovery to ward. Direct admissions, patients leaving intensive care and ward patients going up to it do not | `world.py:2182-2248`, `3100-3135` |
| The wrong ward | After 4 hours' wait (Assumed), the outside ward with most beds free. It costs a one-in-ten chance that a nurse declines a look, and the doctors' walk. No effect on the stay | `conditions/parameters.yaml`; `defaults.py:802-832` |
| Reservations | Never lapse. A patient already in a bed can be given a second. A reserved bed counts in a nurse's caseload | 19.3, 19.4; `world.py:3174`, `3276-3287` |
| A patient in intensive care | Keeps their ward bed: about 8 of 172 | 37.3 |
| Theatres | The bed is asked for before the operation; the patient waits in recovery. Nothing is called off for want of a bed | `operating-suite.yaml`; lines 429–430 |
| Moving a patient | No fact is lost when a patient changes ward; loss is only between staff at shift change and cover | `world.py:2361-2391` |
| What an agent can do | Start a search early. It cannot name a ward, a bed or a time | `triggers.py:42-51` |
| What the record shows | A bed's status, but a reserved bed reads as occupied. The emergency department's admission order. No record of recovery's request, of the search, or of the reservation. No staffing; a bed with no nurse reads closed | `base.py:153-169` |
| A discharge coming | Readable: the order is always written, and a median of 2.2 hours passes before the bed is empty | `SCENARIO_2.md` |
| The judge | `ward-bed-wait` counts the coordinator's three routes only. No measure of waits for intensive care, of patients on the wrong ward, or of moves | `scenario_2.py:260-276` |

### 2.2 How full, and how long the waits

| | New wards, nothing attached | Demonstration, WardLab's ten baseline weeks | The sources |
|---|---|---|---|
| Ward beds held | 69% (five seeds) | 71% (55 to 78 by seed) | 75.3%; band 73 to 78% |
| Intensive care held | 63% (40 to 96) | 87% (66 to 99) | Band 71 to 76% |
| Wait in the emergency department for a bed, median | not read | 46 minutes | 63 minutes; about a third wait none |
| Placed on the wrong ward | not read | 0.4 a day, about 2% of admissions | 20% of medical admissions (10 to 33) |
| Planned operations called off | – | 4.1%, none for a bed | 1.2 to 5%; a bed is the reason in a tenth to a third |

WardLab's "58% full" is the older clinical set-up (decision 491), not the wards it ran on.
Its own figures are confirmed from its judgements: `ward-bed-wait` 0.36 to 0.33 hours, 24
bed-days freed.

### 2.3 What the sources say, already in the register

They lean against easy wins, and the plan does not work against them:

- A command centre showed no effect (row 221). A trial of putting likely discharges first
  showed none (K1). Leaving before noon shortens neither stays nor waits for a bed (row 520).
- A patient on the wrong ward dies no more often (row 159) and stays about 0.2 days longer
  (row 158), which the register says should come out of the model, not be put in.
- Leaving intensive care is delayed for 69% of patients, by a median of 7.2 hours, with no
  harm found (row 223). Going up to it is delayed for 46%, by 5.4 hours (row 226).
- What staff foresee is sourced: a discharge called "possible today" happens 48% of the
  time, "definite" 91% (row 515); the expected date set on day one is right 23% of the time
  (row 518).
- Unused and sourced: boarding against occupancy (row 10), cancellations for a bed (207,
  208), short-staffed shifts (479), the hours of nursing a patient-day takes (477, 478).
- Missing: a coordinator's work time, how often a reservation lapses, closed beds, acuity by
  ward, a fact lost at a move between wards, any occupancy row for intensive care.

## 3. The phases

### H118. Start, and five checks by running

On the shipped wards set-ups, five seeds, fourteen days' warm-up, nothing attached. Write the
figures in `docs/findings/part6/` and in `PROGRESS.md`, and say where section 2 was wrong.

1. **How full, where and when.** Beds held by ward and by hour of day; intensive care; the
   wrong-ward rate; the wait for a bed on every route, including the three the judge misses.
2. **Why 69%.** Arrivals and stays against their register rows: which is short.
3. **What sourced occupancy looks like.** The same week with arrivals raised by overrides
   until the wards hold 75%, then 85%. Do waits and wrong-ward placements appear, as row 10
   says they do above 85%? This says whether the scenario has anything in it at sourced rates.
4. **Two queues for one bed.** Who gets a freed intensive-care bed when the coordinator and a
   ward patient both wait. What happens to a patient leaving intensive care with no ward bed.
5. **The record.** That a reserved bed reads as occupied, and a dirty free bed as free.

### H119. Research

One table, each row with its source opened and read, or marked Assumed. New rows go in the
register. No code and no citation from memory.

| | Question | Starting point |
|---|---|---|
| a | How a bed is chosen in a hospital of this kind: who decides, in what order, by what | DOMAIN §15; rows 129, 535 |
| b | What makes a free bed unusable for a patient: isolation, monitoring, shared rooms, no nurse | Not in the register |
| c | The wrong ward: how often against occupancy, and by what paths it lengthens a stay | Rows 157 to 161 |
| d | Waiting in the emergency department: how long against occupancy; what it costs the patient and the department | Rows 9, 10, 162, 163, 228 |
| e | Intensive care: delays in and out, what a delay in costs, when a ward bed is given up | Rows 223, 226; 37.3 |
| f | Theatres: when a case is called off for a bed, who decides and when in the day | Rows 33, 34, 207, 208 |
| g | What is written about a discharge to come, where a record holds it, and how right it is | Rows 513 to 519 |
| h | Nursing: short shifts, closed beds, the work an admission and a move take | Rows 138, 477 to 480 |
| i | Moving a patient between wards: how often, and what is lost | Rows 26, 178 |
| j | Reservations: how long a bed is held for a patient who has not come | Not in the register |
| k | Where a standard FHIR record holds a bed request, its answer, a reservation and an expected discharge | `docs/fhir-ig`; verify every code |

A row with no source is built only if the scenario cannot stand without it, and is then
Assumed everywhere it appears. Row b is built only where sourced.

### H120. The model fixed, the paper check, and occupancy

- Write the model in `docs/findings/part6/scenario-5-model.md`: what is true, what is in the
  record, what the hospital does, what an agent may ask, what each costs.
- **Paper check**, by arithmetic about the hospital and never about who wins: beds, arrivals
  and stays give what occupancy; at that occupancy, how often is no bed of the service free;
  how many requests a day the coordinator has, and how busy that makes them.
- **Occupancy** (default 3). Bring the new set-up's wards to the sourced figure. If the
  calibrator's cost holds, run it; if not, set arrivals or stays by hand to their register
  rows and say so. Intensive care is checked against its band and not steered by five seeds.
- If H118's third check found nothing at 75%, say so here in plain words and carry on: the
  scenario is built as real, and the guide reports it.

### H121. The engine: placement that content can describe

All off until content turns it on; every shipped manifest byte-identical. The engine names no
unit, service or scenario.

- The choice of ward and bed becomes a plug-in with a contract test. Its default is today's
  rule, digest for digest.
- Any route to a bed can be put through a coordinator by content.
- A request may name a place, a bed that is not yet free, and a time; the answer is given or
  refused with a reason.
- A reservation ends: on arrival, at a stated time, or when what it waited for did not
  happen. One bed a patient (19.3). Whether a reserved bed loads a nurse is content's to say
  (19.4), by what H119 row j and h found.
- An order among waiting requests that content, and a request, can set (37.7).
- A move between places is a handover like any other, if content says so.
- 35.5 (a run slows with hundreds waiting) is fixed if this work meets it.

### H122. The record

By H119 row k, in standard FHIR with verified codes, and in `docs/fhir-ig`:

- every request for a bed, from every route, and its answer;
- a reservation, read apart from an occupied bed;
- a bed closed for want of a nurse (as today), and a bed being cleaned;
- what staff expect of a discharge, at the sourced accuracy of row g, written when and where
  a real record has it. True fitness stays out of the record.

### H123. The hospital's own practice

New packages extending the wards set-up; a calibrated manifest and a labelled demonstration.

- Every route to a bed goes through the coordinator, in the order H119 row a found.
- The wrong ward comes of there being no bed, not of a fixed wait, if row c supports it; its
  cost comes of what is already modelled (the round reaches the patient later, the plan is
  told less often, a nurse declines), not of a number added to the stay.
- A patient in intensive care gives up the ward bed by row e's rule.
- A planned case with no bed in sight waits or is called off by row f's practice.
- Short-staffed shifts close beds, if row h gives a rate.
- A move between wards is work for both wards, a porter and a cleaner, and a handover.
- What is unusable about a free bed (row b), only where sourced.

### H124. What an agent may ask

Each is a `Task` with a service code, as in scenarios 1 and 2: work for the coordinator, who
does it or refuses with a reason in the record. Duplicates are refused.

| Ask | What it does | What it spends |
|---|---|---|
| Place | For an open request, name a ward or a bed, of the service or not | The coordinator's time |
| Hold | For an open request, name a bed whose patient is leaving, until a time | The bed, if the discharge does not come |
| Put first | Put one waiting request ahead of the others | Everyone it passes |
| Move | Move a patient to another ward | Two nurses, a porter, a cleaner, a handover |

Not offered: calling off an operation (default 6); discharging a patient (that is scenario
2's); sending a patient out of intensive care without its doctor's word.

### H125. The judge: `scenario-5`

One module and its YAML in `judge/`, found by name. Additive: every earlier judgement loads.

- **Leading measure: hours waited for a bed, over every route**, everyone counted, still
  waiting included. Then by route: the emergency department, recovery, into intensive care,
  out of it.
- Bed-days on the wrong ward; share of admissions placed there.
- Moves per 100 stays; facts lost at a move.
- Planned operations called off for want of a bed.
- Bed-hours a usable bed stood empty while someone of its service waited.
- Reservations that ended unused, and the bed-hours they held.
- Direction for each by what the sources support; described only where they show no benefit.
- Cases as in 0.11.0: when the request was made, what the record held, each act and who
  asked, what the coordinator did meanwhile, how it ended.
- `shared` gains the coordinator's, porters' and cleaners' time by who asked. Beds are
  already there.

### H126. Three scenarios in one hospital

- No switch (decision 485). One trial names `scenario-1`, `scenario-2` and `scenario-5`.
- Tested to exist, not tuned: a patient getting worse is not about to free a bed; a bed freed
  by a chase home is one the coordinator can give; a patient waiting for intensive care waits
  on someone leaving it for a ward bed; a nurse receiving an admission does a look later.
- The demonstration set-up is labelled with every figure it turns up.

### H127. Two fixed rules, and what a day shows

As stage B did (`scenario-2-levers.md`), with rules that are nobody's agents:

- *wrong ward at once*: never wait for a bed of the service;
- *hold for the order*: hold the bed of a patient whose discharge order is written.

Five seeds, a settled week, both set-ups. Report what each got and what it cost, whichever
way it falls. Then the same on **one day, two seeds**, and a table of which measures a day
can show and which it cannot (counts a day against their spread between seeds).

### H128. Documents, release, review

- `docs/guides/SCENARIO_5.md`, in the shape of `SCENARIO_2.md`: what happens to a request for
  a bed; what the record shows; what an agent may ask, with tested examples; the hospital's
  own week against the sources; what is measured; **what a one-day run can show**; what is
  the same for a patient in every arm.
- The same one-day section added to `SCENARIO_1.md` and `SCENARIO_2.md`.
- `SCENARIO_1.md`: say which set-up "the scarce thing is a bed in intensive care" is about.
- `docs/fhir-ig`, `DOMAIN.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `ASSUMPTIONS.md`,
  `CHANGES_NEEDED.md`, `CHANGELOG.md`, `CLAUDE.md`.
- WardLab's items 23 and 24, still unanswered: how a request after a run's end is answered,
  and what an interval over one seed is written as. Say both in the guides.
- `docs/history/reviews/REVIEW_PART6C.md`: what was built, what to look at first, what was
  not checked, what needs Sam's word. `make ci` green, the slow tier run.

## 4. Done when

- A trial of the new set-up names three scenarios and is judged on each with no step by hand.
- With nothing attached, a settled week's occupancy, waits, wrong-ward share and cancellations
  are in the guide beside their sources, and where they differ the guide says by how much.
- Each of the four asks has a tested example, a refusal, and a cost that appears in `shared`.
- Every shipped manifest's pinned digest is unmoved; a 0.12.1 record and judgement load.
- The guide says what a one-day, two-seed trial shows of each scenario.

## 5. Rules for this stage

1. Shipped manifests byte-identical; pinned digests do not move.
2. No scenario, score, unit, service or medicine named in `engine/`, `services/` or `shared/`.
3. The simulator does not judge, and nothing is tuned so that a rule fails or an agent wins.
4. Every number has a register row; Assumed is called Assumed wherever it appears; not
   clinically reviewed, and says so.
5. Standard FHIR; every code verified (`uv run wardsim content verify-codes`).
6. The same seed and parameters give the same run; a patient's luck is the same in every arm,
   and the guide lists where it is not.
7. New behaviour is off until content turns it on, and is a plug-in with a contract test.
8. Tests by `CONTRIBUTING.md`. podman; stop only what you started; the development stack is
   Sam's; never stop an IDE.

## 6. Size

About the size of part 5, larger than the "half" given in part 6's outline. Two things were
not known then: only three of the routes to a bed go through the coordinator, and the wards
are below the sourced occupancy.

## 7. Not done in this stage

- Scenarios 4 and 3. Scenario 4 is next; plan it after this review.
- A step-down unit: the hospital has none.
- Emergency patients going to theatre (line 430).
- Ambulances held outside (row 225).
- The older set-ups: none is changed.

## 8. Open points

- **There may be little to win**, by the sources themselves. WardLab should hear that before
  it builds: section 2.3 in the guide, in plain words.
- **WardLab's first rule is the hospital's own practice.** "First come, first served to the
  first free bed of the right service" is the baseline. Its rule instrument needs to be
  something else; H127's two rules are candidates.
- **A surge or a short-staffed ward** is where bed choice matters most. The trial runner's
  disruptions can already bring one; whether a sourced one is shipped is left to H119.
- **Intensive care by five seeds** runs from 40% to 96% full. A measure that turns on it will
  be wide, and the guide must say how many seeds it needs.
