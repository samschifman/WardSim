# Development plan, part 3 — judges, a calibrator, and trials

Phases H61–H73. Written 11 December 2026; revised 14 December 2026 after an independent review
and Sam's account of use; revised again that day after a second review and Sam's account of how a
calibration should work, once more after a third review, and **on 15 December 2026 after the builder's own review
against the code** (§8). It is built on the branch `part-3-judges-calibrator`. For a model that will build it without further
conversation. It follows part 2 (`DEVELOPMENT_PLAN_PART2.md`, H27–H60) and part 2.5
(`DEVELOPMENT_PLAN_PART2_5.md`, M1–M13), both built.

**What this part delivers**

Four things stand apart, with a written contract between each pair (§4):

1. **The simulator** runs a configuration and a seed and writes a run bundle. It exists. It
   gains a way to run a described set of runs with no services, and a way to generate a
   population without running a hospital. Nothing else.
2. **A judge** reads what the simulator produced and a reference, and writes a **judgement**. It
   changes nothing. The reference is a **standard** (national or regional figures) or a
   **baseline** (the same configuration and seeds, run with one declared difference). One judge
   is built here; others can be written against the contract and used in its place.
3. **A calibrator** makes a configuration behave like a standard, in **two stages**. First the
   **population**: who arrives and what they need, checked and fitted by generating patients,
   with no simulation. Then the **hospital**, with the population fixed: settings are changed,
   the simulator is run over several seeds, a judge says how far the averages are from the
   standard, and the loop repeats. The result is a **calibrated configuration**: named content
   packages any run can choose. It is run rarely.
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
through; one review, after H73; commit locally in **four large commits** (below), never push,
merge or tag; assume, log with **[A]** in `DECISIONS.md` (a new §29, numbers continuing from the
last used) and in `ASSUMPTIONS.md`, and continue; research before numbers; never hand-write a
code or a citation; a `CHANGELOG.md` entry in each phase that changes what an outside party sees.

Additions for this part:

- **Large commits, few test runs** (Sam, 15 December 2026, decision A6). Finish all the work
  before asking for a review. Commit locally once per group of phases, not once per phase:
  **H61–H64** (foundations), **H65–H67** (standards and the judge), **H68–H70** (trials, the
  population stage and the calibrator), **H71–H73** (the calibrations, documents and release);
  each message names its phases (`H61–H64: …`). `PROGRESS.md` still records every phase and its
  self-checks. Run tests only after a significant change or when feedback is really needed, and
  then only the files the change touches; `make ci` runs **once before each of the four
  commits**, not per phase. A phase's acceptance runs (timings, pinned bundles, calibrations)
  are work, not testing, and still happen.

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
`Override`, `PackageSelection`, `WarmUp`, `DemandSource`, `Journey`, `CourseOverTime`) and
`loader.py`; `services/sim-engine/wardsim_engine/host.py`, `warmup.py` and `snapshots.py`;
`engine/wardsim_world/wardsim_world/measures.py`, `harness.py`, and how `world.py` draws
arrivals and a patient's journey;
`services/sim-engine/tests/test_same_patients_whatever_an_agent_does.py`;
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
3. **The contracts are the interface** (§4). A judge that honours them can be used by the
   calibrator and by a trial with no change to either. H70 proves it with a second judge.
4. **Outcomes, not behaviour** (Sam, 11 December 2026). A judge measures what happened to
   patients, staff, places and the record. It never inspects what an agent did or how.
5. **Measures must be wide enough to catch harm done elsewhere.** Every reference names
   **guard** measures beside the outcomes it cares about. A report never shows an outcome
   without its guards.
6. **A judge reads the truth, from the bundle.** Agents see only the record.
7. **A judge gives no single number.** It reports each measure against the reference. Which
   measures are required, how they combine into one distance, and what disqualifies a candidate
   belong to a **calibration's specification**. The distance is never called a score.
8. **Two numbers are compared only if they measure the same thing.** A standard states, for each
   figure, the patients it covers, where its clock starts and stops, the statistic, and what was
   done with patients still in care. A judge compares only on a full match; otherwise it says
   "not comparable" and why.
9. **What cannot be computed never helps a candidate.** Too few cases, or none, is reported as
   such. In a calibration a required measure **or a disqualifying guard** that is not compared
   puts the candidate out (H70).
10. **Every figure in a standard has a source that was opened.** No figure is invented and no
    citation is written from memory.
11. **The population is settled before the hospital is touched** (Sam, 14 December 2026). Who
    arrives and what they need is fitted to the standard's own figures by generating patients.
    A hospital calibration then holds the population fixed and may not move a setting the
    population stage settled.
12. **Only `Assumed` and `Low` settings move, each inside its range; physical capacity never
    moves** (decisions A1, A2). Settings of Medium or High confidence are fixed. A calibration never edits the packages it
    started from; it writes new packages that extend them, and running it again replaces only
    its own output.
13. **Every number in content traces to a research row or to a recorded calibration.** Content
    still holds settings only — never a target or a standard.
14. **One run proves nothing.** The simulator is random; every judgement is of averages over
    several seeds and reports the spread. Every candidate in a calibration is run on the **same
    seeds**, so that a difference between two candidates comes from their settings and not from
    luck. A calibration tunes on some seeds, revises on others, and is checked once on a third
    set it has never seen.
15. **Same inputs, same result.** Judges and the calibrator draw nothing from the clock or an
    unseeded generator. What "same" means is defined by identities (§4.5).
16. **A calibration pushes averages; it scripts nothing** (Sam, 14 December 2026). A standard
    holds outcome goals: figures about who arrives and what happens, taken over many patients.
    It never holds a care path, a sequence, a schedule or anything about one patient. A
    calibration changes **only the values of numbers that are already parameters**. It never
    changes a chain, a step, a journey, a plug-in binding or a disruption, and nothing it writes
    is keyed to a seed, a time or a patient. Tests enforce both (H67, H70).
17. **The aim is a hospital that behaves like the standard on average, not one that matches
    it.** Every run differs; a standard's bands are room to differ in. A calibration that leaves
    some figures outside their bands, or has no figure for some measures, is an ordinary result
    and is reported as such, not as a failure.
18. **Adding a standard, a region, a country or a judge is adding files, not changing code.**
    Standards are data; a calibration names its standard and its judge; a standard for another
    place may use other measures, and a place may need another judge.
19. **Open-source only**, as everywhere. Prefer the standard library; a numeric library is
    allowed if OSI-approved and recorded in `docs/DEPENDENCIES.md`.

## 3. Decisions already taken

Sam's — record them in `DECISIONS.md` §29 as **[D]** in H61:

| # | Decision | When |
|---|---|---|
| a | A judge is built in this project. It needs no agents and no AI | 11 Dec |
| b | Judges are separate from the simulator, using only public faces. The simulator's rule against judging stands | 11 Dec |
| c | A judge is measures, a reference and a comparison. The calibrator is a client of a judge, not part of one; so is a trial. Judge and calibrator are separate tools at the top of the repository, with clean interfaces between simulator, judge, calibrator and trial. Different judges may be written | 14 Dec |
| d | A judge measures outcomes, not behaviour. Side effects are caught by measuring widely | 11 Dec |
| e | Calibration is to national standards, and to regional standards as well | 11 Dec |
| h | A calibration's result is stored as named content packages beside the base ones, committed, and a run chooses one by name at run time | 11 Dec |
| k | Calibration is run rarely and trials often. A calibration is never based on a trial | 14 Dec |
| l | The configuration calibrated is the conditions hospital (`community-200-conditions`, `community-adults-conditions`, behaviour `conditions`) | 14 Dec |
| p | **A calibration works on averages over repeated runs, changing settings and testing whether the averages move the right way.** Its purpose is a hospital that behaves like the standard | 14 Dec |
| q | **The population is calibrated separately and first, without running a simulation**: generate patients and see whether they meet the standard. Then the hospital, with the population fixed | 14 Dec |
| u | Start with the United States nationally and California as one region. Which they are should not matter: more regions and other countries will be added, some with different measures and some needing a different judge, and the design must make that easy | 14 Dec |
| v | The calibrator pushes the configuration so that on average the simulation behaves closer to the standard. It does not script the simulation into any exact behaviour. Standards are outcome goals, not care paths | 14 Dec |
| w | Runs are two weeks to start with; the length is an optional setting defaulting to two weeks. The number of runs behind an average is likewise optional with a sensible default | 14 Dec |
| A1 | **Ranges.** Every tunable value has a numeric range in content. Where the register gives one, it is taken from the register's text. For an Assumed value the default is half to twice the value, kept within what its type allows (a share between 0 and 1, a count at least 1), each logged **[A]**. Values of Medium or High confidence do not move in a calibration | 15 Dec |
| A2 | **Staffing may move; physical capacity may not.** Beds, rooms, scanners and every other count of places or fixed equipment are what "a 200-bed hospital" means and are never tunable. Numbers of staff and session hours are | 15 Dec |
| A3 | **The search is capped.** Not every free value is screened: about 30 are shortlisted by reasoning from which settings plausibly drive each required measure, those are screened, and **at most about 12 are tuned**. The run budget is set only after a conditions run has been timed (H62) | 15 Dec |
| A4 | **Sources.** The builder uses openly accessible sources; a paywalled one goes on the wanted list. A paywalled source Sam obtains himself may be used: the rule is that a source was opened, not that it is free | 15 Dec |
| A6 | Four large local commits (H61–H64, H65–H67, H68–H70, H71–H73), not one per phase; `make ci` once before each; targeted tests only after significant changes (§0) | 15 Dec |
| A5 | Part 3 is built on the branch `part-3-judges-calibrator`; `CLAUDE.md` is updated to say so in H61. If the edit is refused by the permission check, it is left for Sam and noted in `PROGRESS.md` | 15 Dec |
| x | A calibration never strives for a complete match. Partly fitted hospitals are fine, the more so where a region has no data for some measures. Inside a band every value is equally acceptable | 14 Dec |

Assumed by this plan — record as **[A]**, each open to Sam at the review:

| # | Assumption | What would change it |
|---|---|---|
| g | If H65 finds California's public data too thin to make a standard, it builds what it can, says so, and the regional calibration is partly fitted | — |
| i | `scripts/soak_report.py` moves into the judge. `scripts/baseline.py` stays | — |
| j | The scripted client stands in for "something attached to a run" in trials | — |
| m | The record behaviours (stale, wrong, gappy, local practice) are judged, not tuned. Nothing need be turned off: the conditions behaviour binds none of them | Sam wants a calibrated hospital with an imperfect record |
| n | Among candidates equally close, the one that moved the fewest settings least far wins | — |
| o | The plain hospital (`community-200`) is not calibrated | Sam wants both |
| r | Population and hospital calibration are two commands of one calibrator, not two tools: they share the standards, the addresses of settings, and the writing of packages | Sam wants them apart |
| s | Some population settings cannot be seen without a hospital: the share of patients who worsen and how fast, and **how long patients need a bed** (only the stay as lived is published). They are left to the hospital stage and named in the specification; every other population setting is frozen by the population stage | — |
| y | The defaults: runs of 14 days; five seeds in each of the tuning, validation and final sets; three seeds for screening; seeds drawn from the calibrator's own seed unless listed. H70's starting point may show five is too few for some measures; it reports that, and the operator raises the number | Sam names other defaults |
| z | A regional standard may `extend` another: it states only the figures the region has, and says for each other figure whether the parent's stands in or the measure simply has no figure there | Sam wants every standard to stand alone |

## 4. The shape of what is built

### 4.1 Where things live

```
shared/wardsim_contracts/   the contracts of §4.2, as models with JSON Schema
standards/                  reference sets: data only, usable by any judge
  us-national/              standard.yaml (who arrives; what happens), sources.csv, README.md
  us-california/            the same, plus inputs.yaml (sourced hospital settings that differ)
judge/
  wardsim_judge/            reading bundles and samples, measures, comparison, report
  measures/                 this judge's measure definitions, as data
  tests/
  cli                       `wardsim-judge describe | population | standard | baseline`
calibrator/
  wardsim_calibrator/       specification, the two stages, search, writing packages
  calibrations/<name>/      a calibration's specification, provenance and reports
  tests/                    with a second, minimal judge among the fixtures
  cli                       `wardsim-calibrate population | hospital | resume | check`
content/
  populations/<base>-<set>/ a calibrated population: extends <base>, states only what differs
  hospitals/<base>-<set>/   and behaviours/<base>-<set>/, likewise
  configurations/<name>.yaml a hospital, a population and a behaviour to run together
  runs/                     manifests, unchanged; a run names the configuration to use
docs/full-hospital/JUDGE.md, CALIBRATOR.md, TRIALS.md
```

Run bundles, population samples and caches stay under `working/`, uncommitted.

### 4.2 The contracts

All in `wardsim_contracts`, each versioned, each with a JSON Schema from `make schema`. **H61
defines the run bundle and the run set only. Each other contract is defined in the phase that
first uses it** (standard, judge description, judge command and judgement in H66–H67;
population sample and population result in H69; calibrated configuration in H64 and H70), when
what it must say is known.

| Contract | From, to | What it says |
|---|---|---|
| **Run bundle** | simulator to judge | The files of a bundle; the **opening state** of the measured period; the log entry envelope, named points and entry kinds; the resolved parameters and which mechanisms are on; the bundle's identity (§4.5). The opening state is given **as entries in the log's own form** — what was already so when measuring began: each place held and by whom, each patient present with the points already passed and when, each open intention, due and step — and not as the truth's entities, so a judge needs the envelope and nothing of the engine's model, and a change to a truth field is not a change to the contract |
| **Population sample** | simulator to judge | Patients generated from a population package alone, for a calendar start, a number of days and a seed, with optional overrides by address. For sources that **arrive** (their volume is the population's): each arrival's time and source. For sources that are **booked** (their volume is the hospital's rooms and sessions): a stated number of bookings with no times. For both: journey, acuity, needs, the services asked for, clinical durations, course, and whether a booking is kept. Its identity |
| **Population result** | calibrator stage one to stage two | The effective population (its packages and any overrides, with their digest); the addresses stage one settled, which are **frozen**; the addresses held back for stage two; the ending. Written whether or not a package was |
| **Run set** | calibrator or trial to simulator | A manifest; the configuration to run it on; overrides; seeds; length; calendar start; warm-up; disruption scripts; and what is attached, **nothing by default**. Optionally a **declared difference** from another run set (§4.4), which may be "none" |
| **Standard** | anyone to judge and calibrator | The schema of `standard.yaml`: figures about **who arrives** and figures about **what happens**, each with its measure specification (§4.3), figure, band, role, fewest cases, and source row |
| **Judge description** | judge to calibrator | What `describe` prints, machine-readable: the judge's name and version, the commands it supports, and each measure it supplies with the same specification fields a standard uses, so two parties can tell they mean the same measure |
| **Judge command** | calibrator or trial to judge | `describe`; `population --standard <dir> --out <file> <samples…>`; `standard --standard <dir> --out <file> <bundles…>`; `baseline --baseline <run-set index> --run <run-set index> --out <file>`. Each writes a judgement and exits non-zero with a message when it cannot. A judge need not support every command; `describe` says which. Any program honouring this is a judge |
| **Judgement** | judge to anyone | Who judged (name, version, digest of its measure definitions); against what (the standard and its digest, or the baseline); what was judged (identities); and per measure: value by seed, mean and spread, cases, **status** (`compared`, `too_few`, `unavailable`, `inactive`, `not_comparable`, `no_figure`, each with its reason), role, the reference figure and band, and the difference. No overall number |
| **Calibrated configuration** | calibrator to content | Packages that extend the ones calibrated, holding only what differs, each changed value carrying where it came from (§4.6) |

A run-set index is the file `wardsim run set` writes: the run set as asked, and the bundle
produced for each seed. A baseline judgement reads the declared difference from it.

### 4.3 Standards and measures

A **standard** is a folder of data under `standards/`, named for what it describes; nothing in
any tool knows the names "national" or "regional", a country or a region. A standard may
`extend` another, stating only what it has figures for; for each figure it lacks it says whether
the parent's stands in or there is none, and a judgement shows which standard each figure came
from. A standard holds **outcome goals only** (rule 16): its contract has no place for a path, a
sequence or a time of day for one patient, and the loader refuses anything else. Its
`standard.yaml` has two parts.

- **Who arrives**: figures a population alone determines — for sources that arrive, how many a
  day and their pattern by hour, weekday and month; for every source, the mix by acuity and by
  reason for coming, the share whose journey includes admission, critical care or an operation,
  and for booked patients the share who do not come. **How long a patient needs a bed is not
  here.** What is published is the length of stay as lived, which already holds the hospital's
  own delays; fitting need to lived would count those delays twice. Lived length of stay is a
  what-happens figure, and the durations of need are held back for stage two. **How many
  booked patients there are is not here**: the simulator makes them by filling the hospital's
  rooms and sessions, so that volume is a what-happens figure and belongs to stage two.
- **What happens**: figures that need a hospital — waits, lengths of stay as lived, occupancy,
  turnarounds, the guards.

Each figure gives the measure it speaks to **as a specification, not a name**: which patients
(cohort), where the clock starts and stops (named points), the statistic (median, mean, a
quantile, a share, a rate), what is done with patients still in care at the window's end, and
the unit; then the figure, a band (from the source's own spread where it gives one), its role,
the fewest cases a comparison needs, and the row of `sources.csv` it comes from. A regional
standard may also carry `inputs.yaml`: sourced **hospital** settings that differ in the region
(a mandated staffing ratio), each with its source.

A **measure definition** belongs to a judge: data naming the hospital's points and units, with
the same fields. The judge compares a figure with a measure only where the fields match. Its
code knows the forms; its data names the hospital; its code names nothing of it.

**A measure starts from the opening state.** A measured period begins with patients already in
beds, steps under way and intentions open. A judge reads the bundle's opening entries first and
the log from there. Each measure definition says how what was already
under way enters it: a stay begun before the window counts toward occupancy from the window's
start; a duration is counted only for cases that both start and stop inside the window unless
the definition says otherwise; something open at both ends is counted as open.

**Statuses.** `compared`; `too_few` (cases below the fewest needed); `unavailable` (nothing to
compute from); `inactive` (the configuration does not turn on the mechanism the measure depends
on — read from the bundle, so a zero that means "off" is never taken for a zero that means
"none happened"); `not_comparable` (specification mismatch, fields named); `no_figure` (the judge supplies the
measure and the standard has no figure for it — reported, never counted for or against).

**Guards.** The facts of harm and load part 2.5 put in the log are carried as guard measures:
dues lapsed and help not given; responses late or not called and what came of waiting;
intentions left open and for how long; facts lost when work changed hands; work sent to someone
away; message load; days placed outside the patient's service; slots lost; steps out of step.
With those of part 2: staff (breaks, staying late, interruptions), other units (boarding, beds
nobody can staff), who benefits (waits by acuity, as quantiles), devices, the state of the record.

### 4.4 Baselines and trials

A **pair** is two run sets with the same manifest, configuration, overrides, calendar start,
warm-up, length and seeds, and **one declared difference**: something attached, a named change
such as a disruption script, or none. The judge accepts a pair only when the bundles show
exactly that difference and no other; it refuses anything else, naming what differed.

A **trial** is a pair where the difference is something attached. The baseline set can be run
with no services; the test set is run on the live stack with the thing attached. H62 proves the
two ways of running give the same run when nothing is attached.

A baseline judgement gives, per measure, the paired difference by seed, its mean, and a **95%
interval from the paired differences (Student's t)**, and says "no difference shown" when the
interval spans zero. The method and level are written in the judgement. With five seeds the
intervals are wide; the report says so and gives the number of seeds.

**Markers** are descriptive, not statistical. A trial may name, for a measure, a threshold that
matters operationally; the judge writes one marker per seed at the first moment the test run's
running value crosses it where the baseline's has not (or the reverse), and one at each
disruption or attachment event. A marker says what happened and when. It makes no claim about
when an effect began.

### 4.5 Identities

| Thing | Its identity | Used for |
|---|---|---|
| A **run** | Simulator build; a digest of the **effective run specification** — packages and resolved parameters, calendar start, length, warm-up, the contents of every enabled disruption script, the clock settings that affect the simulation, and what is attached — and the seed | Reusing a finished run; refusing to compare runs that are not the same experiment |
| A run's **simulation digest** | A digest of the opening entries and the log's simulation entries, leaving out execution details (the run's id, wall-clock times, host names) | "The same run" — what must be identical across processes and across the two ways of running |
| A **population sample** | Simulator build; digest of the population package, its resolved parameters and any overrides; calendar start; days; bookings asked for; seed | Reuse; pairing a sample with the runs it predicts |
| A **judgement** | **What actually happened**: the simulation digest of each bundle (or the digest of each sample), with its role (baseline or test) and its seed pairing; the judge's name, version and measure digest; the standard's digest. Never the identity of the run as asked for: two executions with the same seed and something attached can differ | Reusing a judgement; judging old runs afresh when a standard changes |
| A **calibration** | Its specification's digest, **leaving out the budget and parallelism**, which are allowances and not part of what is asked; the calibrator's version; **the simulator build; the digest of the base configuration it started from**; the judge's identity; the standard's digest | Regenerating and checking committed packages; telling when one has gone stale |

The bundle contract lists which fields are execution details. Everything else must match for
two runs to be the same. **How a value was arrived at is an execution detail; the value is
not**: package ids and hashes, whether a value came from a package or an override, and
`calibrated` entries are left out of the simulation digest, so a candidate run as overrides on
the base and the same values run as written packages are the same run. A calibrated population
never restates `population.yaml`, so patients' ids keep their prefix. Numbers in the digest are
rounded to ten significant figures, as `test_runs_unchanged.py` does, so it is the same on
every platform.

### 4.6 The calibrator

Two stages, two commands, one after the other.

#### Stage one — the population (`wardsim-calibrate population`)

No simulation. For most figures the published number **is** the setting, so this stage is first
a check and only sometimes a fit.

**Inputs** (a population specification)
- the population package to start from, and the calendar start;
- a standard (its who-arrives figures) and the judge command;
- how many days to generate, how many bookings to draw for each booked source, and the seeds
  (generating and checking; defaults as assumption y);
- **what sets what**: for each figure that one setting determines, the figure, the setting's
  address, and the conversion between them (a factor, or a named unit change). This mapping is
  the operator's, written here; a standard never names a setting. Preflight checks each
  conversion against the units H64 records;
- the population's other tunable values that may be fitted, with bounds and constraints;
- for the fit: the objective (required figures, weights), the stopping rule and the budget in
  samples — the same fields as stage two's;
- the settings **held back** for the hospital stage (assumption s), by address.

**Workflow**
1. *Preflight.* The judge supplies the who-arrives measures; addresses, conversions and bounds
   are valid; every tunable population value is either to be set, fitted, or held back.
2. *Generate and judge.* `wardsim population sample` for each seed; the judge's `population`
   command compares the samples with the standard.
3. *Set what is given.* Where "what sets what" names a setting and it differs from the figure,
   set it (inside its range) and record the source.
4. *Fit what is not.* Where a figure depends on several settings (an overall admission share
   made of shares by journey), search over them: each candidate is the population with
   overrides by address, sampled and judged again. Screening and search are stage two's, with
   samples in place of runs; constrained groups move together (see screening, below).
5. *Check* on seeds not used so far.

**Outputs**
- a population package extending the base, named `<population>-<standard>-arrivals`, holding
  only what changed, each value with its source or its `calibrated` entry — or none, if nothing
  needed changing;
- **the population result** (§4.2), always: stage two takes it as an input;
- a report: each who-arrives figure, the generated value, the difference, before and after.

#### Stage two — the hospital (`wardsim-calibrate hospital`)

**Inputs**
- the configuration: hospital and behaviour packages, and **stage one's population result**,
  which says which population to run on and which addresses are frozen. A hospital calibration
  without one is refused;
- the run manifest: calendar start and warm-up; and the **length of run**, optional, 14 days by
  default;
- the judge command and the standard (its what-happens figures, and its `inputs.yaml`);
- the **tunable values** by address, with bounds, step and constraints — hospital and behaviour
  settings, and the held-back population settings; nothing frozen by stage one. Each address
  names one number that is already a parameter; nothing else can be named (rule 16). The
  specification gives a **shortlist** to screen, each entry with the required measure it is
  expected to drive and why, and **the most values the search may tune** (twelve by default);
  after screening, the search takes those with the largest effect on the required measures, up
  to that number, and reports the rest as left alone;
- the **objective**: the required measures, which may only be ones the standard has a figure
  for; the weight of each term; how distance is taken
  (zero inside the band, the squared excess in bands outside it); and the **disqualifying
  guards**, each with a limit applied to the mean over the seeds judged. Every disqualifying
  guard is required;
- three sets of seeds — **tuning**, **validation**, **final** — and how many seeds screening
  uses. All optional: five in each set and three for screening by default, drawn from the
  calibrator's seed; a count or an explicit list may be given instead;
- the margin by which validation and final distance may exceed tuning distance, fixed before
  the search;
- **when to stop searching**: no candidate has lowered the distance by more than a stated
  amount in a stated number of rounds; or every required measure's mean is inside its band, at
  which point there is nothing left to gain. The search does not chase the centre of a band or a
  complete match (rule 17);
- the **budget**, in candidate evaluations and in runs (a candidate on five seeds is five runs;
  retries count), the parallelism, **how many candidates are validated** (three by default) and
  **how many rounds of revision are allowed** (two by default) — so the most a calibration can
  cost is known before it starts;
- the calibrator's own seed.

**Workflow**
1. *Preflight, no runs.* Ask the judge to `describe`; refuse if it lacks a required measure or
   a disqualifying guard, or the standard marks one not comparable. Check the tunable values.
   Work out the runs needed for the starting point, screening, validation of the stated number
   of candidates in each allowed round, and the final check; **set those aside**; show what is
   left for the search, the most the whole calibration can cost, and an estimate of the time.
   Refuse a budget that leaves nothing to search with.
2. *Starting point.* Apply the standard's `inputs.yaml`. Run the configuration on the tuning
   seeds and judge it. This is the "where are we" report, and it shows how much each measure
   varies between seeds; where that variation is wider than a measure's band, say so — more
   seeds are needed to see a change in it.
3. *Screen.* Probe each tunable value low and high on the screening seeds and record which
   measures respond and in which direction. A value under a constraint is probed by a
   **feasible joint move**: it goes toward its bound and the others in its group are rebalanced
   in proportion, inside their own bounds, so the loader accepts the probe. Each value ends as
   *has an effect*, *no observable effect* (dropped and reported), or *no valid probe* (kept
   for the search and reported).
4. *Search.* Propose settings; run them on **all tuning seeds, the same for every candidate**,
   with nothing attached and each run warmed up afresh under its own settings; judge; compute
   the distance from the judgement; keep or reject; repeat until a stopping rule or the search
   budget is met. A candidate with a required measure or disqualifying guard not `compared`, or
   past a guard's limit, is out, with the reason recorded.
5. *Validate.* Judge the best candidates on the validation seeds. If the margin fails, reduce
   the free settings and search again; validation seeds may be reused for this.
6. *Final.* Judge the chosen candidate once on the final seeds.
7. *Write* the configuration and the record, with the ending.

**Endings**

| Ending | When | What is written |
|---|---|---|
| **Fitted** | Final check passed; the mean of every required measure is inside its band | The configuration |
| **Partly fitted** | Final check passed; some required measures remain outside their bands | The configuration; `unreached.md`. An ordinary result (rule 17) |
| **Not fitted** | No candidate was feasible, or the final check failed its margin | No configuration. A revised specification must name fresh final seeds |
| **Interrupted** | Stopped by the operator, or the search's share of the budget ran out before a stopping rule | No configuration. `resume` continues a stopped one; `resume --add-budget <runs>` continues one that ran out, keeping the search where it stood and recording the allowance added. Nothing is run twice |

The ending is decided by the **required targets alone**. How much of what the judge measures the
standard has figures for is a separate fact and never changes the ending. Every report leads
with both, apart: "7 of 8 required targets met; the standard has figures for 8 of the 12
measures reported". A standard with thin coverage is seen in the second number; a hospital that
misses its targets in the first. A judge that reports more measures changes neither the ending
nor the first number.

**Outputs**
- **the calibrated configuration, in `content/`** — always the whole set of three, named:
  - a hospital package and a behaviour package, each extending the one calibrated and holding
    only what differs (`community-200-conditions-us-national`), written only if something in
    them moved;
  - **the population**: if a held-back population value moved, a new package
    `<population>-<standard>` that extends stage one's effective population and holds only
    those values. Stage one's `-arrivals` package is never written over;
  - `content/configurations/<name>.yaml`: the hospital, population and behaviour package to
    use together, by id and hash. It is content, because the run commands, the operator's
    control and the viewer read it and none of them may look inside the calibrator's folder
    (rule 1). The calibration's record keeps its digest. A run is put on the calibrated
    configuration by naming it (H64).
  Each changed value keeps its `traces_to` and gains a `calibrated` entry: the value it
  replaced, the standard, the calibration's name and digest;
- **the record, under `calibrator/calibrations/<name>/`**: the specification; `provenance.json`
  (identities of §4.5, the ending, every candidate with its settings, judgement identity,
  distance and why it was dropped if it was, the digests of the packages written); `report.md`
  (starting point and result on all three seed sets, every outcome and guard, the cost in
  candidate evaluations, runs and time); `unreached.md` (measures still outside their band,
  which settings were at a bound, and measures not compared with the reason).

A calibrated package holds **parameter values and nothing else**: no unit file, chain, journey,
layout, plug-in binding or disruption. It is generated: it carries a header saying so and is not
edited by hand.
`wardsim-calibrate check <name>` regenerates the packages from the provenance and says whether
the committed ones match, and whether the simulator build or the base has changed since.

### 4.7 What the simulator gains

None of it judging: a command that runs a run set with no services (H62); a command that
generates a population sample (H69); a simulation digest, a build identity and the list of
mechanisms that are on, in every bundle (H61); addressable, ranged, constrained tunable values,
and a place on a parameter to say a calibration set it (H64); running a manifest on a named
configuration (H64).

## 5. Sequence

| Phase | What | Depends on |
|---|---|---|
| H61 | Start: decisions, the contracts, the walls, the skeletons, pinned bundles | parts 2 and 2.5 |
| H62 | Running sets of runs with no services; the same run both ways; warm-up | H61 |
| H63 | A structural gap closed: operating lists booked by expected length | H61 |
| H64 | Tunable values with addresses, ranges and constraints; configurations chosen at run time | H61 |
| H65 | Research: the national standard, a regional one, each figure with what it measures | H61 |
| H66 | Measures: the forms, the opening state, and the definitions | H61, H65 |
| H67 | Judging against a standard | H66 |
| H68 | Judging a pair; a trial shown end to end | H62, H66 |
| H69 | Generating a population; the population calibrated | H64, H67 |
| H70 | The hospital calibrator, proved with two judges | H62, H64, H67 |
| H71 | The conditions hospital calibrated to the national standard, and tried | H63, H68, H69, H70 |
| H72 | Calibrated to a region | H71 |
| H73 | Documents, release 0.8.0, and the hand-over | all |

H62–H65 do not depend on one another and may be taken in any order.

---

## Phase H61 — Start

**Do**
- Confirm parts 2 and 2.5 and their fixes are committed and `make ci` is green.
- **Pin the bundles the regression checks need, before anything changes.** Run, at this commit,
  the manifests and seeds behind `findings/H44-soak.md` and `findings/M12-scenarios.md` (find
  them in `PROGRESS.md`; record manifest, seed, length and measured window in
  `findings/H61-pinned.md`). Keep the bundles under `working/pinned/` and record, for each, the
  output of `scripts/soak_report.py` and of the harness on it. These outputs, not the older
  documents, are what H66 must reproduce. Commit a small bundle of an invented hospital as a
  test fixture for `make ci`.
- Record §3 in `DECISIONS.md` §29 and `ASSUMPTIONS.md`. Update `CLAUDE.md`: this plan is the
  current one, built on `part-3-judges-calibrator`; the simulator does not judge; `judge/`,
  `calibrator/` and `standards/` are outsiders. If that edit is refused by the permission
  check, leave it, say so at the top of `PROGRESS.md`, and carry on (decision A5).
- Create `judge/wardsim_judge` and `calibrator/wardsim_calibrator` as workspace members, with
  SPDX headers, lint, `mypy --strict` and tests in `make ci`. Create `standards/` with a README.
- **The walls**, as tests: (1) nothing under `engine/`, `services/`, `shared/`, `content/`,
  `ui/src` imports or names a judge, the calibrator or a standard, and none holds a file of
  targets; (2) `judge/` imports no WardSim package but `wardsim_contracts`; (3) `calibrator/`
  likewise, and does not import `wardsim_judge`; (4) `standards/` holds no code.
- **The run bundle and run set contracts** of §4.2 as models in `wardsim_contracts`, with JSON
  Schema. The others come in their own phases.
- **In every bundle**: a simulator build identity, the digest of the effective run
  specification (§4.5), the opening entries of the measured period, the list of mechanisms that
  are on, and at close the simulation digest. `wardsim run inspect` shows them; `wardsim run
  diff` says whether two bundles are the same run. The pinned bundles are brought to this format
  by an explicit conversion that changes no simulation entry, and their simulation digests are
  recorded.
- `wardsim_judge` opens a bundle through the contract only, and refuses one of another format
  with a message naming the conversion.

**Acceptance**
- `make ci` green. Each wall test fails when deliberately broken (try it, record it, undo it).
- A real bundle validates against the bundle contract.
- The same manifest and seed run twice in separate processes give different run ids and the
  **same simulation digest**.
- Two run sets alike in everything but the calendar start, or but one disruption script, have
  different run identities **for the same seed**: `hospital-four-weeks-plain` and
  `hospital-four-weeks-disrupted`, both run with seed 44, do.

## Phase H62 — Running sets of runs; the same run both ways; warm-up

**Do**
- `wardsim run start`: run a manifest with no services, taking a seed, an output folder, a
  configuration, an overrides file and a warm-up, **with nothing attached**. An option attaches
  the scripted client, and the bundle records it. `scripts/soak.py` becomes a thin caller of
  this or is removed.
- `wardsim run set <run-set file>`: run every seed of a run set, in parallel up to a limit, one
  process a run; reuse a finished run only when its identity (§4.5) matches in full; write the
  run-set index. A failed run is reported, not hidden.
- **The same run both ways.** A test runs one manifest and seed with nothing attached through
  the no-services path and through the engine host as the live stack drives it (in process, with
  a throwaway broker as H56 did), and requires the same simulation digest. If they differ, find
  why and remove the cause; if a cause cannot be removed, say so prominently in `PROGRESS.md`
  and make trials run their baselines through the host path too.
- **Time a run.** How long a two-week run of the conditions hospital takes with its warm-up,
  alone and with the machine's parallelism in use; recorded in `PROGRESS.md`. Budgets in H70
  and H71 are set from this (decision A3).
- **Warm-up.** Use the manifest's warm-up (a length, run under the run's own configuration,
  overrides and seed) for every calibration and trial run. Measure how long the conditions
  hospital needs for ward occupancy to be steady, over five seeds, and use it. Add it **through the run
  set**, not by editing a manifest: the conditions manifest has neither a warm-up nor a seed, and
  changing it would change M12's results. The measured period's opening state is written to the
  bundle. **The run-set path never loads a snapshot made elsewhere**: every run makes its own
  start. (The operator's existing restore refuses only another hospital or vocabulary and loads
  a snapshot under another population or behaviour on purpose; that stays as it is.)
- A test that a snapshot taken under the conditions configuration restores to the same run as
  continuing without one; today's snapshot tests cover the plain hospital only.

**Acceptance**
- A run set of five seeds finishes with five bundles and an index; running it again runs
  nothing; changing the calendar start or a disruption runs all five again.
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
- **Ranges** (decision A1). `Parameter` gains a numeric `range`. The register's Range column is
  prose, so each is written out by hand from it where it gives one; for an Assumed value the
  default is half to twice the value, kept within its type's limits, logged **[A]** with the
  parameter. Content tests: every tunable value has a range; every value lies in its range;
  every constraint holds.
- **What may never move** (decision A2). Counts of places and fixed equipment are marked not
  tunable in the schema; `wardsim content tunable` does not list them, and a calibration's
  candidate that names one is refused. A manifest may still override them, as today. Values of
  Medium or High confidence are listed as fixed.
- Make reachable what is not: list every setting behind the measures in `findings/H44-soak.md`
  and `findings/M12-scenarios.md`, and the sizes and staffing of `CHANGES_NEEDED.md` C3. A
  literal no override can reach becomes a parameter — staffing and session hours as tunable,
  physical capacity as a parameter that is not. No value changes.
- `Parameter` gains an optional `calibrated` entry (value replaced, standard, calibration name
  and digest). The traced-numbers test accepts it beside `traces_to` (rule 13). Content names a
  calibration only here and only by name; no content test looks under `calibrator/` — whether
  the named calibration's record exists and matches is `wardsim-calibrate check`'s to say. The
  wall test allows exactly this field.
- **A configuration chosen at run time.** The run commands, the operator's control and the
  viewer's create form take a manifest and, optionally, a package to use in place of each one it
  names — one by one, or all three at once from a **configuration** under
  `content/configurations/` (hospital, population and behaviour by id and hash; a new, small
  kind of content file with its own schema and a content test that every package it names
  exists with that hash). A package may stand in only for one it extends, directly or
  through others. The bundle records what was chosen.
- Check that a package extending another and stating a handful of parameters inherits
  everything else, and fix the loader where it does not.

**Acceptance**
- Shipped runs are byte-identical before and after this phase.
- `wardsim content tunable <configuration>` lists every tunable value with address, value,
  type, unit, range, constraints and confidence, grouped by package kind.
- A candidate that names a count of beds, or a High-confidence value, is refused with the
  reason; one that names a staffing count is accepted.
- A keyed share, one entry of a share table, and one field of a distribution are each moved by
  address in a test; a move that breaks a sum-to-one constraint is refused with the reason.
- An invented hospital extended by a package changing two values runs every disruption the base
  runs, and the bundle names the package chosen. The viewer offers the choice (checked once in a
  browser; recorded in `STRESS.md`).

## Phase H65 — Research: the standards

Findings under `docs/full-hospital/research/findings/J/`.

**Do**
- **Who arrives, nationally.** Emergency visits a day for a hospital of this size and their
  pattern by hour, weekday and month; mix by acuity and by reason for visit; arrival by
  ambulance; share admitted, to critical care, to an operation; direct and planned admissions;
  outpatient non-attendance. Each with what it measures and its source. Length of stay is not
  an arrivals figure (§4.3).
- **What happens, nationally.** For each outcome the conditions hospital produces, the best
  national figure and its spread, with cohort, start and end of the clock, statistic, handling
  of patients still in care, year and population: emergency department, inpatient stay and
  occupancy, critical care, imaging and laboratory turnaround, operating suite, outpatient,
  transport and cleaning; and the part 2.5 facts where rates are published, from
  `K3-verified.md`.
- **A region** (California first, decision u): both parts where the region publishes them, and
  the hospital inputs that differ, each sourced. It extends the national standard (assumption
  z); for each figure the region lacks, say whether the national one is a fair stand-in.
- **What to guard**, and for each guard whether a limit can be justified from a source (for a
  calibration's disqualifiers) or only its direction.
- **A comparability table**: every figure against what the simulator can produce, field by
  field. Where they differ — a mean against a median, order-to-report against
  examination-to-report, one admission route against all — the figure is marked not usable as a
  target, with what would make it so. The comparisons in `findings/H44-soak.md` are re-examined
  this way; those that fail stay as regression figures and leave the standard.
- Verify every citation by opening it. Use openly accessible sources; a figure whose source is
  paywalled or cannot be opened is left out and listed as wanted, with what it would add, so
  Sam can fetch it (decision A4).

**Acceptance**
- `standards/us-national/` and `standards/us-california/` hold `standard.yaml` valid against
  the standard contract, in two parts, and `sources.csv` with no row without an opened source.
- The comparability table accounts for every figure considered: usable, not usable and why.

## Phase H66 — Measures

**Do**
- `wardsim_judge.measures`: the forms (count, rate, share, quantile and mean of a duration,
  time-weighted level), each over a cohort, between named points, with a stated handling of
  what was under way at the window's start and of patients still in care at its end. Computed in
  one pass, **starting from the bundle's opening entries**, without holding the log in memory.
  Each returns a value and the number of cases.
- The same forms over a **population sample**, for who-arrives measures.
- Measure definitions under `judge/measures/` for every usable figure of H65, in both parts, and
  every guard of §4.3, with the specification fields filled in and the mechanism each depends on.
- Move `scripts/soak_report.py`'s measures onto the library; delete the script once the pinned
  outputs are reproduced.
- Where a guard needs something the log does not say, add it to the log in the engine as a
  plain fact with no judgement, off until content asks, with the event documentation updated.
- `wardsim-judge describe`, to the judge-description contract.

**Acceptance**
- On the bundles pinned in H61 the library reproduces the outputs recorded there.
- **A bed occupied for the whole window, with no event in it, gives 100% occupancy** for that
  bed; an intention open before the window and never closed is counted as open; a stay begun
  before the window and ended in it enters occupancy but not a duration measure that requires
  both ends.
- A measure whose mechanism is off in the bundle is `inactive`, not zero.
- Four weeks of log measured in under 30 s with flat memory; record both.
- A test per form on a hand-written log with known answers, including an empty window, too few
  cases, and patients still in care at the end.

## Phase H67 — Judging against a standard

**Do**
- Loading and checking a standard against its contract: every figure names a source row that
  exists and a complete measure specification.
- **Matching.** For each figure, find the judge's measure whose fields match. No match, or a
  mismatch in any field, gives `not_comparable` with the differing fields named.
- `wardsim-judge standard`: over a set of bundles, refuse a set that is not one configuration
  and one run specification; per measure the value by seed, mean and spread, cases, status,
  figure, band and difference in bands. Write the judgement (stable order, no timestamps) and a
  Markdown report with outcomes and guards in separate tables and every measure not compared
  listed with its reason.
- `wardsim-judge population`: the same over population samples, against the who-arrives part.

**Acceptance**
- The same inputs give a byte-identical judgement twice; it validates against its contract.
- A figure whose statistic differs from the judge's measure is `not_comparable`, not compared.
- Too few cases gives `too_few`; a mechanism that is off gives `inactive`.
- A standard naming a missing source or an incomplete specification is refused with a message.
  So is one holding anything but aggregate figures: a path, an order of steps, a time for one
  patient.
- A standard extending another shows, for each figure, which standard it came from; a measure
  with no figure anywhere is `no_figure`.
- Judging the uncalibrated conditions hospital over five seeds gives a report Sam can read as
  "how far from national, and where".

## Phase H68 — Judging a pair; a trial shown end to end

**Do**
- `wardsim-judge baseline`, taking two run-set indexes. Read the common specification and the
  **declared difference** from them; verify from the bundles' identities that they differ in
  that and nothing else; refuse otherwise, naming what differed. A declared difference of
  "none" is allowed.
- Per measure: the paired difference by seed, its mean, the 95% interval of §4.4, and "no
  difference shown" when it spans zero. The report leads with the outcomes asked about and
  shows every guard beside them, any guard that moved the wrong way first, and states the
  number of seeds and the method.
- **Markers** as §4.4: descriptive, at stated thresholds and at disruption or attachment
  events, in the file the viewer reads (`EMBEDDING.md`).
- **Two demonstrations**, each over five seeds on a conditions manifest: a disruption script as
  the declared difference; and the scripted client attached, with the baseline run with no
  services and the test run through the host path (H62).

**Acceptance**
- A set paired with itself, difference "none", is accepted and shows zero on every measure.
- The disruption pair is accepted and shows the disruption in the measures it should touch; its
  markers sit at the disruption's events and at the stated threshold crossings (checked once in
  a browser; recorded in `STRESS.md`).
- The scripted-client pair is accepted.
- Refused, each with its reason: different seeds; an undeclared parameter change; a different
  warm-up or calendar start; a declared difference the bundles do not show.

## Phase H69 — Generating a population; the population calibrated

**Do**
- `wardsim population sample <population> --start <calendar start> --days <n> --seed <s>
  [--bookings <source>=<count>] [--overrides <file>] --out <file>`, using the same named random
  draws a run uses, with no hospital:
  - for sources that **arrive**: each arrival with its time (which depends on the calendar
    start through the hour, weekday and month curves) and the patient's journey, acuity, needs,
    services, clinical durations and course;
  - for sources that are **booked**: the stated number of bookings, by ordinal, each with the
    patient's characteristics — drawn at booking, as a run draws them, the expected length of
    H63 included — and whether the booking is kept; and no times, because the
    hospital's rooms and sessions decide those and how many there are.
  Written to the population-sample contract. General engine code; nothing of a hospital is
  named or needed beyond the services the journeys ask for.
- Stage one of §4.6 in `calibrator/wardsim_calibrator`: preflight, generate and judge, set what
  is given, fit what is not, check; the outputs; the list of frozen settings.
- Run it for the national standard on `community-adults-conditions`. Committed as
  `community-adults-conditions-us-national-arrivals` if anything changed. Each change is a correction
  toward a source or a recorded fit, never a convenience.

**Acceptance**
- **A sample predicts a run.** For the same population, calendar start and seed: every arrival
  of an arriving source in a run with no disruption is in the sample with the same time and the
  same patient, one for one; and the booking with ordinal *k* in a run has the characteristics
  of booking *k* in the sample. **The same population and seed run against two different clinic
  schedules** give different numbers of booked patients and the same characteristics, booking
  for booking. A different calendar start gives a different sample and a different identity.
- A candidate is sampled by overrides alone, with no package written; the sample's identity
  changes with the overrides.
- The population result is written when nothing changed, names the base population as the
  effective one, and lists the frozen and held-back addresses.
- A sample of a simulated year is generated in under a minute; record it.
- On an invented population with one setting deliberately wrong against an invented standard,
  the stage finds it, sets it through "what sets what" with its conversion, and reports before
  and after; a conversion whose units do not agree is refused in preflight. A figure depending
  on three shares that must sum to one is screened by feasible joint moves — none of the three
  is reported "no valid probe" — and fitted, and the shares still sum to one.
- The national report shows every who-arrives figure, generated value and difference. Any
  setting found to disagree with the source it cites is corrected and listed in `PROGRESS.md`.
- A hospital calibration that names a frozen population setting as tunable is refused.

## Phase H70 — The hospital calibrator, proved with two judges

**Do**
- Stage two of §4.6: the specification, preflight, starting point, screen, search, validate,
  final, the four endings and the outputs. Runs through `wardsim run set`; judging through the
  judge command named in the specification; nothing imported from either.
- **The objective** computed from the judgement as the specification says. Required measure or
  disqualifying guard not `compared` (too few, unavailable, inactive or not comparable):
  candidate out, reason recorded. A guard's limit is applied to the mean over the seeds judged.
  Inside the band: zero. Ties: fewest settings moved, then least far (assumption n).
- **The search**: bounded, without derivatives, deterministic given the calibrator's seed, the
  same seeds for every candidate. Begin with a pattern search; record in `DECISIONS.md` why and
  what was considered. Whole steps for counts. Constraint groups are moved together so every
  candidate is one the loader accepts.
- **The budget**: runs for the starting point, screening, validation and the final check set
  aside in preflight; the search stops at a stopping rule or when its share is spent. A run
  that fails is retried once, counted, and then the candidate is out.
- **Reuse and resume** by the identities of §4.5: a finished run is reused only for the same
  run specification and seed; a judgement only for the same judge and standard. So a changed
  standard judges old runs afresh, and a changed setting runs anew.
- **Refusals**: no population result; a run set with anything attached; a judgement not
  against a standard; a frozen population setting named as tunable; writing over a package it
  did not generate, or over stage one's.
- `wardsim-calibrate check <name>`.
- **A second judge**, in the calibrator's test fixtures: a single small program written against
  the contracts only, with one or two measures of its own, sharing no code with `wardsim_judge`,
  supporting `describe` and `standard`.

**Acceptance** (an invented two-unit hospital in the calibrator's fixtures)
- With a standard made from runs at known settings, the calibrator started from other settings
  brings every required measure inside its band on tuning, validation and final seeds, and ends
  **fitted**. The settings it arrives at need not be the known ones: several may fit.
- **The same calibrator, unchanged, completes a calibration with the second judge.**
- **A calibration scripts nothing**: every address resolves to a number that was already a
  parameter; an address naming a step, a journey, a binding or a disruption is refused; the
  packages written contain parameter values only, and a test fails if one holds anything else.
- Run length and the numbers of seeds may be left out of a specification and take the defaults;
  given, they are used, and the preflight's count of runs changes to match.
- **Each ending is produced by a test**: fitted; partly fitted (a standard with one required
  figure no setting can reach), writing its configuration; not fitted (a
  final check made to fail), saying fresh final seeds are needed; interrupted by the operator, then resumed to the same result as running through; and
  interrupted by a search budget too small, then resumed with `--add-budget` to the same result
  as one run with the larger budget — in both, nothing run twice, and the calibration's
  identity unchanged.
- **Coverage does not change the ending**: the same calibration judged by a judge that reports
  one more measure, for which the standard has no figure, ends the same way with the same count
  of targets met; only the coverage line of the report differs.
- **A held-back population value that moves is not lost**: the calibration writes a population
  package extending stage one's, stage one's package is unchanged, and a run started from the
  configuration under `content/configurations/` alone has the simulation digest of the winning
  candidate's run.
- Screening a constrained group reports each member as having an effect, none observable, or no
  valid probe, and drops only the second kind.
- **Losing a measure does not win**: a candidate that admits so few that a required measure is
  `too_few` is ranked out, against one that keeps it.
- **A guard that cannot be computed does not pass**: a candidate whose disqualifying guard is
  `too_few` or `inactive` is out, on tuning seeds and again on final seeds.
- A candidate better on outcomes and past a guard's limit is ranked out.
- Preflight refuses a budget that leaves no search after what is set aside, and prints the
  split and the most the calibration can cost.
- With a shortlist of more values than the cap, the search tunes no more than the cap, chosen
  by effect, and the report lists which were tuned, which were screened and left alone, and
  which showed no effect.
- **A judgement is not reused for a different happening**: two bundles with the same run
  identity as asked and different simulation digests get separate judgements; a pair judged with
  baseline and test swapped is a different judgement.
- The same specification and seed give the same packages twice, byte for byte. The packages
  hold only what differs, load through the ordinary loader, pass the content tests, and a run on
  them has the simulation digest of the winning candidate's run.
- `check` reports a match; after a change to the base package it reports the calibration stale.

## Phase H71 — The conditions hospital calibrated to the national standard, and tried

**Do**
- With the population of H69 fixed, calibrate the hospital on `hospital-two-weeks-conditions`
  against `us-national`: five tuning seeds, five validation, five final; Tunable: from the Assumed and Low values of the hospital (staffing and
  session hours, never physical capacity) and of the conditions behaviour, and the held-back
  population settings (assumption s), **a shortlist of about 30**, each tied to a required
  measure with the reasoning written down; of these **at most about 12 are tuned** (decision
  A3). The budget is set from H62's timing. The report states how many values were tuned against
  how many required targets, so a reader can see how firmly the result is pinned down. Required measures, weights,
  disqualifiers, stopping rules and budget are written into the specification with the
  reasoning, before the search.
- **Before choosing guards as disqualifiers, list which part 2.5 mechanisms the conditions
  configuration turns on.** A guard whose mechanism is off (slots with conditions, if the
  hospital sets none) is reported `inactive`, is not made a disqualifier, and is listed in the
  report; whether to turn the mechanism on in the hospital goes to `CHANGES_NEEDED.md`.
- Confirm the result on a four-week run.
- For each measure in `unreached.md`: a model gap (to `CHANGES_NEEDED.md` with the evidence); a
  figure that does not fit a 200-bed community hospital (say so in the standard's README); or a
  range too narrow (leave it; report it).
- Committed as the set of three named in `content/configurations/`:
  `community-200-conditions-us-national`, the behaviour package if it moved, and the population
  — stage one's, or a package extending it if a held-back value moved.
- **The use it is for, shown end to end**: on the calibrated configuration, a trial over five
  seeds with the scripted client as the declared difference (H68), and both sets judged against
  the national standard (H67).

**Acceptance**
- The report shows the starting point and the result on tuning, validation and final seeds,
  every outcome and every guard, each guard either compared or listed `inactive` with why.
- The calibration ended fitted or partly fitted with its final check passed once on seeds used
  for nothing else, and the report leads with targets met and the standard's coverage, apart; or it ended
  not fitted, and that is reported with what would be tried next.
- No sourced value is outside its range; every constraint holds; no frozen population setting
  moved. The base packages are unchanged (`git diff` shows only new packages under `content/`).
- `hospital-two-weeks-conditions` runs on the calibrated configuration, chosen by name, from
  the viewer; and so does each script in the disruptions library added to it through a run set
  (no conditions manifest carries a disruption, and a calibrated package can stand in only for
  one it extends, so manifests built on the plain hospital cannot use it).
- What it cost in candidate evaluations, runs and time is in `PROGRESS.md`.

## Phase H72 — Calibrated to a region

**Do**
- Population first: stage one against the region's who-arrives figures, committed as
  `community-adults-conditions-us-california-arrivals`.
- Then the hospital: apply the region's `inputs.yaml`; judge that configuration against the
  regional standard uncalibrated; then calibrate. Committed as
  `community-200-conditions-us-california` and its companions, beside the national ones.
- Report four side by side: national; regional population alone; regional population and inputs;
  regional calibration. Say how much of the regional difference each step explains.
- `standards/README.md`: how to add a standard — the files, the sources required, the two parts,
  the measure specification, the checks that run.

**Acceptance**
- As H69 and H71, for the region, with its own final seeds.
- The same manifest and seed on the base, national and regional configurations give three
  bundles naming their configurations, and the judge refuses to pair any two.
- **Adding more is adding files** (rule 18), each shown by a test with invented data and no
  change to any tool's code: a second region extending the national standard; a standard for
  another country that stands alone and uses a measure of an existing form the judge had no
  definition for (one file under `standards/`, one under `judge/measures/`); and a calibration
  whose specification names a different judge for that standard.
- No tool's code contains the name of a country, a region or a standard.

## Phase H73 — Documents, release, hand-over

**Do**
- `JUDGE.md`: what a judge is and is not; the contracts; measures, the opening state and the
  statuses; why the guards are there; comparability; **how to write another judge**, with the
  second judge of H70 as the example.
- `CALIBRATOR.md`: the two stages and why the population comes first; each stage's inputs,
  workflow and outputs; the specification field by field; how the objective is built; the three
  seed sets; the budget and what is set aside; the four endings and what to do after each; how
  to read `unreached.md`; when to calibrate again (a new simulator build, a changed base, a
  changed standard), and what `check` tells you.
- `TRIALS.md`: how to test something attached to a run — which configuration to run on, how to
  make the baseline set, how to produce the test set on the live stack, the judge command, the
  interval and what five seeds can and cannot show, the markers; and that a trial is never an
  input to a calibration.
- Update `ARCHITECTURE.md` (the four pieces and their contracts), `README.md`, `CHANGELOG.md`,
  `CHANGES_NEEDED.md`, `docs/fhir-ig` where the log gained facts.
- Version 0.8.0 in every package. `make ci` green.
- `REVIEW_PART3.md` in the form of part 2's: what contradicts a decision first; what was not
  done; what waits for Sam (push, merge, tag; assumptions g, i, j, m, n, o, r, s, y, z).

**Acceptance**
- A reader with only `JUDGE.md` and a bundle can reproduce a judgement; with only `TRIALS.md`,
  can run the H71 trial; with only `CALIBRATOR.md`, can say what a specification will cost
  before running it.
- Nothing pushed, merged or tagged.

---

## 6. What this part does not do

- It builds no agent and attaches none; trials use a script.
- It builds no trial tool: a trial is two run sets, the live stack, and a judge command.
- It does not make the simulator aware of standards, and adds no judgement to the viewer beyond
  the markers file the viewer already reads.
- It does not calibrate the plain hospital or the record behaviours (assumptions o, m).
- It does not fix every model gap the calibrator finds. It lists them.

## 7. Open points for the review

- Assumptions g, i, j, m, n, o, r, s, y, z (§3).
- **Messiness, later** (Sam, 14 December 2026): a way to take a calibrated hospital and make it
  behave worse on purpose would be good to have, and is not built here. It fits the next point:
  it would be a layer of values laid over a calibrated configuration.
- **A calibration belongs to one configuration.** Its settings do not carry to a sibling (the
  fast-track hospital, another behaviour). Applying one across a family of configurations would
  need a calibration to be a layer of values and not a package.
- **A stale calibration** is detected (`check`) and a trial records which it ran on; whether old
  ones are kept needs a version in the name.
- **Five seeds and two weeks** are defaults (decision w). H70's starting point reports where
  seed-to-seed variation is wider than a band, and where two weeks gives too few cases; raising
  either is a setting, at a cost in runs.
- Whether the viewer should show a judgement beside a run, and not only its markers.
- Whether a trial deserves a tool of its own once agents exist.

## 8. What the reviews of 14 December changed

**The first review**, and Sam's account of use (calibration rare, trials frequent, judges
serving both, different judges possible, clean interfaces between all):

| Finding | Change |
|---|---|
| The calibrator had no home of its own and could use only the built-in judge | `judge/` and `calibrator/` are separate top-level tools; the calibrator reaches a judge by command; standards in `standards/`; written contracts (§4.2); a second judge proves the swap (H70) |
| The objective could reward losing a measure; trade-offs undefined | The objective belongs to the calibration's specification (rule 7, §4.6) |
| The worked calibration used the plain hospital | The conditions configuration is the one calibrated (decision l) |
| A citation and a matching name do not make numbers comparable | Standards state what each figure measures; the judge compares only on a full match (rule 8) |
| Held-out seeds became tuning seeds | Three sets: tuning, validation, final used once |
| The runner always attached the scripted client; a shared warm-up could carry another configuration's state | Nothing attached by default; each run warms up under its own settings (H62) |
| The pairing rule refused one of its own demonstrations | A pair is a common specification plus one declared difference (§4.4) |
| "Move a setting within its range" was underspecified | Addresses, types, units, steps and constraints (H64) |
| No identities for reuse | Identities and a simulation digest (§4.5) |

**Sam, on how a calibration works** (decisions p, q):

- The calibrator works on averages over repeated runs, on the same seeds for every candidate,
  changing settings and testing which way the averages move (rule 14, §4.6 stage two).
- **The population is calibrated first, without simulation** (rule 11, §4.6 stage one, H69): a
  new command generates a population; standards have a who-arrives part; the judge has a
  `population` command; the settings it settles are frozen for the hospital stage. A region's
  population differences are no longer "inputs" inside the hospital calibration.
- The workflow, inputs and outputs of each stage are written out (§4.6).

**The second review:**

| Finding | Change |
|---|---|
| 1. The run cache could return the wrong experiment | A run's identity is a digest of the whole effective run specification, with calendar start and disruption contents; a calibration's identity includes the simulator build and base (§4.5; H61 and H62 acceptance) |
| 2. No rule for when the calibrator has finished | Stopping rules in the specification; validation and final runs set aside in preflight; four endings — fitted, partly fitted, not fitted, interrupted — each with what is written (§4.6; a test per ending in H70) |
| 3. Two inputs of the judge contract were implicit | Contracts for the standard and for the judge's description; the baseline command takes run-set indexes that carry the declared difference; "none" allowed (§4.2, H68) |
| 4. A hard guard could vanish from the objective | Every disqualifying guard is required; not compared means out; the limit applies to the mean over seeds; an `inactive` status separates "off" from "none happened" (rule 9, §4.3, H70, H71) |
| 5. The starting state was missing from the measurement rules | The opening snapshot is in the bundle; measures start from it; the full-window bed is an acceptance test (§4.3, H61, H66) |
| 6. Historical regression tests needed pinned inputs; H66 could not precede H65 | Bundles pinned in H61 before any model change, with an explicit format conversion; H66 reproduces the pinned outputs and now depends on H65 |
| 7. Trial markers had no statistical meaning | The interval's method and level are stated; markers are descriptive, at stated thresholds and events (§4.4, H68) |

**Sam's answers of 14 December** (decisions u–x): California and the United States are only
the first standards, and adding regions, countries, measures and judges is adding files (rule
18, standards may extend one another, H72's tests); a calibration pushes averages and scripts
nothing, and standards hold outcome goals only (rule 16, tests in H67 and H70); run length and
numbers of seeds are optional with defaults (assumption y); a calibration never strives for a
complete match and partly fitted is an ordinary result, including where a standard has no
figure for a measure (rule 17, the `no_figure` status, the endings). Making a calibrated
hospital behave worse on purpose is noted for later (§7).

**The third review:**

| Finding | Change |
|---|---|
| 1. A population alone cannot generate booked patients, and arrivals depend on the calendar | A sample takes a calendar start; for booked sources it draws a stated number of bookings with characteristics and no times; how many booked patients there are is a stage-two figure (§4.2, §4.3, H69, with the two-schedules test) |
| 2. Stage one had no way to try a candidate, no mapping from figure to setting, no result for stage two | Overrides on the sample command; "what sets what" with conversions in the population specification; objective, stopping rule and budget for the fit; a machine-readable population result, always written (§4.2, §4.6) |
| 3. Stage two could lose a population change | The calibrated configuration is always a set of three in `configuration.yaml`; a moved held-back value goes in a population package extending stage one's, which is never written over (§4.6, H70, H71) |
| 4. Screening could reject a whole constrained group | Feasible joint moves; "no observable effect" told apart from "no valid probe" (§4.6, H69, H70) |
| 5. A trial judgement could be reused for a different happening | A judgement is keyed by the simulation digests of the bundles, with roles and pairing (§4.5, H70) |
| 6. No way to resume after the budget ran out | `resume --add-budget`; the budget is outside the calibration's identity; validated candidates and revision rounds are stated, so the cost has an upper bound (§4.5, §4.6, H70) |
| 7. The report confused fit with the standard's coverage | The ending rests on required targets alone; coverage is reported beside it and never changes it (§4.6, H70) |

**The builder's review against the code (15 December):**

| Finding | Change |
|---|---|
| 1. The configuration file sat in the calibrator's folder, where the simulator may not look | It is content, under `content/configurations/`; no content test looks under `calibrator/` (§4.1, §4.6, H64) |
| 2. Need for a bed was fitted to length of stay as lived, counting the hospital's delays twice | Lived length of stay is a what-happens figure; the durations of need are held back for stage two (§4.3, assumption s, H65) |
| 3, 4. Restore does not refuse another population or behaviour; the conditions manifest has no warm-up or seed | The run-set path never loads a snapshot made elsewhere; warm-up is added through the run set; a snapshot test for the conditions configuration (H62) |
| 5. No conditions manifest has disruptions | Disruptions are added through a run set (H71) |
| 6. A candidate run as overrides and the result run as packages must be the same run | How a value was arrived at is an execution detail; rounding fixed (§4.5) |
| 7. H61 too big; the judge tied to the truth's entities | H61 defines two contracts, the rest in their own phases; the opening state is given as log entries (§4.2, H61) |
| 8. Smaller points | Same seed in the identity test; "measures within bands" in H70; assumption m reworded; bookings drawn as a run draws them |

Its five questions were answered by Sam on 15 December and are decisions A1–A5 in §3: numeric
ranges, with a default for Assumed values; staffing may move and physical capacity may not; a
shortlist of about 30 screened and at most about 12 tuned, with the budget set after a timed
run; open sources, or ones Sam obtains; the branch and `CLAUDE.md`.

Differing from the first review in one thing: it had the judge return the objective. Here the
judge gives no single number; the calibration's specification builds the objective from the
judgement.
