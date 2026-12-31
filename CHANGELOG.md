# Changelog

## 0.14.0 — 31 December 2026 — part 6, stage D: nothing falls through the cracks

Phases H129 to H141 (`docs/history/plans/DEVELOPMENT_PLAN_PART6D.md`; decisions §44, 512–530; `CHANGES_NEEDED.md` §40). Everything new is in
new packages and manifests: **no shipped manifest's runs change**, and every contract change is additive. The clinical model is not clinically reviewed.

- **Two set-ups**: `hospital-week-results` and `hospital-week-results-demonstration`. They extend stage C's and hold scenarios 1, 2, 4 and 5 at once.
- **Blood tests on the wards**, each a reading of the patient's hidden state when the blood was taken, flagged and, past a limit, critical. Two new troubles, a slow bleed and failing
  kidneys, show in the blood before they show in a warning score.
- **Who hears of a result**: a critical one is telephoned to the nurse, who pages the doctor; the rest wait until a doctor looks. Nothing changes until one has seen it, ordered something, and it
  has been given. The doctor's list has an order, and what a leaving doctor holds in mind may be lost.
- **An agent may ask three things more, and take an ask back**: tell a named doctor (`doctor-told`), a review by the patient's own team (`ward-review`, accepted since 0.12.0 and never documented), have
  the nurse speak to the doctor (`doctor-spoken-to`), and withdraw what nobody has begun.
  The four bed asks of stage C may be withdrawn in the same way, in its set-ups too: a coordinator who has not begun loses no time by it.
- **The record** holds each test with its flag, whether a doctor has seen it, critical results telephoned, sign-outs, and what a review decided.
- **The judge**: `scenario-4`, fifteen measures.
- **A disruption**, `no-night-doctor`.
- **Engine**, all off by default: a unit's `tests`; the step flags `asks_tests`, `collects`, `sees_results`, `treats_result`, `speaks`; `withdrawable`, `may_answer`; a team's `documents_assigned_as`;
  the plug-ins `work_order` and `following_up`; a hospital's and a population's own file may be patched.
- **The guides** say what a treatment limit does not say, and when the round begins (10:00).

## 0.13.1 — 30 December 2026 — the bed office corrected, and questions about scenario 5 answered

Decisions §45 (540–548), `CHANGES_NEEDED.md` §41. The figures: `docs/findings/part6/beds-0.13.1.md`; each answer in full: `docs/findings/part6/beds-0.13.1-answer.md`.

**Which runs change.** Runs of `hospital-week-beds` and its demonstration, and only these, and only so:

- **With nothing attached, everything that happens in the hospital is as in 0.13.0**, to the last entry of the log. What the record says of it has more in it, so a run's `simulationDigest` differs, and so does the content's own digest.
- **With a system attached that holds beds, a run may differ**, from the first hold on a bed that has gone to somebody else.
- **A baseline made on either set-up must be made again**: the judge pairs runs of one build. Its figures will be the same.
- Every other shipped manifest's runs are byte-identical. The two beds manifests' runs are now pinned as well, in the nightly tier; they had not been.

**WardLab's questions**, by its numbers:

| | | |
|---|---|---|
| A1 | A hold accepted on a bed that had gone to someone new | **Fixed.** Refused, with why; and a hold in force falls at once if its bed is taken or its ward closes, and any other bed is looked for |
| A1 | May a patient be given another bed while one is held? | **Meant: no**, until the hold is over. Now said in the guide |
| A2 | A search of two hours with beds ready | **Meant**, and nothing is changed: it is the far tail of how long the work takes, about one search in 300, which is assumed. Now said in the guide |
| 3 | "Today's are right for 65%": of whom | **Fixed in the guide**, which gives both shares. The dates are left as they are: most that are wrong are of patients held up after their care is done (`CHANGES_NEEDED.md` 41.1) |
| 4 | The service's values | **Fixed in the guide**: `medical`, `surgical` |
| 5 | Asks that come too late | **Meant**; how long an ask waits is now in the guide. **Withdrawing one: not in this release**, but built with part 6's stage D |
| 6 | A ward's service in the record | **Fixed**: `HealthcareService.specialty`, code system `inpatient-service` |
| 7 | `requester` as a reference | **Not to be done**: FHIR R4 allows no place there. The unit is now a reference in the Task's `input`, "Where the patient waits" |
| 8 | A case names neither the bed nor where they waited | **Fixed**: `ended.reference`, `troubleBegan.reference`, and when a patient last left that bed |
| 9 | No cases for `usable-bed-idle` and `ward-bed-wait` | **Fixed**, both. No measure's value changes |
| – | What `at` counts from; whose time `team-busy` adds | **Fixed in the guide** (`JUDGE.md`): the start of the warm-up; every nurse who attends, of six a shift in these set-ups |
| – | An attendance or a stay in intensive care | **Fixed** in the beds' set-ups: `Encounter.type`, "Response team attendance". In the older ones, by its id: said in `SCENARIO_1.md` |
| – | Where a nurse's words are | **Fixed in the guide**: `content[0].attachment.data`, in base64 |
| – | Two connections closed under load | Noted, not looked into (`CHANGES_NEEDED.md` 41.4) |

Also: **a hold is in the record**, as an `Appointment`, `held-…`, from when it is agreed to until it is over. Every contract change is additive: a record and a judgement of 0.13.0 still
load. **As at every release, finish a trial on the version it began on.**

## 0.13.0 — 30 December 2026 — part 6, stage C: the right bed at the right time

Phases H118 to H128 (`docs/history/plans/DEVELOPMENT_PLAN_PART6C.md`; decisions §43, 496–511; `CHANGES_NEEDED.md` §39). Everything new is
in new packages and manifests: **no shipped manifest's runs change**, and every contract change is additive. The clinical model is not
clinically reviewed.

- **Two set-ups**: `hospital-week-beds`, its wards as full as US hospitals' are, and `hospital-week-beds-demonstration`, busier, so that beds run short.
  They extend the wards' set-ups and hold scenarios 1, 2 and 5 at once.
- **One office finds every bed**: for the emergency department, theatres, home, intensive care and out of it. One search and one bed kept a
  patient, for up to twelve hours. Another service's ward when their own has none.
- **An agent may ask four things** of the bed coordinator, who looks and then does it or refuses in words: `bed-choice`, `bed-hold`, `bed-first`,
  `bed-move`. `restriction.period.end` on the Task says until when.
- **The record says more of beds** in these set-ups: every search and its answer; a bed kept for someone (`Appointment`); a bed being cleaned (`H`);
  a day each patient is expected to leave (LOINC 94664-0), wrong as often as real ones are.
- **The judge**: `scenario-5`, fourteen measures; and `shared` gains the coordinator's, porters' and cleaners' time, with the part a system asked for.
- **Engine**, all off by default: `placed_by`, `kept_for`, `one_each`, `placing`, `moves`, `gives_up`, `foretells`, `getting_ready_states`, `counts_kept`; the plug-in
  `place_choice`; a unit's patch may `add` to a list.
- **The guides** say how a request after a run's end is answered, and what an interval over one seed is written as; and, for scenarios 1, 2 and 5, what
  a trial of one day over two seeds can show.
- **As at every release, finish a trial on the version it began on**: 0.13.0 judges a trial of 0.12.1 but does not resume it or add seeds to it.

## 0.12.1 — 30 December 2026 — a test instrument told its baseline

`CHANGES_NEEDED.md` §38, decisions §42 (492–495). The simulator is unchanged, and no run changes. Every
contract change is additive: a trial, record, card, index or judgement of 0.12.0 still loads, and one for an
arm that is not told is written as 0.12.0 wrote it.

- **`arms[].tell: [baseline]`** in a trial: each run card of that arm carries `baseline.digest`, the
  simulation digest of the baseline run of the same seed, as a judgement gives it. For a declared test instrument
  and nothing else; off by default, pinned, and refused by `check` where one baseline run could not be
  named. `TRIALS.md`, *An arm told its baseline*; `ATTACHING.md`.
- **Said wherever such an arm's figures are read**: the report, every judgement of a pair with it
  (`reference.told` and a note), its index (`told`), and each run's own log.
- **What `ordinal` on a run card counts** is now said: the runs a trial has begun, in the order begun. It was never the
  seed's place, and with lanes it does not look like it either.
- `wardsim-contracts` needs pydantic 2.12 or later.
- **As at every release, finish a trial on the version it began on**: a trial's pin holds the simulator's
  build, whose name has the version in it, so 0.12.1 refuses to resume or add seeds to a trial of 0.12.0. It still
  judges one.

## 0.12.0 — 29 December 2026 — part 6, stage B: the wards made richer, and getting home

Phases H104 to H117 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`; decisions §41, 472–491;
`CHANGES_NEEDED.md` §37). Everything new is in new packages and manifests. **The four clinical manifests
shipped before give other runs than they did** (below); no other shipped manifest's runs change. The clinical model is not clinically reviewed.

### Content

- **Two set-ups**: `hospital-week-wards` and `hospital-week-wards-demonstration`, on
  `community-200-wards`, `community-adults-wards` and `clinical-wards`.
- **Scenario 1 made richer**: a nurse's concern is one judgement a shift, so asking for looks brings
  out no more notes; the record holds a limit on treatment and an oxygen target; the response team is
  intensive care's own nurses; a patient waits on the ward for an intensive-care bed; the hospital's own
  calls and reviews end in the record. `SCENARIO_1.md`, *The set-ups with part 6's wards*.
- **Scenario 2, getting home**: a stay ends when the patient is fit and what is in the way is done:
  therapy, advice, a test or its result, an insurer, a facility, the family, the order, medicines, a
  ride. Each is work in a queue and an open order or task in the record. Doctors sometimes let a patient go
  too soon, and some of those come back. `SCENARIO_2.md`.
- **Three things an agent may ask**: `discharge-review`, `discharge-chase`, `result-told`.
- 95 rows in the parameter register, from published sources or marked **Assumed**
  (`docs/research/findings/M/`; what has a source and what has none: `M7-what-is-sourced.md`).

- **Fixed: in the older clinical set-ups some patients who were ready were never sent home** (decision 491;
  `CHANGES_NEEDED.md` 37.9): 8 to 22 of about 100 ward patients after three weeks. This changes the runs of
  `hospital-two-weeks-clinical`, `hospital-week-clinical-demonstration` and the two settled manifests. **Make
  baselines again; do not compare across 0.12.0.** Their wards now hold fewer patients: 58% of beds in a
  settled week, where it was 66%.

### The judge and the trial runner

- **`scenario-2`**, with `fit-days` first; `JUDGE.md`.
- **What the scenarios share** — staff time by who asked, the team's time, beds — in every scenario
  judgement under `shared` (an additive field) and once in a trial's report, above the scenarios.

- In `scenario-1` a response is somebody coming to the patient, not the treatment a stay in intensive
  care is. Judgements of the set-ups before do not change (decision 489).

### The simulator

- Opt-in, and off for every package before: requests that close in the record, are refused when all
  have declined them or while one is open; waiting for a place elsewhere and coming back; work on a list
  that ringing about it brings forward; a stay that ends when the patient is fit; returns; a team that
  goes only to work it can begin. `ARCHITECTURE.md` §18.

## 0.11.1 — 29 December 2026 — the nightly's slow tier

Tests and their documents only (decisions §40, 470–471; `CHANGES_NEEDED.md` §36). Nothing the
simulator, the judge, the calibrator or the trial runner does is changed, and no run changes.

- **Why the nightly failed** on 22 and 27 December: two tests ran past the 600 s that stops a hung
  test, and a third past its own wait. The job's limit was never near.
- **Each slow test is for something no quicker test shows.** The shipped manifests run through the
  host for two days, not two and four weeks; the log is rebuilt over three days, not fourteen;
  each reason's share of visits is counted from a population sample, in the ordinary tier; the
  calibrated clinical set-up's three seeds run at once; the wards' six-week tolerance bands are
  deleted, as decision 396 said they would be.
- **`make test-slow`** gives a test 1500 s and prints every test's time.

## 0.11.0 — 29 December 2026 — part 6, stage A: foundations

Phases H99 to H103 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`; decisions §39, 462–469;
`CHANGES_NEEDED.md` §35). No run of a shipped manifest changes. Contract changes are additive: a
0.10.2 judgement, ledger and pin load, and a pin made by 0.10.2 is the same under this code.

### The judge

- **A scenario judgement's cases tell their story**: when the trouble began in the truth, what the
  record first held that pointed to it, each act with its times and **who asked** (the hospital, or
  the identity that wrote the request), what an act's takers worked on while it waited, and how the
  case ended. Needless looks are shown as needless calls are. `JUDGE.md`, *What a scenario's cases
  say*. Every measure of scenario 1 is 0.10.2's. A judgement is about ten times larger.
- **A scenario is a module the judge finds by name** (`wardsim_judge/scenarios/`).

### The trial runner

- **Seeds side by side**: `stack.managed.lanes` makes that many test runs at once, each on a stack of
  its own, and as many headless baselines. In no run set or pin, so a record resumes with another
  count. `check` refuses, by field, what two runs at once would share. `TRIALS.md`.
- **The log's lines are out as they are written** (WardLab item 25): sent to a file, they came only
  when the trial ended.

### Content

- **Two settled weeks**: `hospital-week-clinical-settled` and
  `hospital-week-clinical-demonstration-settled`, after a fourteen-day warm-up, for new work. The
  second runs on a new population, `community-adults-clinical-demonstration-settled`, with the
  calibrated arrivals and twice, not three times, the calibrated chance of a serious episode: the
  demonstration of 0.10 fills intensive care, and its emergency queue grows for as long as it runs. The 0.10 manifests are unchanged.
### The guides

- `SCENARIO_1.md`: which set-up to use, how full each is by day, and how scarce its people are; the
  calibrated set-up's rate of calls, given wrongly before, corrected.
- `SCENARIO_1.md`: *What is the same for a patient in every arm, and what is not*, with figures. It
  corrects the sentence that nothing an agent does changes when an episode begins: that holds for
  episodes brought on arrival, not for those that come from exposure.

## 0.10.2 — 22 December 2026 — WardLab's week-trial requests

The trial runner, its contract and the guides, from WardLab's request of 22 December 2026 (items
19–22): decisions §38, 455–461; `CHANGES_NEEDED.md` §34. Nothing in the simulator changed: a run
with nothing attached is 0.10.1's, digest for digest.

**What WardLab must know, in short.** A test run's wall-clock limit is now the longer of 6 hours
and 3 hours a simulated day measured (21 hours for a week), unless `limits.runWallSeconds` says
otherwise; it is not part of any run's identity or the pin. Every outcome says how far its run
got. A stopped trial writes its report. The 0.10.0 trials' differing baselines were the fault
0.10.1 fixed: a seed now gives one run, headless or on a stack, at week length. Trials may share
baselines through `baselines.store`. **The setting kept its name; reuse is by a store, not by
naming an earlier trial; the difference between baselines was a fault fixed in 0.10.1, not a
property of the stack.**

### The trial runner (`wardsim-trial`)

- **The run's wall-clock limit** (item 19): `limits.runWallSeconds` is optional; not given, the
  longer of 6 h and 3 h per simulated day measured. `check` and `plan` print the limits in effect;
  `plan.json` records them. A limit set at or under the hold limit is refused, naming both; a
  default under it is a note. Documented in `ATTACHING.md` ("Setting the clock in a trial") with
  what it counts, and in `TRIALS.md` ("Limits") with `trialWallSeconds`, `minimumSeeds`,
  `attempts`.
- **How far a run got** (item 20): `wardsim.trial-outcome/1` gains `measuredFrom`, `measuredTo`
  and `reached` (additive: 0.10.1's records load). A `wall-limit` reason says where it stopped;
  the report has a "Reached" column. While a run is in hand, a line each simulated day and, once,
  a warning when the pace would pass the limit.
- **A `STOP` file ends the run in hand** (`interrupted`, not charged), as an interrupt does; before,
  it waited for the run to end.
- **A stopped trial's report** (item 21): `report.md` with sections 1 and 7, nothing judged; the
  runner names a report only if it exists. A report an earlier session's judging wrote is left as
  it was.
- **Baselines shared by a store** (item 22): `baselines: {store: <folder>}` keeps headless runs and
  warm-ups there; the simulator reuses them by identity. `provenance.json` says, per seed, made or
  reused.

### The simulator

- Unchanged. The check WardLab's item 22 asked for (decision 460): seed 4 of the clinical week,
  warm-up 3 days, length 7 days, gave one simulation digest headless under two hash seeds, in a
  third process, and on a trial's stack (`sameness.json`: `same: true`). A slow-tier test runs six
  days of the clinical hospital under two hash seeds (seed 2, which differed on 0.10.0's code).
- The API's stand-in for the runner's tests (`testing/engine_stack.py`) answers `GET
  /api/sim/clock`, as the API does.

## 0.10.1 — 21 December 2026 — WardLab's requests, and the viewer's navigation

Two branches, released together: `wardlab-0.10.1` (WardLab's requests: decisions §37, 443–454;
`CHANGES_NEEDED.md` §33) and `ui-0.10.1` (the viewer's navigation, the Record restyled, a
patient's story: decisions §36, 433–442; `CHANGES_NEEDED.md` §32; `docs/history/ui-0.10.1.md`).

**What WardLab must know, in short.** Every address in a FHIR answer is now the gateway's. A
look's `Task` is linked to what it produced by `Task.output`, not `basedOn` (HAPI refuses an
`Observation.basedOn` naming a `Task`). A `Task` nothing answers becomes `rejected`, and a look
left behind when its patient leaves becomes `cancelled`. Events about a patient are filed under
their ward, no longer under `_`. A scenario is judged in a named contract,
`wardsim.scenario-judgement/1`. A seed now gives one simulation digest in every execution; what
the hospital does is 0.10.0's, so compare runs across the two releases by measures, not digests
(below).

### WardLab's requests

- **Every address in a FHIR answer is the gateway's** (`next` links, `fullUrl`, `Location`), and
  `GET /fhir?_getpages=…` is answered; a page asked for after its run ended is refused with 410.
  The agent guide gives the page size (20), says there is no largest `_count`, and that order is not
  promised without `_sort` (decision 443).
- **Events about a patient are filed under the unit the record says they lie in**: observations,
  tasks, notes and anything else with no place of its own (decision 444).
- **A look's `Task` names the panel and score it produced in `Task.output`** — not by
  `Observation.basedOn`, which may not name a `Task` in FHIR R4 and which HAPI refused. A `Task`
  for a service no unit answers for its patient is `rejected` at once, with the reason; a look
  whose patient left the ward before anyone came, or any asked work whose patient left the
  hospital, is `cancelled`, with the reason; a team call survives the patient's moving between
  units (decisions 445, 453, 454).
- **The flow judgement gives the baseline's values by seed** (`baselineBySeed`), and each
  measure's `unit` and which way is the `worse`; the report's "guards that moved the wrong way"
  follows `worse` (decision 446).
- **A scenario judged, in a named contract**: `wardsim-judge scenario --name scenario-1`
  writes `wardsim.scenario-judgement/1`, with both arms by seed, paired differences, an
  interval, directions and the cases that differ; `scenario-1` is its short form, and repeats of a
  seed are now averaged rather than refused (decision 447). **The trial runner judges named
  scenarios** (`scenarios:` in a trial specification) beside the flow judgement; a refused
  scenario ends the trial `refused` (decision 448).
- **The trial report prints an arm's own `instrument` words**, and nothing for an arm without them.
- **`SCENARIO_1.md` says what the hospital does**: two response nurses a shift, a nurse may
  decline a look at an outlier, how to list the ward patients, one ward's event subject, and that
  the demonstration's wards fill through the measured week (decision 449). The hospital is not
  changed.
- **A seed gives the same simulation digest in every execution**: two loops in
  `wardsim_world/knowing.py` dispatched the units told of a fact in a set's order, which followed
  Python's per-process hash seed; they now go in sorted order (decision 452; `CHANGES_NEEDED.md`
  32.9 and 33.15, the same finding).
- **The clinical demonstration is held to 0.10.0** by `content/tests/test_runs_unchanged.py`.

### The viewer and the Record

- **One frame**: the same bar on every page — WardSim and Runs to the run list, Record to `/ehr`,
  a trail, the clock — not drawn when embedded; a not-found page; each page names its browser tab
  (decision 434).
- **The Record restyled** in the viewer's look: who is in the hospital (search by name or record
  number, sorted and paged), a patient's chart with observations as a ward chart and the score at
  its foot shaded by the hospital's own calling rule, and every section the record holds, each
  read sorted and paged (§31). The calling rule and each score's codes are served in a run's
  `layout.json`; short labels for bedside readings come from the hospital's `layout.yaml`
  (decisions 433, 439). Mantine and PostCSS are gone from the UI.
- **The run list**: start a run, the run now going, and every kept run with when it was made, its
  length and how it ended, newest first (`GET /api/observer/playback` gains `made`,
  `lengthSeconds`, `ended`; decision 438). The manifest list is no longer read again on every
  query (30.13).
- **The viewer**: Compare names A and B and keeps its clock within the runs' span; lists fit at
  1024 wide; units, steps and measures in words; a score mark on a patient's disc at or past the
  ward's review total (decision 437); the record pane no longer reports a patient as not
  registered while it reads (30.15).
- **A patient's story** (WardLab request 8): the score as a stepped line over the hospital's
  bands, notes, Tasks with who wrote them, attendances, and episodes under the Truth lens, each a
  link that moves the playhead (decision 442).
- **Deploy**: `index.html` is served `no-cache`, and the README says how to replace one service.

A run made before 0.10.1 has no calling rules in its layout: nothing is shaded on it and its story
has no score line (`CHANGES_NEEDED.md` 32.7). Not done: a pass with the keyboard alone and with a
screen reader (32.1).

### For WardLab: are a seed's runs unchanged?

**What a seed does with nothing attached is unchanged.** Checked, not reasoned: seeds 1 to 3 of
`hospital-week-clinical-demonstration`, headless, on `v0.10.0` and on 0.10.1. The opening states are
identical; every run has the same number of log entries as 0.10.0's; all 68 flow measures and
every scenario-1 measure and case are identical on every seed. 0.10.0's and 0.10.1's results can
sit side by side, compared by their measures (below). Checked again on the merged release (21
December 2026): each run's measures file and every scenario-1 measure and case are 0.10.0's on
seeds 1–3, the openings are identical, and the entry counts are 386,731, 387,874 and 393,668 on
both releases.

**One thing found, older than 0.10.1, and fixed in it:** a seed of the clinical demonstration did
not give the same simulation digest twice — on 0.10.0 too. Two runs of seed 1 on `v0.10.0`
differed in 2 entries of about 390,000, and runs of seeds 1–3 in 4–10: a few steps at one instant
taken in another order. The cause was two loops that went through a set of units in an order
that follows Python's per-process hash seed (`CHANGES_NEEDED.md` 33.15, decision 452). In 0.10.1
a seed gives one digest, whatever the process; every measure and case on seeds 1–3 is still
0.10.0's. Because each 0.10.0 execution took one of several orders, **compare runs across the two
releases by their measures, not by their digests**; within 0.10.1, digests match (seeds 1–3, run
twice under two different hash seeds, gave the same three digests).

**What this means for WardLab's trials pinned to 0.10.0.** No 0.10.1 run has a 0.10.0 digest:
the simulation digests differ on every seed (the runs differ from 0.10.0's in 9, 13 and 26 of
about 390,000 entries, each a step at one instant taken in another order or given another
clock-event number), and so does the run specification's, because the clinical hospital's
`layout.yaml` gained its `codes` (decision 439), which the viewer alone reads. So a trial on
0.10.1 does not reuse a baseline kept on 0.10.0, and the judge refuses to pair a 0.10.0 run set
with a 0.10.1 one (they differ in build and packages): run the baselines again on 0.10.1. Results
already judged on 0.10.0 stand; set them beside 0.10.1's by their measures, which are the same.

A run with something attached: the hospital behaves as before, but a look's `Task` gains
`output` naming its panel and score, and a `Task` nothing answers is `rejected` (or `cancelled` when its patient
left first) where it used to stay `requested` or `in-progress`.

**A judgement's identity is not 0.10.0's** for the same runs: the measures' digest changed with
`worse`. Judge again rather than compare identities across the two.

### For WardLab: what changes for an attached system

| What | Change | Who is affected |
|---|---|---|
| Gateway | `next`/`previous`/`self` links, each `fullUrl`, `Location` and `Content-Location` name the gateway as you called it; `GET /fhir?_getpages=…` is answered; a page from a run that has ended is a 410 | A system that stored the record server's address from a link, or worked around it |
| Event stream | Every record event about a patient with no place of its own — `Observation`, `Task`, `DocumentReference`, `Condition`, `Communication` — is filed under the patient's unit (from their encounter in progress), no longer under `_` | A system following `…<Type>.created._`; a system following `>` or `*` sees the same events |
| Record | A look's `Task` names its panel and NEWS2 in `output` once they are written. A `Task` for a service no unit answers for its patient is `rejected` at once, with `statusReason.text`. A look not begun when its patient left the ward, or any asked work not begun when they left the hospital, is ended and its `Task` `cancelled`, with the reason; a team call survives the patient's moving between units | A system waiting on a `Task` left `requested` or `in-progress` |
| Judge | `wardsim.judgement/1` gains `baselineBySeed`, `unit`, `worse` (optional); `describe` gains `scenarios` and the `scenario` command; `wardsim-judge scenario-1` now writes `wardsim.scenario-judgement/1` instead of its unnamed JSON, and averages repeats instead of refusing them | A reader of `scenario-1`'s old output; otherwise none: additive |
| Trial specification | `scenarios:` (optional) | None: additive |

Leases, timers and the clock: no change. Seeds side by side (request 7) are for 0.11; a test run
on the trial's stack already starts from the warm-up its headless baseline kept (read from the
code; `TRIALS.md`).

## 0.10.0 — 18 December 2026 — a patient who changes, and can be read (part 5)

**Not clinically reviewed.** Built from published sources and our assumptions, each listed
(`docs/ASSUMPTIONS.md` 268–280) and labelled wherever it is used.

- **A patient whose clinical state changes** (`docs/ARCHITECTURE.md` §18): hidden dimensions moved
  by episodes — from what the patient came with, from a long-term condition meeting what is done
  (low blood glucose fasting on insulin), from the care itself (an infection acquired on the ward,
  likelier when care lapses) — worked out when someone looks, with every draw named so the same
  patient has the same luck in both arms of a trial. Raises that settle by themselves; episodes that
  give no warning. Off unless content turns it on: shipped runs are byte-identical.
- **Long-term conditions drawn together** by a new `patient_source` plug-in, by age and reason for
  admission, and written to the record as `Condition`s.
- **Vital signs and NEWS2 in the record**, as standard FHIR with codes verified on a terminology
  server; NEWS2 reproduced unchanged with the RCP's acknowledgement. The hospital's own practice —
  observations sooner as the score rises, a review by the team at 5, the response team at 7, a
  nurse's concern in words — happens at sourced rates and shows in the record as it happens.
- **A new request for agents**: `assessment`, a look at a patient now by the nurse of their ward,
  at a cost to the nurse's time. The response team is one, and busy while it attends; its
  attendance acts on an episode in progress and on nothing before one.
- **Content**: `community-200-clinical`, `community-adults-clinical`, `clinical`, calibrated to the
  sourced rates of moves to intensive care and team calls; and a labelled **demonstration**
  set-up, busier and sicker, which the judge refuses as a basis for any claim about a real
  hospital.
- **The judge's scenario 1 measures** (`wardsim-judge scenario-1`): time from first sign to
  response, unplanned moves to intensive care, harm (assumed), calls and needless calls, the
  team's load, nurse time taken by requests — each with the cases behind it.
- **The research** behind it: eight tracks, 211 register rows, each checked independently
  (`docs/research/findings/L/`). The guide to scenario 1: `docs/guides/SCENARIO_1.md`.
- **Fixed after an outside review, before release** (decision 431): a consequence's deadline no
  longer moves when an unrelated episode begins; an occurrence added during an exposure leaves it
  running; only observations may be missed outright; a look asked for writes its panel once,
  with its readings; harm is logged beside each unplanned move, as decision 423 says. The judge
  counts a move to intensive care at admission (and every need apart), reads episodes under way
  from the opening state, matches each sign to the response after it, counts each episode, counts
  staff time inside the measured period only, checks a pair as every pair is checked, and ships
  its scenario definition in its wheel. H97 was run again.
- **Fixed after a second review** (decision 432): a call is answered only by the service called;
  an effect's draws are
  named by the kind of episode; a consequence due between units waits for a unit; scores are
  written as whole numbers; misspelt clinical names are refused at load. Scenario 1's rates are
  per patient on a ward in the period, and a run set with repeats is refused. H97 was run again.

## 0.9.1 — released 17 December 2026 — a trial's clock, judged

- **A trial that sets its clock is judged** (decision 406). The judge refused every pair whose
  test runs were made with a `clock:` setting, WardSim's own sample included; it now accepts a
  difference in the clock under the declared difference `attached` when the other run has nothing
  attached, and refuses it otherwise. A new test takes a pair made by the runner with a clock
  setting through the real judge.
- **A trial with no `clock:` gets the simulator's clock, not the run manifest's** (decision
  407): a 1.5 s tail, a 600 s hold limit, a 120 s lease time to live. Before, its test runs had
  the manifest's, and the shipped manifests have no tail, so every lease came late. Its test
  runs' identities now carry the clock. Runs of the shipped manifests, and headless runs with the
  scripted client, are unchanged.
- **The hold limit is published** (decision 408): `ATTACHING.md` says what it is, that renewals
  count towards it, its default, and how a trial sets it (`clock.maxHoldSeconds`) and counts a run
  that reaches it (`limits.holdLimit: count`). The trial specification's schema describes each
  clock field. Requested by WardLab.

## 0.9.0 — released 17 December 2026 — the test clean-up

- **Tests no longer lean on time or on one another** (`findings/flaky-tests.md`, decisions
  396–405): every wait is for a state or an event, nothing asserts how long something took,
  every host a test makes is ended (`EngineHost.close()`), and a test that leaves an engine thread
  running fails. The trial runner's watch interval is a parameter. Six full runs under load
  passed.
- **Fixed in the engine**: stopping a run made and never started could close its log before the
  stop was recorded (`CHANGES_NEEDED.md` 25.5). No other run changes.
- **A slow tier** (`@pytest.mark.slow`, `make test-slow`): multi-week runs and whole calibrations,
  nightly on `main` with the real-stack tests (`.github/workflows/nightly.yml`), never on a pull
  request. CI's Python tests run in three jobs, through the same make targets as `make ci`.
- **Fewer, sharper tests**: incidental pins, sentence matches, duplicates, mirrors, import-only
  and one-time retirement checks removed; the files named after reviews dissolved into their
  features' files. The link check is a script (`make check-links`); the dead v0.5 modules of
  `wardsim_fhir` are deleted. Rules for new tests are in `CONTRIBUTING.md`.
- **New development dependency**: pytest-timeout (MIT).
- **The real-stack tests can no longer empty the development FHIR store**: the HAPI they empty is
  named by `WARDSIM_TEST_FHIR_BASE_URL`, which has no default (never `FHIR_BASE_URL`), and the
  engine they start as a process sends its record to memory. The nightly HAPI runs on port 8090
  with WardSim's settings, which emptying the server needs (`CHANGES_NEEDED.md` 28.5).

## 0.9.0 — the documentation cleanup (16 December 2026)

- **The documentation moved** from `docs/full-hospital/` to `docs/` (the architecture, the viewer's
  design, the records, `research/`, `findings/`), `docs/guides/` (attaching, trials, the judge,
  the calibrator, STRESS, embedding, the viewer's look) and `docs/history/` (the plans, now
  `DEVELOPMENT_PLAN_PART1.md` to `_PART4.md`; the reviews, part 1's now `REVIEW_PART1.md`; the
  prompts; the viewer's mock-up and screenshots; `PROGRESS.md`, frozen). `docs/README.md` is a new
  index. `docs/fhir-ig/` did not move. No numbered section changed its number (decision 394).
- **Deleted**, all at the tag `v0.5.0`: the nine v0.5 documents, `docs/FHIR.md` and `dev_prompts/`.
- **Rewritten**: the openings of `ARCHITECTURE.md`, `DOMAIN.md` and `CLAUDE.md`; `DEPENDENCIES.md`
  audited for 0.9.0, with the open-source-only rule; `deploy/README.md` (service names, bring-up
  order, health, the API's settings); `SECURITY.md` (identities and agent tokens);
  `CONTRIBUTING.md`, `NOTICE` (no MCP SDK), the README's table.
- **Every content identity moved**: eleven hashed package and standard files named the old paths.
  Committed calibrations report stale, and the generated configuration
  `community-200-conditions-us-california` fails its hash check until it is calibrated again
  (`CHANGES_NEEDED.md` §26). No run behaves differently.
- **A link check** (`content/tests/test_doc_links.py`) keeps every relative link and every
  backticked `docs/` path in the documentation true.

## 0.9.0 — part 4: the trial runner (built 15 December 2026)

### The trial runner (new, outside the simulator)

- **`wardsim-trial`** (`trial/`): `check` loads and checks a trial specification and runs nothing
  (H74). The runner's own stack (`trial/wardsim_trial/stack/`): four services under a
  `wardsim-trial…` project, only the API published, credentials required (H76).
- **`wardsim-trial plan | run | resume | add-seeds | judge | report`** (H80–H81): one test run
  driven through its lifecycle (hooks as commands or HTTP; ready, alive, stop with grace; nine
  outcomes); a trial of arms and comparisons with a ledger written ahead, crash recovery, a pin,
  repeats, carried state, the gate of T15 and a report that asks first whether the hospital did
  the same work.
- **The judge** (H82, version 0.9.0): throughput measures; a measure on one side only named;
  repeats averaged within a seed with their spread; no interval for dependent runs; the pair
  report's new order; `dues-dropped-per-day` and the interruption guards fixed.
- **The sample** (H83): `samples/early-beds/`, a test instrument that harms on purpose, attached
  over the network; a full trial and a short one.
- **The guide** (H84): `docs/full-hospital/ATTACHING.md`, every example tested; `TRIALS.md`
  around the runner; `--viewer`.
- **Contracts** (H74): `wardsim.attachment/1` (how a system is attached), `wardsim.run-card/1`,
  `wardsim.return-card/1`, `wardsim.trial/1`, `wardsim.trial-outcome/1`,
  `wardsim.trial-ledger/1`, `wardsim.trial-pin/1`; the run-set index's form 2 (a run keyed by seed
  and repeat, with the trial's outcome). Each marks which fields may be kept.
- **After the code review and the real stack** (16 December 2026): the review's ten findings and
  its smaller list fixed (`findings/part4-code-review.md`); and three found on the stack: a
  reference with an empty id is no longer written (HAPI refused it, so the conditions hospital
  could not be made on the stack), the record server's version count left out of the simulation
  digest, and an agent's lease on an event it had just been sent no longer refused as "not yet
  published".

### The simulator and its API

- **A live run from a run set** (H75): `POST /api/sim/runs` takes `runSet`, `seed`, `clock`,
  `attachments` and `attempt`; it answers at once, makes the run behind the answer, and is
  idempotent by `attempt`. The run is the one `wardsim run set` makes (one path,
  `settings_for_run_set`). `GET /api/sim/state` says `made` and the attempt id.
- **A write after a run is made and before it starts is refused** (409, H75).
- **`GET /api/observer/health` gives the simulator's build; `GET /api/observer/runs/{run}/bundle`
  packs a sealed run's bundle** (H75).
- **An attached run's clock is part of its identity** (`runSpec.clock`, only when something is
  attached; assumption n).
- **The stored event stream is emptied when a run is made** (H76).
- **`WARDSIM_REQUIRE_IDENTITY=1`**: an empty token table refuses instead of opening (H76).
- **Signed tokens per agent** (H77): a JWT from the issuer of one of the run's attachments is an
  `agent` named `<label>:<agent id>`; `POST /api/sim/attachments/{label}/keys` hands in a key set
  the runner read from a file. Public keys only; WardSim makes and holds no secret of a system's.
- **Correlation** (H78): an attachment's request must name its run (`X-WardSim-Run`), and none
  is taken once the run has ended; `GET /api/stream` takes an identity, resumes from
  `Last-Event-ID`, narrows by `?subject=`, and an attachment's stream closes when its run ends;
  `traceparent`/`tracestate` kept on `work/start`, `work/finish` and timers;
  `POST /api/sim/notes`; `POST /api/sim/drain`; the gateway sends its request id to the FHIR
  server as `X-Request-ID`.
- **The clock when attached** (H79): with something attached, the clock waits a tail only after
  an instant that published a followed subject (declared `follows`, or a stream's `?subject=`);
  every lease from an attachment says which event it answers (`after`) and is written down as
  late if the clock had left it.

## 0.8.0 — unreleased (prepared 15 December 2026; not tagged) — part 3: judges, a calibrator, and trials

Version 0.8.0 in every package. Four pieces with written contracts between them
(`docs/full-hospital/ARCHITECTURE.md` §12.1): the simulator, a judge, the calibrator, and trials.
None of it judges inside the simulator.

### Judges, standards, calibrations (new, outside the simulator)

- **`wardsim-judge`** (`judge/`): `describe`, `standard`, `population` and `baseline`. Measures
  are forms in code and definitions as data (`judge/measures/`); a figure is compared only with a
  measure whose specification matches it field for field; statuses say what could not be
  compared and why; a pair gives paired differences with a 95% interval and markers for the
  viewer. `docs/full-hospital/JUDGE.md`, `TRIALS.md`.
- **Standards** (`standards/`): `us-national` and `us-california`, every figure with a source
  that was opened. Adding a standard, a region or a country is adding files.
- **`wardsim-calibrate`** (`calibrator/`): the population stage with no simulation, then the
  hospital stage with the population fixed; four endings; resume; `check`. Calibrations of the
  conditions hospital to the nation and to California, as content packages and configurations.
  `docs/full-hospital/CALIBRATOR.md`. A calibration ends a run past `budget.run_limit_minutes`,
  trims each run once judged (logs gzipped; a judge reads `log.ndjson.gz`), counts a screening
  effect only past the seeds' own spread, and names a required figure out of reach.
- **`wardsim population sample`**: the patients a population brings, with no hospital; it
  predicts a run patient for patient.

### Fixed

- **A run could hang forever** (H71): a "look again" asked for a moment the clock could not tell
  from now (late in a long run) fired at the same instant without end. A look now goes to the
  next moment after now. Runs that never hit it are unchanged.
- **A run stopped at its time limit could be reused as finished** (review of PR #2).
  `identity.json` now carries `completed`. Only a completed run is reused, and the judge refuses
  a bundle whose run did not complete.

### For anyone reading a run bundle

- **H61 — every bundle says what it is.** `identity.json`: the simulator build, the effective run
  specification and its digest, the mechanisms the configuration turns on, the measured window,
  and — when the run is closed — the simulation digest ("the same run"). `opening.ndjson`: the
  state the measured period opened with, as log entries. Both are the run bundle contract
  (`wardsim_contracts.bundle`, JSON Schema `BundleIdentity`, `LogEntryEnvelope`).
  `wardsim run convert <bundle>` brings an older bundle to this form without changing its log;
  `wardsim run diff` now says whether two bundles are the same run.
- **H62 — runs with no services.** `wardsim run start <manifest> --seed <n>` and
  `wardsim run set <file>` (the run set contract, `RunSet`, `RunSetIndex`). Nothing is attached to
  a run unless it says so.

### For the operator

- **H64 — a configuration chosen at run time.** `POST /api/sim/runs` takes `configuration` (a file
  under `content/configurations/`), or `hospital`, `population`, `behaviour` one by one: packages
  that stand in for the manifest's, each only for one it extends. The viewer's operator bar offers
  the configurations a manifest can run on. `wardsim content tunable` lists every number a
  calibration may move.

### Agent-visible

Nothing: the shipped manifests run byte-identically. In `community-200-conditions` only, operating
lists are booked by each case's expected length (H63), which changes when booked patients come.

## 0.7.5 — unreleased (prepared 11 December 2026; not tagged) — part 2.5: the conditions real hospital failures grow from

### Agent-visible

Nothing changes for an agent running against the shipped manifests: their runs are byte-identical
to 0.7.0's. The new manifest `hospital-two-weeks-conditions` (M12) writes, beside what 0.7.0 does:

- **A team for an admitted patient** — a `CareTeam` (`team-<patient>`, `status: active`) when the
  team responsible for them takes them up, naming its `participant`; a patient may lie on a ward
  that is not their team's (placed outside their service). The `participant` changes when cover
  takes the patient over, and the `CareTeam` becomes `inactive` with a `period.end` when the team
  lets them go (R5).
- **Observations of an abstract level** — an `Observation` coded `condition-level#level` with a
  `valueQuantity` each time a ward observes a patient; the simulator's patients have one abstract
  level, not vital signs. A ward calls a rapid response at level 4 (worry at 3); a response is an
  `Encounter` of its own.
- **Readiness to leave** — an `Observation` coded `condition-level#ready-to-leave`, written when it
  is recorded, which may be late or never.
- **Intentions** — a `Task` (`status: requested`, `intent: plan`, code `intention#follow-up`) for a
  follow-up intended at discharge or after a clinic visit, `completed` when someone acts on it. An
  open `Task` is an open loop: no due date, and nothing marks it as lapsed.

What an agent cannot read, by design: who knows what; anyone's message load; a patient's true
level between observations.

## 0.7.0 — unreleased (prepared 11 December 2026; not tagged) — part 2: the whole hospital and its viewer

### Agent-visible

Changes to what the record holds or what an event carries, in the phase that made them, for
outside agent systems to read.

- **H29 — who things are, in the record.** A `Patient` gains `name`, `birthDate`, `gender` and an
  `identifier` of type `MR` (HL7 v2 table 0203) when their registration is written; in the
  reference hospital that is the emergency department's arrival. A `Practitioner` gains a
  `name`. A place's `Location.name` is what staff call it (`Bay 3`), not its id; units and the
  site have names too. Every name is drawn and put together at random: nobody real.

- **H30 — why a patient came.** Every emergency `Encounter` gains a `reasonCode` at registration,
  in the content code system `reason-for-visit` (the ten commonest NHAMCS reasons, a hip injury,
  and any other reason). A patient on one of the seven researched conditions' journeys gets a
  `Condition` coded in SNOMED CT when a clinician has seen them.

- **H31 — staff qualifications, and beds nobody can staff.** A `Practitioner` lists its
  `qualification`s and a `PractitionerRole` its `specialty`, in the code system `qualification`.
  A place that is free but that nobody on its unit has room to look after is shown with
  `Location.operationalStatus` `C` (closed, HL7 v2 table 0116). Only in units whose content gives
  a caseload; the reference emergency department has none.

- **H32 — staff who move, and absence with a reason.** A `PractitionerRole` may carry a
  `home-unit` extension (while its `location` is another unit) and `may-work-in` extensions;
  while absent, `notAvailable` says why and since when. A `Task` may now name a `Practitioner` in
  `for` and a unit in `location`: for the hospital's staff-move service that asks to move them,
  and the Task ends `completed` or `rejected` with a `statusReason`.

- **H35 — devices in the record.** A `Device` now says where it is (`location`: a bed, or a
  unit's store), whose it is (extension `owning-unit`), what staff call it (`deviceName`), and is
  `inactive` while out of service for a fault or maintenance.

- **H37 — what agents can tie together.** Every event that follows from an agent's write names
  it in a new CloudEvent attribute, `causedby`; the answer to the write carries the same id in
  `X-WardSim-Request`. Every answer from `/fhir` and `/api/sim` carries `X-WardSim-Run`,
  `X-WardSim-Sim-Time` and `X-WardSim-Sequence`.

- **H41 — wards and critical care in the record.** Inpatient `Encounter`s (class `IMP`) for a
  ward or critical-care stay; ward and ICU beds as `Location`s with their bed status; a patient
  admitted straight to a ward is registered there (`Patient` identity, as at the emergency
  department).

- **H42 — no stand-ins.** Imaging, the laboratory and transport are units: their `Location`s,
  `Device`s (X-ray machines, CT scanners) and staff are in the record. The `HealthcareService`s
  for imaging, laboratory tests and bed placement are no longer marked `not-addressable`.

- **H43 — bookings.** Operating lists and clinic sessions are `Appointment`s a day ahead
  (`booked` → `arrived`, or `noshow`, `cancelled`); an operation is a `Procedure`. Operating
  rooms, recovery bays, consulting rooms and the clinic waiting room are `Location`s.

- **H44.** No change to what agents see beyond more of the same: disruptions appear in the record
  as their effects (absent staff, devices out of service, a ward's beds `C` while it is closed).
- **H45.** No change to the agent face. Run bundles gain `view/`, an index for the observer face.

- **H46.** No change to the agent face. The observer face gains playback: the runs with a view
  index, and each index file, read from the bundles. Agents are refused, as on the rest of it.

- **H47.** No change to the agent face; `/api/stream` still carries only what agents may observe.
  Observers gain their own stream of every log entry, and the state of a run in progress now.

- **H48.** No change to the agent face. Run bundles keep the hospital's layout; the view index
  carries it, with the run's seed and start.

- **H53.** No change to the agent face. The view index's series gains `behind`: places whose
  record says other than the truth, every five minutes.

- **H56.** No change to the agent face. The UI's dashboard is replaced by the viewer; the EHR
  pages remain.

- **H57.** No change to the agent face. The viewer can be embedded by an allowed origin and
  speaks a `postMessage` contract (`docs/full-hospital/EMBEDDING.md`), with markers from outside.

### Fixes after the review of R2 (R3)

- **Agent-visible:** a write made in a run that has since ended is answered `409` and not applied
  in the next run. An undo never wipes out a later write, and never deletes a resource that a
  matched conditional create left alone. A write is refused with 503 when the gateway cannot read
  what the resource held before it. A write the engine is slow to settle is asked about, not
  undone.
- Comparing two runs from a snapshot plays from their start.

### Fixes after the review of R1, and the viewer's look (R2)

- An agent's identical retry is never undone; a write whose answer is lost is asked about, and
  answered 202 when nobody can say; writes need the engine; writes to one resource are in order
  across requests, conditional ones included.
- The record server is emptied on positive evidence only; a replay is offered once it is ready.
- The broker takes any connection: R1's logins removed (a future enhancement).
- The viewer in colour, with what is selected shown everywhere, a clearer detail panel, and a trail
  on record pages that leads back to the patient.

### Fixes after the review of part 2 (R1)

- A new run starts with an empty record server; a write the hospital did not take is undone and
  answered 503; writes reach the engine in commit order; a delete is a `record.deleted` event; a
  write while paused is taken at that moment; a run whose record server fails ends `FAILED`.
- NATS requires a login; the agent login reads the event stream only.
- View index format 2 (rebuild older bundles with `wardsim run index`); `/api/observer/live` is a
  position; the observer stream resumes from `?after=` or `Last-Event-ID`.
- A device library with SNOMED CT codes and a `DeviceDefinition` for each kind; ventilators, ward
  monitors and pumps, portable X-ray units.
- Absences and moves by `rostered_at`; shift frictions by role; register rows for every size and
  staffing figure; corrections from real sources.
- Twenty-two viewer fixes, among them names as each moment had them, lists that keep their own
  state, playback by elapsed time, and the Record lens drawn from the record alone.

### Engine and content

- **H27** — finished patients and cases leave memory once in the log; triage is first come,
  first served; a wait can be counted from a named point; the first unit's baseline.
- **H28–H39** — research for the whole of part 2 (`parameter-register.csv` to 154 rows);
  descriptive data in the record only; why a patient came; staff qualifications, caseloads, beds
  nobody can staff, moves between units, absence with a reason, breaks, handover, staying late and
  who has noticed; equipment kinds, lending, faults, maintenance and history; places, waiting areas
  and patients in transit; what a run records about itself (`involves`, causes, simulated time on
  answers); the other ways a record goes wrong; extension patches, sign-offs and interruptions.
- **H40–H43** — every unit of the reference hospital modelled, with no stand-ins: the emergency
  department with its devices and a layout; five wards, intensive care, bed placement and
  environmental services; imaging, the laboratory and porters; an operating suite and an
  outpatient clinic run to bookings.
- **H44** — a library of six disruptions (a new `close_unit` change); manifests for the whole
  hospital; a four-week soak that completes, replays exactly and holds memory flat.

### Viewer and replay

- **H45–H47** — the view index of a run bundle, built from the log alone (`wardsim run index`);
  playback over the observer face; an observer stream and a live partial index.
- **H48–H55** — the viewer (`/viewer`): the player and its address; one unit model for every unit,
  at three sizes; selection, the detail panel and the trail; six lists; record pages for a patient,
  a member of staff, a device and a unit, with the record graph; the Truth, Record and
  Where-they-differ lenses; the full timeline; measures, schedules, transit and conversations.
- **H56–H58** — live viewing and the operator's controls in the viewer, replacing the dashboard;
  embedding with a `postMessage` contract and markers; clips; two runs side by side.
- **H59** — budgets on four weeks met; small screens, keyboard and wording.

## 0.6.0 — unreleased (prepared 9 December 2026; not tagged)

A rebuild. WardSim is now a general hospital simulator; the v0.5 operating-room simulator is
retired and preserved at the tag `v0.5.0`. Nothing from 0.5 is compatible with 0.6.

### Added

- **A new engine** under `engine/`: a kernel (clock, named random streams, truth store, run
  log, run bundles, snapshots), ten plug-in interfaces with defaults and contract tests, a world
  that runs any hospital described as data, and a record kept apart from the truth.
- **Content packages** under `content/`: hospitals, populations and behaviours as separable
  packages over shared vocabularies, combined by a run manifest. The engine names no kind of unit.
- **The reference content**: a 200-bed community hospital with its emergency department
  modelled and every other service a declared stand-in; a second hospital that divides the same
  work differently; an adult emergency population from public data; three behaviour packages
  (`plain`, `human-limits`, `stale-record`).
- **The agent face**: a FHIR gateway that captures every write and gives it its effect before
  answering; a CloudEvents event stream; messages to simulated staff with replies; holding the
  clock while working; timers.
- **The observer face**: the whole run log, the truth, neutral measures, and where the record
  differs from the truth. Closed to agents.
- **Run bundles, replay and snapshots**: every run leaves a bundle; a run with agents can be run
  again exactly without them; a warm-up run leaves a snapshot later runs start from.
- **Consequences of delay** (operational only), **human limits** in staff behaviour, and **a
  record that lags the world**.
- **The FHIR implementation guide source** under `docs/fhir-ig/`, kept true by tests.
- The `wardsim` command: `content` (list, validate, check, check-run, verify-codes, catalogue,
  bpmn) and `run` (list, inspect, diff, replay, warmup).

### Removed

- The v0.5 scenario engine, effects, built-in handlers, metrics and scorecards.
- The command catalogue and the `/api/commands` endpoints.
- The MCP server.
- The five scenario packs and `scenarios/`.
- The operating-room views of the UI.

### Changed

- The API: runs are created from run manifests (`POST /api/sim/runs`, `GET /api/manifests`).
  There is no scenario selection, no step, no metrics endpoint.
- The UI is an operator's console: run controls, the clock, the event stream, FHIR pages.
- Deployment: content is mounted rather than built into the image; run bundles and snapshots
  live on a working volume; JetStream stores the event stream.

### Fixed before release

- The opening write of a run to a FHIR server is ordered so that what is referred to is written
  first.
- A run that cannot be created leaves the engine idle.
- Measures of a finished run are computed from its whole log.
- Service images start without the network and carry no development tools.

### Known gaps

See `docs/full-hospital/REVIEW.md`.
