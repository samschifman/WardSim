# Development plan, part 3 — judges, a calibrator, and trials

Phases H61–H72. Written 11 December 2026; **revised 14 December 2026** after an independent
review and Sam's account of how the tools will be used (§8). For a model that will build it
without further conversation. It follows part 2 (`DEVELOPMENT_PLAN_PART2.md`, H27–H60) and part
2.5 (`DEVELOPMENT_PLAN_PART2_5.md`, M1–M13), both built.

**What this part delivers**

Four things stand apart, with a written contract between each pair (§4):

1. **The simulator** runs a configuration and a seed and writes a run bundle. It exists. It
   gains a way to run a described set of runs with no services, and nothing else.
2. **A judge** reads finished bundles and a reference and writes a **judgement**. It changes
   nothing. The reference is a **standard** (national or regional figures) or a **baseline**
   (the same configuration and seed, run with one declared difference). One judge is built here;
   others can be written against the contract and used in its place.
3. **A calibrator** proposes settings, asks the simulator for runs, asks a judge to judge them
   against a standard, and writes a **calibrated configuration**: named content packages any run
   can choose. It is run rarely.
4. **A trial** is how something attached to a run — in time, a multi-agent system — is tested:
   a baseline set and a test set that differ in one declared way, judged against each other. It
   is run often. Here it is a described format and a judge command, shown with a script standing
   in for agents; no trial tool is built.

Judges serve both the calibrator and trials. **A calibration is never driven by a trial**: the
calibrator runs with nothing attached and accepts only judgements against a standard.

No agent and no AI model is added anywhere. The simulator itself still does not judge.

---

## 0. How this plan is worked

§0 of `DEVELOPMENT_PLAN.md` applies in full, with the additions in §0 of part 2: build straight
through; one review, after H72; commit locally after each phase (`H<N>:` prefix), never push,
merge or tag; assume, log with **[A]** in `DECISIONS.md` (a new §29, numbers continuing from the
last used) and in `ASSUMPTIONS.md`, and continue; research before numbers; never hand-write a
code or a citation; a `CHANGELOG.md` entry in each phase that changes what an outside party sees.

Additions for this part:

- **A structural gap is fixed in the model, never tuned away.** If a measure cannot be brought
  into range without a setting leaving its sourced range, the calibrator says so and the gap
  goes into `CHANGES_NEEDED.md`. It is a finding, not a failure.
- **Long runs go in the background and in parallel**, one process a run. Measure how long a
  two-week run of the conditions hospital takes before planning a calibration, and record what
  each calibration cost in `PROGRESS.md`.
- **Shipped runs stay as they are.** `content/tests/test_runs_unchanged.py` holds; anything this
  part adds to the engine or loader is off until asked for.

## 1. What to read before starting

`CLAUDE.md`; `docs/full-hospital/ARCHITECTURE.md`; `PROGRESS.md` from H27 on; `REVIEW_PART2.md`
and `REVIEW_PART2_5.md`; `CHANGES_NEEDED.md` §7 and §9 on; `findings/H44-soak.md`;
`findings/M12-scenarios.md`; `research/findings/K/K3-verified.md`; `scripts/soak.py`,
`scripts/soak_report.py` and `scripts/baseline.py`;
`engine/wardsim_content/wardsim_content/resolve.py`, `schema.py` (`Parameter`, `Value`,
`Override`, `PackageSelection`, `WarmUp`) and `loader.py`;
`services/sim-engine/wardsim_engine/host.py`, `warmup.py` and `snapshots.py`;
`engine/wardsim_world/wardsim_world/measures.py` and `harness.py`;
`content/behaviours/conditions/`, `content/hospitals/community-200-conditions/`,
`content/populations/community-adults-conditions/`; `research/parameter-register.csv`;
`docs/DOMAIN.md`; `docs/full-hospital/EMBEDDING.md` (the markers file).

## 2. Rules that bind every phase

1. **The simulator does not judge.** Nothing under `engine/`, `services/`, `shared/`, `content/`
   or `ui/` holds a target, a standard, a score or a verdict, and none of them imports a judge
   or the calibrator. A test enforces it (H61).
2. **Judges and the calibrator are outsiders, and strangers to each other.** `judge/` and
   `calibrator/` each import `wardsim_contracts` and nothing else of WardSim's, and neither
   imports the other. The calibrator reaches the simulator and a judge **by command only**.
   Tests enforce it (H61).
3. **The contracts are the interface** (§4). A judge that honours the judgement contract can be
   used by the calibrator and by a trial with no change to either. H69 proves it with a second
   judge.
4. **Outcomes, not behaviour** (Sam, 11 December 2026). A judge measures what happened to
   patients, staff, places and the record. It never inspects what an agent did or how.
5. **Measures must be wide enough to catch harm done elsewhere.** Every reference names
   **guard** measures beside the outcomes it cares about. A report never shows an outcome
   without its guards.
6. **A judge reads the truth, from the bundle.** Agents see only the record.
7. **A judge gives no single number.** It reports each measure against the reference. Which
   measures are required, how they combine into one distance, and what disqualifies a candidate
   belong to a **calibration's specification**, because they are that calibration's choices and
   a trial has no use for them. The distance is never called a score.
8. **Two numbers are compared only if they measure the same thing.** A standard states, for each
   figure, the patients it covers, where its clock starts and stops, the statistic, and what was
   done with patients still in care. A judge compares only where its own measure matches on all
   of these; otherwise it says "not comparable" and why (H65–H67).
9. **A measure that cannot be computed is never a reason to look better.** Too few cases, or
   none, is reported as such. In a calibration a required measure that is unavailable
   disqualifies the candidate (H69).
10. **Every figure in a standard has a source that was opened.** No figure is invented and no
    citation is written from memory.
11. **Sourced settings move only inside their source's range.** Settings marked `Assumed` or
    `Low` are the free ones, inside stated bounds. A calibration never edits the packages it
    started from; it writes new packages that extend them, and running it again replaces only
    its own output.
12. **Every number in content traces to a research row or to a recorded calibration.** Content
    still holds settings only — never a target or a standard.
13. **One run proves nothing.** Every judgement is made over several seeds and reports the
    spread. A calibration tunes on some seeds, revises on others, and is checked once on a third
    set it has never seen (H69).
14. **Same inputs, same result.** Judges and the calibrator draw nothing from the clock or an
    unseeded generator. What "same" means for a run, a judgement and a calibration is defined by
    their identities (§4.5).
15. **Open-source only**, as everywhere. Prefer the standard library; a numeric library is
    allowed if OSI-approved and recorded in `docs/DEPENDENCIES.md`.

## 3. Decisions already taken

Sam's — record them in `DECISIONS.md` §29 as **[D]** in H61:

| # | Decision | When |
|---|---|---|
| a | A judge is built in this project. It needs no agents and no AI | 11 Dec |
| b | Judges are separate from the simulator, using only public faces. The simulator's rule against judging stands | 11 Dec |
| c | A judge is measures, a reference and a comparison. **The calibrator is a client of a judge, not part of one**; so is a trial. Judge and calibrator are separate tools at the top of the repository, with clean interfaces between simulator, judge, calibrator and trial. Different judges may be written | 14 Dec, replacing "a judge plus a loop" |
| d | A judge measures outcomes, not behaviour. Side effects are caught by measuring widely | 11 Dec |
| e | Calibration is to national standards, and to regional standards as well | 11 Dec |
| h | A calibration's result is stored as named content packages beside the base ones, committed, and a run chooses one by name at run time. Several configurations, and several versions of one, may be on disk at once | 11 Dec |
| k | Calibration is run rarely and trials often. A calibration is never based on a trial | 14 Dec |
| l | **The configuration calibrated is the conditions hospital** (`community-200-conditions`, `community-adults-conditions`, behaviour `conditions`): real hospitals have these frictions, the published figures reflect them, and it is where agents have something to mend. Its Assumed and Low settings, behaviour settings included, are the free ones | 14 Dec |

Assumed by this plan — record as **[A]**, each open to Sam at the review:

| # | Assumption | What would change it |
|---|---|---|
| f | "National" is the United States, as the register's sources are | Sam names another country |
| g | The first region is California: mandated nurse-to-patient ratios and public hospital data, so inputs and outcomes both differ in documented ways | Sam names a region; or H65 finds the data too thin and takes the region with the best data |
| i | `scripts/soak_report.py` moves into the judge. `scripts/baseline.py` stays: it guards the engine against accidental change | — |
| j | The scripted client stands in for "something attached to a run" in trials. It is a script, not an agent | — |
| m | The record behaviours (stale, wrong, gappy, local practice) are judged, not tuned, and are off in calibration runs | Sam wants a calibrated hospital with an imperfect record |
| n | Inside a standard's band every value is equally acceptable; among candidates all inside, the one that moved the fewest settings least far wins | Sam wants the centre of the band preferred |
| o | The plain hospital (`community-200`) is not calibrated. It stays the idealised one | Sam wants both |

## 4. The shape of what is built

### 4.1 Where things live

```
shared/wardsim_contracts/   the contracts of §4.2, as models with JSON Schema
standards/                  reference sets: data only, usable by any judge
  us-national/              standard.yaml, sources.csv, README.md
  us-california/            the same, plus inputs.yaml
judge/
  wardsim_judge/            bundle reading, measures, comparison, report
  measures/                 this judge's measure definitions, as data
  tests/
  cli                       `wardsim-judge standard | baseline | describe`
calibrator/
  wardsim_calibrator/       specification, screen, search, check, writing packages
  calibrations/<name>/      a calibration's specification, provenance and reports
  tests/                    with a second, minimal judge among the fixtures
  cli                       `wardsim-calibrate run | resume | check`
content/
  hospitals/<base>-<set>/   a calibrated hospital: extends <base>, states only what differs
  populations/<base>-<set>/ and behaviours/<base>-<set>/, where their settings moved
  runs/                     manifests, unchanged; a run names the configuration to use
docs/full-hospital/JUDGE.md, CALIBRATOR.md, TRIALS.md
```

Run bundles and caches stay under `working/`, uncommitted.

### 4.2 The contracts

All in `wardsim_contracts`, each versioned, each with a JSON Schema from `make schema`.

| Contract | From, to | What it says |
|---|---|---|
| **Run bundle** | simulator to judge | The files of a bundle, the log entry envelope, the named points and entry kinds, the resolved parameters, and the bundle's identity (§4.5) |
| **Run set** | calibrator or trial to simulator | A manifest; the configuration (packages) to run it on; overrides; seeds; length; the warm-up; and what is attached, **nothing by default**. Optionally one **declared difference** from another run set (§4.4) |
| **Judgement** | judge to anyone | Who judged (judge name and version, digest of its measure definitions); against what (the standard and its digest, or the baseline's bundles); which bundles; and per measure: value by seed, mean and spread, how many cases, **status** (`compared`, `too_few`, `unavailable`, `not_comparable` with the reason), role (outcome or guard), the reference figure and band, and the difference. No overall number |
| **Judge command** | calibrator or trial to judge | `<judge> standard --standard <dir> --out <file> <bundles…>` and `<judge> baseline --baseline <bundles…> --run <bundles…> --out <file>`, each writing a judgement and exiting non-zero with a message when it cannot; `<judge> describe` lists the measures it can supply. Any program honouring this is a judge |
| **Calibrated configuration** | calibrator to content | Packages that extend the ones calibrated, holding only what differs, each changed value carrying where it came from (§4.6) |

### 4.3 Standards and measures

A **standard** is a folder of data under `standards/`. `standard.yaml` lists figures. Each gives
the measure it speaks to **as a specification, not a name**: which patients (cohort), where the
clock starts and stops (named points), the statistic (median, mean, a quantile, a share, a
rate), what is done with patients still in care at the end of the window, and the unit; then the
figure, a band (from the source's own spread where it gives one), its role, and the row of
`sources.csv` it comes from. A regional standard may carry `inputs.yaml`: sourced settings that
differ in the region, each with its own source.

A **measure definition** belongs to a judge: data naming the hospital's points and units, with
the same fields. The judge compares a figure with a measure only where the fields match, and
otherwise reports `not_comparable`. The judge's code knows the forms; its data names the
hospital; its code names nothing of it.

A measure is computed over a window that leaves out the warm-up and returns a value and how many
cases it rests on. A standard may state the fewest cases a comparison needs.

**Guards.** The facts of harm and load part 2.5 put in the log are carried as guard measures:
dues lapsed and help not given; responses late or not called and what came of waiting;
intentions left open and for how long; facts lost when work changed hands; work sent to someone
away; message load; days placed outside the patient's service; slots lost; steps out of step.
With those of part 2: staff (breaks, staying late, interruptions), other units (boarding, beds
nobody can staff), who benefits (waits by acuity, as quantiles), devices, the state of the record.

### 4.4 Baselines and trials

A **pair** is two run sets with the same manifest, configuration, overrides, warm-up, length and
seeds, and **one declared difference**: something attached, or a named change such as a
disruption script. The judge accepts a pair only when the bundles show exactly that difference
and no other; it refuses anything else, naming what differed.

A **trial** is a pair where the difference is something attached. The baseline set can be run
with no services; the test set is run on the live stack with the thing attached, and its bundles
are handed to the judge by path. H62 proves the two ways of running give the same run when
nothing is attached, without which no trial means anything.

A baseline judgement gives, per measure, the paired difference by seed, its mean and an interval
over seeds, and "no difference shown" when the interval spans zero.

### 4.5 Identities

| Thing | Its identity | Used for |
|---|---|---|
| A **run** | Simulator build; digest of the effective configuration (packages and resolved parameters); warm-up; seed; length; what is attached | Reusing a finished run; refusing to compare runs on different configurations |
| A run's **simulation digest** | A digest of the log's simulation entries, leaving out execution details (the run's id, wall-clock times, host names) | "The same run" — what must be identical across processes and across the two ways of running |
| A **judgement** | The bundles' simulation digests; the judge's name, version and measure digest; the standard's digest or the baseline's digests | Reusing a judgement; judging old runs afresh when a standard changes |
| A **calibration** | Its specification's digest; the calibrator's version; the judge's identity; the standard's digest | Regenerating and checking committed packages |

The bundle contract lists which fields are execution details. Everything else in the log must
match for two runs to be the same.

### 4.6 The calibrator

A **calibration specification** names:

- the manifest and the configuration to calibrate; the judge command; the standard;
- the **tunable values**, each by its address (H64), with bounds, step and any constraint;
- the **objective**: the measures that are **required** and the fewest cases each needs; the
  weight of each term; how distance is taken (zero inside the band, the squared excess in bands
  outside it, assumption n); and the **disqualifiers** — guards with a limit no candidate may
  pass, whatever else it gains;
- three sets of seeds: **tuning**, **validation** and **final**; and how many seeds screening uses;
- the margin by which validation and final distance may exceed tuning distance, **fixed before
  the search**;
- the budget, in **candidate evaluations** and in runs (one candidate on five seeds is five
  runs; retries count); the parallelism; the calibrator's own seed.

It works in four steps. **Screen**: move each tunable value alone, low and high, on the
screening seeds; record which measures respond; drop and report those that move nothing.
**Search**: a bounded search without derivatives over what is left; each candidate is run on
all tuning seeds with nothing attached, judged by the judge command, and its distance computed
by the calibrator from the judgement. A candidate with a required measure not `compared`, or
past a disqualifier, is out. **Validate**: the best candidates are judged on the validation
seeds; if the margin fails, the free settings are reduced and the search repeated — validation
seeds may be used for this as often as needed. **Final**: the chosen candidate is judged once on
the final seeds. If that fails the margin, the calibration reports the failure and writes no
configuration; a revised specification must name fresh final seeds.

Each candidate is warmed up afresh under its own settings and seed, through the manifest's
warm-up; no snapshot is shared between candidates.

When done it writes:

**The calibrated configuration, in `content/`.** For each package whose settings changed, a new
package that `extends` it and holds only the parameters that differ, named for the base and the
standard (`community-200-conditions-us-national`). Each changed value keeps its `traces_to` and
gains a `calibrated` entry: the value it replaced, the standard, and the calibration's name and
digest. A regional standard's inputs become sourced parameters in the same packages. A manifest
is run on the calibrated configuration by naming it at run time (H64).

**The record of the calibration, under `calibrator/calibrations/<name>/`:** the specification,
`provenance.json` (identities of §4.5, every candidate with its settings, judgement identity,
distance and why it was dropped if it was, the digests of the packages written), `report.md`,
and `unreached.md` — measures still outside their band, which settings were at a bound, and
measures that were `not_comparable`.

A calibrated package is generated: it carries a header saying so and is not edited by hand. A
test regenerates each committed one from its provenance and fails if they differ.

### 4.7 What the simulator gains

None of it judging: a command that runs a run set with no services (H62); a simulation digest
and a build identity in every bundle (H61); addressable, ranged, constrained tunable values, and
a place on a parameter to say a calibration set it (H64); running a manifest on a named
configuration (H64).

## 5. Sequence

| Phase | What | Depends on |
|---|---|---|
| H61 | Start: decisions, the contracts, the walls, the three skeletons | parts 2 and 2.5 |
| H62 | Running sets of runs with no services; the same run both ways; warm-up | H61 |
| H63 | A structural gap closed: operating lists booked by expected length | H61 |
| H64 | Tunable values with addresses, ranges and constraints; configurations chosen at run time | H61 |
| H65 | Research: the national standard, a regional one, each figure with what it measures | H61 |
| H66 | Measures, computed from a bundle | H61 |
| H67 | Judging against a standard | H65, H66 |
| H68 | Judging a pair; a trial shown end to end | H62, H66 |
| H69 | The calibrator, proved with two judges | H62, H64, H67 |
| H70 | The conditions hospital calibrated to the national standard, and tried | H63, H68, H69 |
| H71 | Calibrated to a region | H70 |
| H72 | Documents, release 0.8.0, and the hand-over | all |

H62–H66 do not depend on one another and may be taken in any order.

---

## Phase H61 — Start

**Do**
- Confirm parts 2 and 2.5 and their fixes are committed and `make ci` is green.
- Record §3 in `DECISIONS.md` §29 and `ASSUMPTIONS.md`. Update `CLAUDE.md`: this plan is the
  current one; the simulator does not judge; `judge/`, `calibrator/` and `standards/` are
  outsiders.
- Create `judge/wardsim_judge` and `calibrator/wardsim_calibrator` as workspace members, with
  SPDX headers, lint, `mypy --strict` and tests in `make ci`. Create `standards/` with a README.
- **The walls**, as tests: (1) nothing under `engine/`, `services/`, `shared/`, `content/`,
  `ui/src` imports or names a judge, the calibrator or a standard, and none holds a file of
  targets; (2) `judge/` imports no WardSim package but `wardsim_contracts`; (3) `calibrator/`
  likewise, and does not import `wardsim_judge`; (4) `standards/` holds no code.
- **The contracts** of §4.2 as models in `wardsim_contracts`, with JSON Schema. For the bundle:
  the files, the envelope, the named points and entry kinds (part 2.5's included), the resolved
  parameters, and the list of fields that are execution details.
- **Identities in the bundle**: a simulator build identity and the effective-configuration
  digest written at creation; the simulation digest written at close. `wardsim run inspect`
  shows them; `wardsim run diff` says whether two bundles are the same run by §4.5.
- `wardsim_judge.bundle`: open a bundle through the contract only. Refuse a bundle of an older
  format with a clear message.

**Acceptance**
- `make ci` green. Each wall test fails when deliberately broken (try it, record it, undo it).
- A real bundle validates against the bundle contract.
- The same manifest and seed run twice in separate processes give different run ids and the
  **same simulation digest**; changing one parameter changes the configuration digest and the
  simulation digest.

## Phase H62 — Running sets of runs; the same run both ways; warm-up

**Do**
- `wardsim run start`: run a manifest with no services, taking a seed, an output folder, a
  configuration, an overrides file and a warm-up, **with nothing attached**. An option attaches
  the scripted client, and the bundle records it. `scripts/soak.py` becomes a thin caller of
  this or is removed; either way nothing is attached unless asked.
- `wardsim run set <run-set file>`: run every seed of a run set, in parallel up to a limit,
  one process a run; skip any run whose identity (§4.5) is already finished in the output
  folder; write an index of the set's bundles. A failed run is reported, not hidden.
- **The same run both ways.** A test runs one manifest and seed with nothing attached through
  the no-services path and through the engine host as the live stack drives it (in process, with
  a throwaway broker as H56 did), and requires the same simulation digest. If they differ, find
  why and remove the cause; if a cause cannot be removed, say so prominently in `PROGRESS.md`
  and make trials run their baselines through the host path too.
- **Warm-up.** Whole-hospital runs start empty and their wards fill over days. Use the
  manifest's warm-up (a length, run under the run's own configuration, overrides and seed) for
  every calibration and trial run; measure how long a warm-up the conditions hospital needs for
  ward occupancy to be steady, over five seeds, and put it in the conditions manifests' run
  sets. No snapshot is shared between runs of different configurations; confirm the restore path
  refuses one, and keep that.

**Acceptance**
- A run set of five seeds finishes with five bundles and an index; running it again runs nothing.
- Nothing is attached unless the run set says so, and the bundle says which.
- The both-ways test passes, or the fallback is in use and recorded.
- Ward occupancy shows no upward drift over the first measured week, over five seeds.
- An override in a run set applies to the warm-up as well as the measured run.

## Phase H63 — A structural gap: operating lists

**Do**
- **Lists booked by expected length.** A booking takes the time its case is expected to need
  (from the duration table the case draws from), not a fixed slot. Research rows for scheduled
  against actual duration go in the register first. General engine change, off until content
  asks; no kind of unit named.
- Turn it on in the conditions configuration only. The H27 baseline and the shipped runs hold.

**Acceptance**
- The share of lists running past their end moves toward its register row and is reported
  beside it; nothing is tuned to get there.

## Phase H64 — Tunable values; configurations chosen at run time

**Do**
- **An address for every value a calibration may move.** A parameter can be one number, keyed by
  role or relation, a table of shares, or a distribution with several fields. Define an address
  that names exactly one number — package kind, parameter, key if any, field — and for each
  tunable value record: type (share, count, duration, rate, level), unit, range, step (whole for
  people and beds), and **constraints** it belongs to (shares in a table sum to one; a lower
  quantile stays below an upper; a count stays at least one). The loader resolves an address,
  applies a value, and refuses one that breaks a range or constraint, with the reason.
- An override by address in a run set or manifest. An override that takes a sourced value
  outside its range is refused unless marked `beyond_range`, and the resolved parameters record it.
- Ranges come from the register's Range column; every `Assumed` or `Low` value the calibration
  may move has one. Content tests: every value lies in its range; every constraint holds.
- Make reachable what is not: list every setting behind the measures in `findings/H44-soak.md`
  and `findings/M12-scenarios.md`, and the sizes and staffing of `CHANGES_NEEDED.md` C3. A
  literal in a hospital file that no override can reach becomes a parameter. No value changes.
- `Parameter` gains an optional `calibrated` entry (value replaced, standard, calibration name
  and digest). The traced-numbers test accepts it beside `traces_to` (rule 12) and refuses one
  naming a calibration with no record under `calibrator/calibrations/`. This is the one place
  content refers to the calibrator, by name only; the wall test allows exactly this field.
- **A configuration chosen at run time.** The run commands, the operator's control and the
  viewer's create form take a manifest and, optionally, a package to use in place of each one it
  names. A package may stand in only for one it extends, directly or through others. The bundle
  records what was chosen.
- Check that a package extending another and stating a handful of parameters inherits
  everything else, and fix the loader where it does not.

**Acceptance**
- Shipped runs are byte-identical before and after this phase.
- `wardsim content tunable <configuration>` lists every tunable value with address, value,
  type, unit, range, constraints and confidence; a judge or calibrator can read the same from a
  bundle's resolved parameters.
- A keyed share, one entry of a share table, and one field of a distribution are each moved by
  address in a test; a move that breaks a sum-to-one constraint is refused with the reason.
- An invented hospital extended by a package changing two values runs every disruption the base
  runs, and the bundle names the package chosen. The viewer offers the choice (checked once in a
  browser; recorded in `STRESS.md`).

## Phase H65 — Research: the standards

Findings under `docs/full-hospital/research/findings/J/`.

**Do**
- **National standard.** For each outcome the conditions hospital produces, the best national
  figure and its spread, **with what it measures**: cohort, start and end of the clock,
  statistic, handling of patients still in care, year, population. Emergency department,
  inpatient stay and occupancy, critical care, imaging and laboratory turnaround, operating
  suite, outpatient, transport and cleaning; and the part 2.5 facts where rates are published
  (observations missed, responses late, falls, doses omitted, follow-ups not booked) from
  `K3-verified.md`.
- **Regional standard** (assumption g): the same where the region publishes them, and the
  inputs that differ, each sourced.
- **What to guard**, and for each guard whether a limit can be justified from a source (for the
  calibration's disqualifiers) or only its direction.
- **A comparability table**: every figure against the measure the simulator can produce, field
  by field. Where they differ — a mean against a median, order-to-report against
  examination-to-report, one admission route against all — the figure is marked not usable as a
  target, with what would make it so. The comparisons in `findings/H44-soak.md` are re-examined
  this way; those that fail stay as regression figures and leave the standard.
- Verify every citation by opening it. A figure whose source cannot be opened is left out and
  listed as wanted.

**Acceptance**
- `standards/us-national/` and `standards/us-california/` hold `sources.csv` with the register's
  columns and no row without an opened source.
- The comparability table accounts for every figure considered: usable, not usable and why.

## Phase H66 — Measures

**Do**
- `wardsim_judge.measures`: the forms (count, rate, share, quantile and mean of a duration,
  time-weighted level), each over a cohort, between named points, with a stated handling of
  patients still in care at the window's end, computed in one pass without holding the log in
  memory. Each returns a value and the number of cases.
- Measure definitions under `judge/measures/` for every usable figure of H65 and every guard of
  §4.3, with the comparability fields filled in.
- Move `scripts/soak_report.py`'s measures onto the library and delete the script; its numbers
  on an H44 bundle must be reproduced first, and stay as a regression test.
- Where a guard needs something the log does not say, add it to the log in the engine as a
  plain fact with no judgement, off until content asks, with the event documentation updated.
- `wardsim-judge describe`: the measures this judge supplies, with their fields.

**Acceptance**
- The library reproduces every figure in `findings/H44-soak.md` on its bundle, and the counts
  in `findings/M12-scenarios.md` on a conditions bundle.
- Four weeks of log measured in under 30 s with flat memory; record both.
- A test per form on a hand-written log with known answers, including an empty window, too few
  cases, and patients still in care at the end.

## Phase H67 — Judging against a standard

**Do**
- Loading and checking a standard: every figure names a source row that exists and a complete
  measure specification.
- `standards/us-national/standard.yaml` and the regional one, from H65's usable figures. Bands
  from the sources' own spread; where a source gives none, a stated band marked assumed.
- **Matching.** For each figure, find the judge's measure whose fields match. No match, or a
  mismatch in any field, gives `not_comparable` with the differing fields named.
- Comparison over a set of bundles: refuse a set whose bundles are not one configuration; per
  measure the value by seed, mean and spread, cases, status, figure, band and difference in
  bands. Write the judgement (stable order, no timestamps) and a Markdown report with outcomes
  and guards in separate tables and every measure not compared listed with its reason.
- `wardsim-judge standard`, by the judge-command contract.

**Acceptance**
- The same bundles and standard give a byte-identical judgement twice; the judgement validates
  against its contract.
- A figure whose statistic differs from the judge's measure is reported `not_comparable`, not
  compared.
- A run set with too few cases for a measure reports `too_few` for it.
- A standard naming a missing source or an incomplete specification is refused with a clear
  message.
- Judging the uncalibrated conditions hospital over five seeds gives a report Sam can read as
  "how far from national, and where".

## Phase H68 — Judging a pair; a trial shown end to end

**Do**
- `wardsim-judge baseline`: accept two sets of bundles as a pair by §4.4. Read the common
  configuration, warm-up, length and seeds from the bundles' identities, and the **declared
  difference** from the run set; verify the bundles differ in that and nothing else; refuse
  otherwise, naming what differed.
- Per measure: the paired difference by seed, its mean, an interval over seeds, and "no
  difference shown" when the interval spans zero. The report leads with the outcomes asked
  about and shows every guard beside them, any guard that moved the wrong way first.
- Markers: the markers file the viewer reads (`EMBEDDING.md`), one where each measure's running
  difference first leaves its interval.
- **Two demonstrations**, each over five seeds on a conditions manifest: a disruption script as
  the declared difference; and the scripted client attached as the declared difference, with
  the baseline run with no services and the test run through the host path (H62).

**Acceptance**
- A set judged against itself shows no difference on every measure.
- The disruption pair is accepted and shows the disruption in the measures it should touch,
  with markers opening at the right moments (checked once in a browser; recorded in `STRESS.md`).
- The scripted-client pair is accepted.
- Refused, each with its reason: different seeds; an undeclared parameter change; a different
  warm-up; a declared difference the bundles do not show.

## Phase H69 — The calibrator, proved with two judges

**Do**
- The specification, screen, search, validate and final steps of §4.6, in
  `calibrator/wardsim_calibrator`. Runs through `wardsim run set`; judging through the judge
  command named in the specification; nothing imported from either.
- Before any run, ask the judge to `describe` and refuse a specification whose required
  measures it does not supply or that the standard marks not comparable.
- **The objective** computed from the judgement as the specification says. Required measure not
  `compared`: candidate out, reason recorded. Disqualifier passed: candidate out. Inside the
  band: zero. Ties: fewest settings moved, then least far (assumption n).
- **The search**: bounded, without derivatives, deterministic given the calibrator's seed, with
  the same seeds for every candidate. Begin with a pattern search; record in `DECISIONS.md` why
  and what was considered. Whole steps for counts. Constraint groups are moved together so every
  candidate is one the loader accepts.
- **The budget** in candidate evaluations and runs, retries counted; a run that fails is retried
  once, then the candidate is out. Screening may use fewer seeds. The calibrator stops at the
  budget and reports the best so far as unfinished, writing no configuration.
- **Reuse and resume**: a finished run is reused by its identity, a judgement by its own, so a
  changed standard judges old runs afresh and a changed setting runs anew. `wardsim-calibrate
  resume` continues a stopped calibration.
- **Refusals**: a run set with anything attached; a judgement that is not against a standard;
  writing over a package it did not generate.
- The outputs of §4.6. `wardsim-calibrate check <name>` regenerates the packages from the
  provenance and says whether the committed ones match.
- **A second judge**, in the calibrator's test fixtures: a single small program written against
  the contracts only, with one or two measures of its own, sharing no code with `wardsim_judge`.

**Acceptance** (an invented two-unit hospital in the calibrator's fixtures)
- With a standard made from runs at known settings, the calibrator started from other settings
  recovers them within the bands on tuning, validation and final seeds.
- **The same calibrator, unchanged, completes a calibration with the second judge** named in the
  specification.
- **Losing a measure does not win**: a candidate that admits so few that a required measure is
  `too_few` is ranked out, against one that keeps it.
- A candidate better on outcomes and past a disqualifying guard is ranked out.
- A final check that fails the margin writes no configuration and says fresh final seeds are needed.
- The same specification and seed give the same packages twice, byte for byte. The packages
  hold only what differs, load through the ordinary loader, pass the content tests, and a run on
  them has the simulation digest of the winning candidate's run.
- Stopping and resuming gives the same result as running through, and runs nothing twice.
- A standard that cannot be reached inside the bounds ends with a clear `unreached.md`.

## Phase H70 — The conditions hospital calibrated to the national standard, and tried

**Do**
- Calibrate the conditions configuration (decision l) on `hospital-two-weeks-conditions` against
  `us-national`: five tuning seeds, five validation, five final; record behaviours off
  (assumption m). Tunable: the Assumed and Low values of the hospital, the population's course
  and the conditions behaviour, inside their ranges. Required measures, weights and
  disqualifiers are written into the specification with the reasoning, before the search.
- Confirm the result on a four-week run.
- For each measure in `unreached.md`: a model gap (to `CHANGES_NEEDED.md` with the evidence); a
  figure that does not fit a 200-bed community hospital (say so in the standard's README); or a
  range too narrow (leave it; report it).
- The result is committed as `community-200-conditions-us-national` with the population and
  behaviour packages that moved.
- **The use it is for, shown end to end**: on the calibrated configuration, a trial over five
  seeds with the scripted client as the declared difference (H68), and both sets judged against
  the national standard (H67).

**Acceptance**
- The report shows before and after on tuning, validation and final seeds, every outcome and
  every guard, including the part 2.5 guards. None of those guards is merely zero because its
  condition was off.
- The final check passed its margin once, on seeds used for nothing else; or the failure is
  reported and no configuration was written.
- No sourced value is outside its range; every constraint holds. The base packages are
  unchanged (`git diff` for this phase shows only new packages under `content/`).
- `hospital-two-weeks-conditions` and every disruption manifest for it run on the calibrated
  configuration, chosen by name, from the viewer.
- What it cost in candidate evaluations, runs and time is in `PROGRESS.md`.

## Phase H71 — Calibrated to a region

**Do**
- Apply the region's inputs; judge that configuration against the regional standard
  uncalibrated; then calibrate. Committed as `community-200-conditions-us-california` and its
  companions, beside the national ones.
- Report the three side by side: national calibration, regional inputs alone, regional
  calibration. Say how much of the regional difference the inputs explain.
- `standards/README.md`: how to add a standard — the files, the sources required, the measure
  specification, the checks that run.

**Acceptance**
- As H70, for the region, with its own final seeds.
- The same manifest and seed on the base, national and regional configurations give three
  bundles naming their configurations, and the judge refuses to pair any two.
- Adding a third, invented standard in a test needs only files under `standards/`.

## Phase H72 — Documents, release, hand-over

**Do**
- `JUDGE.md`: what a judge is and is not; the contracts; measures and why the guards are there;
  comparability; **how to write another judge**, with the second judge of H69 as the example.
- `CALIBRATOR.md`: the specification field by field; how the objective is built; the seeds; the
  budget; how to read `unreached.md`; when to calibrate again (a new simulator build, a changed
  base, a changed standard).
- `TRIALS.md`: how to test something attached to a run — which configuration to run on, how to
  make the baseline set, how to produce the test set on the live stack, the judge command, how
  to read the result; and that a trial is never an input to a calibration.
- Update `ARCHITECTURE.md` (the four pieces and their contracts), `README.md`, `CHANGELOG.md`,
  `CHANGES_NEEDED.md`, `docs/fhir-ig` where the log gained facts.
- Version 0.8.0 in every package. `make ci` green.
- `REVIEW_PART3.md` in the form of part 2's: what contradicts a decision first; what was not
  done; what waits for Sam (push, merge, tag; assumptions f, g, i, j, m, n, o).

**Acceptance**
- A reader with only `JUDGE.md` and a bundle can reproduce a judgement; with only `TRIALS.md`,
  can run the H70 trial.
- Nothing pushed, merged or tagged.

---

## 6. What this part does not do

- It builds no agent and attaches none; trials use a script.
- It builds no trial tool: a trial is a run set, the live stack, and a judge command.
- It does not make the simulator aware of standards, and adds no judgement to the viewer beyond
  the markers file the viewer already reads.
- It does not calibrate the plain hospital or the record behaviours (assumptions o, m).
- It does not fix every model gap the calibrator finds. It lists them.

## 7. Open points for the review

- Assumptions f, g, i, j, m, n, o (§3), above all the choice of region.
- **A calibration belongs to one configuration.** Its settings do not carry to a sibling (the
  fast-track hospital, another behaviour). If Sam wants one calibration applied across a family
  of configurations, a calibration would have to be a layer of values and not a package.
- **When a calibrated configuration goes stale**: it is tied to a simulator build, a base and a
  standard. This plan detects it (`check`) and a trial records which calibration it ran on;
  whether old ones are kept needs a version in the name.
- Whether the viewer should show a judgement beside a run, and not only its markers.
- Whether a trial deserves a tool of its own once agents exist.

## 8. What the review of 14 December changed

An independent review, and Sam's account of use (calibration rare, trials frequent, judges
serving both, different judges possible, clean interfaces between all), found the first version
wanting. What changed:

| Finding | Change |
|---|---|
| The calibrator had no home of its own and could use only the built-in judge | `judge/` and `calibrator/` are separate top-level tools; the calibrator reaches a judge by command; standards moved to `standards/`; four written contracts (§4.2); a second judge proves the swap (H69) |
| No command to start a calibration | `wardsim-calibrate run | resume | check` |
| The objective could reward losing a measure; trade-offs undefined | The objective belongs to the calibration's specification: required measures with fewest cases, weights, zero inside the band, disqualifying guards; unavailable means out (rule 9, §4.6, H69) |
| The worked calibration used the plain hospital and could not exercise part 2.5's settings and guards; calibrated and conditions packages would be siblings | The conditions configuration is the one calibrated (decision l); calibrated packages extend it; its behaviour settings are tunable |
| A citation and a matching name do not make numbers comparable | Standards state what each figure measures; the judge compares only on a full match (rule 8, H65–H67); H44's comparisons become regression figures where they fail |
| Held-out seeds became tuning seeds | Three sets: tuning, validation for revisions, final used once; margin fixed before the search (§4.6) |
| The runner always attached the scripted client; a shared warm-up snapshot could carry another configuration's state | `wardsim run start` attaches nothing by default; each run warms up under its own configuration and seed (H62) |
| The pairing rule refused one of its own demonstrations | A pair is a common configuration and seeds plus one declared difference (§4.4, H68); H70 depends on H68 |
| "Move a setting within its range" was underspecified | Addresses, types, units, steps and constraints for tunable values (H64) |
| No identities for reuse; "byte-identical logs" impossible with run ids | Identities for runs, judgements and calibrations; a simulation digest that leaves out execution details (§4.5, H61) |
| Run budget ambiguous | Counted in candidate evaluations and runs, retries included, with screening seeds stated |

Added beyond the review: the both-ways test, that a run with nothing attached is the same with
no services as on the live stack (H62); a trial as a named client with its own document; the
calibrator's refusal of anything attached and of baseline judgements (decision k).

Differing from the review in one thing: it had the judge return the objective. Here the judge
gives no single number (rule 7); the calibration's specification builds the objective from the
judgement.
