# Development plan, part 3 — a judge outside the hospital, and a hospital tuned by it

Phases H61–H71. Written 11 December 2026 for a model that will build it without further
conversation. It follows `DEVELOPMENT_PLAN_PART2.md` (H27–H60) and the fixes to it
(`CHANGES_NEEDED.md` §9 and §10).

**What this part delivers**

1. **A judge**: a program outside the simulator that reads finished runs, computes measures of
   outcome, and compares them with a reference. The reference is either a **standard** (national
   or regional figures) or a **baseline run** (the same hospital and seed, run another way).
2. **A calibrator**: the judge, plus a loop that changes the hospital's settings so that later
   runs come closer to a standard. Its result is a **calibrated configuration**: named content
   packages, stored beside the base ones, that any run manifest can choose — one for the
   national standard and one for a region. The use it is built for: calibrate once with nothing
   attached, then run that same configuration many times with different agents attached and
   compare the outcomes.
3. **A worked example of judging**, for people who will judge agents: the same judge compares a
   run with something attached against a run without, by outcome alone.

No agent and no AI model is added anywhere. The simulator itself still does not judge.

---

## 0. How this plan is worked

§0 of `DEVELOPMENT_PLAN.md` applies in full, with the additions in §0 of part 2: build straight
through; one review, after H71; commit locally after each phase (`H<N>:` prefix), never push,
merge or tag; assume, log with **[A]** in `DECISIONS.md` (new §22, numbers continuing from the
last used) and in `ASSUMPTIONS.md`, and continue; research before numbers; never hand-write a
code or a citation; a `CHANGELOG.md` entry in each phase that changes what an outside party sees.

Three additions for this part:

- **Do not start until the part 2 fixes and part 2.5 are in** (`DEVELOPMENT_PLAN_PART2_5.md`,
  phases M1–M13: care teams apart from wards, the order of work, who knows what, loops that
  never close, tasks that lapse, patients who worsen, what a message costs). It changes how the hospital behaves, and its last phase
  adds guard measures and movable settings to this plan. H61 checks this (§5). A calibrator run on a
  hospital with known defects tunes around the defects.
- **A structural gap is fixed in the model, never tuned away.** If a measure cannot be brought
  into range without a setting leaving its sourced range, the calibrator says so and the gap goes
  into `CHANGES_NEEDED.md`. It is a finding, not a failure.
- **Long runs go in the background and in parallel**, one process a run. A two-week run of the
  whole hospital takes about 100 s and four weeks about 214 s (H44). Record what each
  calibration cost in `PROGRESS.md`.

## 1. What to read before starting

`CLAUDE.md`; `docs/full-hospital/ARCHITECTURE.md`; `PROGRESS.md` from H27 on; `REVIEW_PART2.md`;
`CHANGES_NEEDED.md` §7, §9, §10; `findings/H44-soak.md` (the seven measures outside tolerance);
`scripts/soak_report.py` and `scripts/baseline.py` (the comparison that already exists);
`engine/wardsim_content/wardsim_content/resolve.py` and `schema.py` (`Parameter`, `Override`);
`engine/wardsim_world/wardsim_world/measures.py`; `research/parameter-register.csv`;
`docs/DOMAIN.md`; `docs/full-hospital/EMBEDDING.md` (the markers file).

## 2. Rules that bind every phase

1. **The simulator does not judge.** Nothing under `engine/`, `services/`, `shared/`, `content/`
   or `ui/` holds a target, a standard, a score or a verdict, and none of them imports the judge.
   A test enforces it (H61).
2. **The judge is an outsider.** It lives in `judge/`. It uses only what any outside party has:
   run manifests, the command that runs one, and the run bundle on disk. It may import
   `wardsim_contracts` and nothing else of WardSim's. A test enforces it (H61).
3. **Outcomes, not behaviour** (Sam, 11 December 2026). The judge measures what happened to
   patients, staff, places and the record. It never inspects what an agent did or how. Whether
   something attached to a run helped is read from the difference in outcomes between that run
   and a run without it.
4. **Measures must be wide enough to catch harm done elsewhere.** Every reference names
   **guard** measures beside the outcomes it cares about: staff load, other units, who benefits,
   harm from delay, the state of the record (H65). A report never shows an outcome without its
   guards.
5. **The judge reads the truth, from the bundle.** Agents see only the record; the judge is on
   the observer's side.
6. **Every reference figure has a source**, recorded as the register records one: what was
   measured, where, when, on whom, and how well it fits a 200-bed community hospital. No figure
   is invented and no citation is written from memory; if a source cannot be opened, the figure
   is not used.
7. **Sourced settings move only inside their source's range.** Settings marked `Assumed` or
   `Low` are the free ones, inside bounds the calibration states. A calibration never edits the
   package it started from; it writes new packages that extend it (§4.4), and running it again
   replaces only its own output.
7a. **Every number in content traces to a research row or to a recorded calibration.** A value a
   calibration set says so: the value it replaced, the reference set, and the calibration that
   produced it. Content still holds settings only — never a target or a standard.
8. **One run proves nothing.** Every judgement is made over several seeds and reports the
   spread. A calibration is tuned on some seeds and checked on others.
9. **Same inputs, same judgement.** The judge and the calibrator draw nothing from the clock or
   an unseeded generator. The same bundles and reference give the same judgement file, byte for
   byte; the same specification and calibrator seed give the same overrides.
10. **No single number hides the rest.** The calibrator needs one distance to minimise (§4.3);
    reports always show every measure, and the distance is never called a score.
11. **Open-source only**, as everywhere. Prefer the standard library; a numeric library is
    allowed if it is OSI-approved and recorded in `docs/DEPENDENCIES.md`.

## 3. Decisions already taken

Sam's, 11 December 2026 — record them in `DECISIONS.md` §22 as **[D]** in H61:

| # | Decision |
|---|---|
| a | A judge is built in this project. It needs no agents and no AI, so the rule against those is untouched |
| b | The judge is separate from the simulator: its own package, using only public faces. The simulator's rule against judging stands |
| c | A judge is measures, a reference and a comparison. The calibrator is a judge plus a loop that changes settings. A judge of agents is the same judge with a baseline run as its reference |
| d | The judge measures outcomes, not behaviour. Side effects are caught by measuring widely |
| e | Calibration is to national standards, and to regional standards as well |
| h | A calibration's result is stored as named content packages beside the base ones — several configurations, and several versions of one, on disk at once — and a run chooses one by name at run time. They are committed. ("Hospital" here means the whole configuration that drives a run: hospital, population and anything else a manifest names) |

Assumed by this plan — record as **[A]**, each open to Sam at the review:

| # | Assumption | What would change it |
|---|---|---|
| f | "National" is the United States, as the register's sources are | Sam names another country |
| g | The first region is California: it has mandated nurse-to-patient ratios and public hospital data, so its inputs and its outcomes both differ from the national picture in documented ways | Sam names a region; or H64 finds the public data too thin, and takes the region with the best data and says so |
| i | `scripts/soak_report.py` moves into the judge. `scripts/baseline.py` stays: it guards the engine against accidental change and compares a run with itself, not with a standard | — |
| j | The scripted client that already exists stands in for "something attached to a run" in H67. It is a script, not an agent | — |

## 4. The shape of what is built

### 4.1 Where things live

```
judge/
  wardsim_judge/            the package (a uv workspace member)
    bundle.py               reading a run bundle: manifest, resolved parameters, log
    measures.py             computing measures from a log
    reference.py            reference sets and baselines
    compare.py              run(s) against a reference; seeds, spread, guards
    report.py               judgement.json and the Markdown report
    calibrate/              specification, screening, search, overrides, provenance
    cli.py                  `wardsim-judge`
  measures/                 measure definitions, as data
  references/
    us-national/            reference.yaml, sources.csv, README.md
    us-california/          the same, plus inputs.yaml
  calibrations/<name>/      a calibration's specification, provenance and reports
  tests/
content/
  hospitals/<base>-<set>/   a calibrated hospital: extends <base>, states only what differs
  populations/<base>-<set>/ a calibrated population, where the reference set changes it
  runs/                     manifests that choose them
docs/full-hospital/JUDGE.md how the judge works, and how to write another
```

Derived tables and run bundles stay under `working/`, uncommitted, as before.

### 4.2 Measures

A measure definition is data: a name, what it counts or times, between which named points or
log entry kinds, over which units, a unit of measure, a **direction** (`lower`, `higher` or
`in_band`) and a **role** (`outcome` or `guard`). The judge's code knows the forms (count, rate,
share, quantile of a duration, time-weighted level); the definitions name the hospital's units
and points. The judge is outside the engine, so its data may name them; its code does not.

A measure is computed over a window (the default leaves out a warm-up) and returns a value and
how many things it was computed from. A measure computed from too few is reported as such, not
compared.

**Guard measures from part 2.5 (added in M13).** Part 2.5 makes these facts of harm and load
appear in the log, each a plain fact with its cause; the judge should carry them as guards, so an
agent that shortens stays by dropping observations or leaving loops open is seen doing so:
dues lapsed (`due_lapsed`, with the load) and help not given (`acted_alone`, and content's
consequence such as `fell`); responses late or not called (`trigger` to `treated`; `call_not_made`)
and the consequences drawn while waiting (`came_to_harm`); intentions open at the end of the window
(`intended` without `closed`), and how long the closed ones were open; facts lost when work changed
hands (`lost_at_handover`); work sent to someone away (`not_there`); message load (`message_read`,
its `load`); days placed outside the patient's service (`placed_outside_service` to leaving); slots
lost (`slot_lost`); steps out of step (`out_of_step`, `done_apart`).

**Settings a calibration may move (added in M13).** The part 2.5 behaviour settings in
`content/behaviours/conditions/parameters.yaml` (placement wait, put-off and decline shares,
recording and reading, handover pass shares, rota staleness, closing shares, the due-lapse load,
call miss shares and delay, message costs and act shares), and the population's course
(`worsen-share`, onset, rate). Most are Assumed (`research/findings/K/K3-verified.md`).

### 4.3 References and comparison

A **reference set** is a folder: `reference.yaml` lists, for each measure it speaks to, the
figure, a band around it (from the source's own spread where it gives one), a weight, and the
row of `sources.csv` it comes from. A regional set may also carry `inputs.yaml`: overrides to
sourced settings that differ in that region, each with its own source (a mandated ratio, a
different mix of patients).

A **baseline** is a set of bundles: same manifest, same seeds, run another way.

Comparison takes a set of runs and a reference and gives, per measure: the value in each run,
the mean and spread over seeds, the reference, and the difference. Against a standard the
difference is expressed in bands. Against a baseline it is paired seed by seed, with an interval
over seeds. The **distance** the calibrator minimises is the weighted sum of squared differences
in bands, outcomes and guards alike; it appears in calibration logs only.

### 4.4 The calibrator

A **calibration specification** names: the manifest; the reference set; the settings that may
move and their bounds; the seeds to tune on and the seeds to check on; the length of run; the
budget in runs; the calibrator's own seed.

It works in three steps. **Screen**: move each free setting alone, low and high, and record
which measures respond; settings that move nothing are dropped and reported. **Search**: a
bounded search without derivatives over what is left, each candidate judged over all the tuning
seeds, runs in parallel. **Check**: judge the best candidate on the held-out seeds and report
both.

While it searches, a candidate is a base manifest plus an overrides file; nothing is written to
content. When it is done it writes two things.

**The calibrated configuration, in `content/`.** For each package whose settings changed, a new
package that `extends` the base and holds only the parameters that differ — never a copy of the
whole (the copies made in part 2 lost fields; `CHANGES_NEEDED.md` C2). It is named for the base
and the reference set (`community-200-us-national`). Each changed parameter keeps its
`traces_to` and gains a `calibrated` entry: the value it replaced, the reference set, and the
calibration's name and digest. A regional set's `inputs.yaml` becomes sourced parameters in the
same packages, tracing to the region's own rows. The calibrator also writes one plain manifest
that runs the configuration, and lists the others it could be used with: any manifest becomes a
calibrated one by naming these packages.

**The record of the calibration, under `judge/calibrations/<name>/`:** `provenance.json`
(specification, reference set and its sources, versions, seeds, every candidate tried and its
distance, and a digest of each package written), `report.md`, and `unreached.md` — the measures
still outside their band and what that points to.

A calibrated package is generated: it carries a header saying so and is not edited by hand. A
test regenerates each committed one from its provenance and fails if they differ. Calibrating
the same base against the same set again replaces that configuration; to keep both, the
specification gives the new one a different name.

### 4.5 What the simulator gains

Four small things, none of them judging: a way to run a manifest headless with an overrides
file (if not already there); machine-readable ranges on parameters, and a place on a parameter
to say a calibration set it (H63); a manifest able to say which configuration it runs on without
being copied (H63); and a description of the run bundle's format in `wardsim_contracts`, so an
outsider can read one without importing the engine (H61).

## 5. Sequence

| Phase | What | Depends on |
|---|---|---|
| H61 | Start: fixes checked, decisions recorded, the judge's skeleton and its two walls | part 2 fixes |
| H62 | Two structural gaps closed: operating lists, and a warm start | H61 |
| H63 | Every setting a calibration may move is a parameter, with a range | H61 |
| H64 | Research: the national reference, a regional one, and what harm to guard against | H61 |
| H65 | Measures, computed from a bundle | H61 |
| H66 | Judging runs against a standard | H64, H65 |
| H67 | Judging runs against a baseline | H65 |
| H68 | The calibrator | H63, H66 |
| H69 | The hospital calibrated to the national reference | H62, H68 |
| H70 | The hospital calibrated to a region | H69 |
| H71 | Documents, release 0.8.0, and the hand-over | all |

H62–H65 do not depend on one another and may be taken in any order.

---

## Phase H61 — Start

**Do**
- Confirm the part 2 fixes are committed. These matter most here and must be done, not deferred:
  E7 (log order must not depend on the hash seed), E1–E6 (stuck patients, devices and staff
  distort every measure), A2 and A11 (runs from a snapshot), C1–C5 (disruptions and parameters
  that disagree with their rows). If any is open, fix it first as part of this phase and say so.
- Record §3 in `DECISIONS.md` §22 and `ASSUMPTIONS.md`. Update `CLAUDE.md`: this plan is the
  current one; the simulator does not judge; the judge lives in `judge/` and is an outsider.
- Create `judge/wardsim_judge` as a workspace member with the SPDX headers, lint, `mypy --strict`
  and tests wired into `make ci`.
- **The two walls**, as tests: (1) nothing under `engine/`, `services/`, `shared/`, `content/`,
  `ui/src` imports or names the judge, and none holds a file of targets; (2) `judge/` imports no
  WardSim package but `wardsim_contracts`.
- Describe the run bundle in `wardsim_contracts`: the files, the log entry envelope, the named
  points, the resolved parameter set. Generate its JSON Schema with `make schema`. A test reads
  a real bundle against it.
- `wardsim_judge.bundle`: open a bundle using that description only. Refuse a bundle of an older
  format with a clear message.
- Find the command that runs a manifest with no services (`scripts/soak.py` does it today).
  Make it a proper subcommand of the `wardsim` command line if it is not one, taking a manifest,
  a seed, an output folder and an optional overrides file, and writing the resolved parameters
  as now.

**Acceptance**
- `make ci` green with the new package. Both wall tests fail when deliberately broken (try it,
  record it, undo it).
- A run started by the new subcommand with an overrides file records each override and what it
  replaced, and is identical to the same run started from a manifest carrying those overrides.
- The same seed run twice in two separate processes gives byte-identical logs (this is what E7
  protects; keep the test).

## Phase H62 — Two structural gaps

Both are in `CHANGES_NEEDED.md` and both would otherwise be tuned around.

**Do**
- **Operating lists booked by expected length.** A booking takes the time its case is expected
  to need (from the duration table the case draws from), not a fixed slot. Research rows for
  scheduled against actual duration go in the register first. General engine change; no kind of
  unit named.
- **A warm start for whole-hospital runs.** Wards start empty today, so occupancy is low for
  days. Give the whole-hospital manifests a warm-up snapshot to start from (the mechanism exists;
  A2 and A11 must be fixed), or a longer measured warm-up if a snapshot cannot be made
  identical. Record which.
- The H27 emergency-department baseline holds, or the change is explained.

**Acceptance**
- The share of lists running past their end moves toward its register row and is reported
  beside it; nothing is tuned to get there.
- Ward occupancy is steady from the first measured day (no upward drift over the first week,
  shown over five seeds).
- A run from the warm-up snapshot is identical to the same run continued without interruption.

## Phase H63 — Settings a calibration may move

**Do**
- List every setting behind the seven measures in `findings/H44-soak.md`, and every setting in
  `CHANGES_NEEDED.md` C3 (sizes and staffing with no register row). Anything that is a literal in
  a hospital file and cannot be reached by a manifest override becomes a parameter the hospital
  file refers to. No value changes in this phase.
- `Parameter` gains an optional `range`, copied from its register row's Range. A content test:
  every value lies in its range; every `Assumed` or `Low` parameter that H68 may move has one.
- Give each C3 setting a register row from a real source where H64's research finds one; where
  none exists, a row that says `Assumed`, with a range and the reasoning.
- An override that takes a sourced parameter outside its range is refused by the loader unless
  the manifest says `beyond_range: true` for it; the resolved parameters record that.
- `Parameter` gains an optional `calibrated` entry (the value replaced, the reference set, the
  calibration's name and digest). The content test for traced numbers accepts it beside
  `traces_to` (rule 7a), and refuses one that names a calibration with no record under
  `judge/calibrations/`. This is the one place content refers to the judge, by name only; the
  wall test of H61 allows exactly this field.
- **Choosing a configuration at run time.** Today a manifest fixes its hospital and population.
  Let the run command, the operator's control and the viewer's "create" form take a manifest
  **and**, optionally, the packages to run it on, so `hospital-two-weeks-plain` can be run on
  `community-200` or on `community-200-us-national` without a second manifest. The bundle
  records what was chosen. A package may stand in only for one it extends.
- Check that a package which extends another and states a handful of parameters loads with
  everything else inherited — absence reasons, where staff may work, layout — and fix the loader
  where it does not.

**Acceptance**
- Runs are byte-identical before and after this phase for the same seed (settings moved, values
  did not).
- The judge can list, from the resolved parameters alone, every setting with its value, range
  and confidence.
- An invented hospital in the test fixtures, extended by a package that changes two parameters,
  runs every disruption and behaviour the base runs, and the bundle names the package chosen.
- The same manifest run on the base and on the extension is offered in the viewer's form
  (checked once in a browser; recorded in `STRESS.md`).

## Phase H64 — Research

All of it before H66. Findings under `docs/full-hospital/research/findings/J/`, as before.

**Do**
- **National reference.** For each outcome the hospital produces, the best national figure and
  its spread: emergency department (arrival to provider, length of stay for those sent home and
  those admitted, left without being seen, boarding), inpatient (occupancy, length of stay,
  discharges by hour), critical care, imaging and laboratory turnaround, operating suite (first
  case on time, turnover, overrun, cancellation on the day), outpatient (non-attendance, wait in
  clinic), transport and cleaning turnaround. Prefer federal and registry sources; note the year
  and the population.
- **Regional reference** (assumption g). The same outcomes where the region publishes them, and
  the **inputs** that differ: mandated staffing ratios, case mix, admission rates. Each with its
  source.
- **What to guard.** What the literature says goes wrong when throughput is pushed: missed
  breaks and overtime, handovers cut short, boarding moved from one unit to another, the least
  urgent waiting longer, returns within 72 hours, records filled in late. For each, whether the
  simulator records what is needed to measure it; what it does not record goes into
  `CHANGES_NEEDED.md`.
- Verify every citation by opening it. A figure whose source cannot be opened is left out and
  listed as wanted.

**Acceptance**
- `judge/references/us-national/sources.csv` and `us-california/sources.csv` exist, each row
  with the register's columns. No row without a source that was opened.
- A table in the findings: each outcome, national figure, regional figure, and whether the
  simulator can measure it today.

## Phase H65 — Measures

**Do**
- `wardsim_judge.measures`: the forms in §4.2, computed in one pass over a log without holding
  it in memory.
- Measure definitions under `judge/measures/` for every outcome in H64's table that the
  simulator can measure, and for the guards: staff (breaks not taken, minutes stayed late,
  requests and interruptions received per person-shift, time uncovered), other units (boarding
  hours, beds nobody can staff, occupancy by unit), who benefits (each wait by acuity, as
  quantiles and not only a mean), harm (the consequences-of-delay events), devices (time waiting
  for one), the record (lateness of writes; entries wrong or missing where a behaviour makes
  them so).
- Move `scripts/soak_report.py`'s measures onto the library and delete the script; its numbers
  on the H44 bundle must be reproduced first.
- Where a guard needs something the log does not say, add it to the log in the engine as a plain
  fact with no judgement, with the IG's event documentation updated.

**Acceptance**
- On the H44 four-week bundle the library reproduces every figure in `findings/H44-soak.md`.
- Four weeks of log measured in under 30 s with flat memory; record both.
- A test per form on a hand-written log with known answers, including an empty window and a
  measure with too few cases.

## Phase H66 — Judging against a standard

**Do**
- `wardsim_judge.reference`: load and validate a reference set; every figure must name a source
  row that exists and a measure that is defined.
- `judge/references/us-national/reference.yaml` and the regional one, from H64. Bands from the
  sources' own spread; where a source gives none, a stated band marked assumed.
- `wardsim_judge.compare` and `report`: over a set of bundles, per measure, the value by seed,
  mean and spread, the figure and band, the difference in bands; outcomes and guards in separate
  tables; measures that could not be compared listed with the reason. Output `judgement.json`
  (stable order, no timestamps) and a Markdown report.
- `wardsim-judge standard --reference <set> <bundles…>`.

**Acceptance**
- The same bundles and reference give a byte-identical `judgement.json` twice.
- Judging the uncalibrated hospital against the national reference over five seeds reproduces
  the direction of all seven H44 findings, or explains each that changed (H62 will have moved
  some).
- A reference naming an undefined measure or a missing source is refused with a clear message.

## Phase H67 — Judging against a baseline

The worked example of judging something attached to a run.

**Do**
- `wardsim-judge baseline --baseline <bundles…> --run <bundles…>`: pair bundles by manifest and
  seed; refuse pairs whose resolved parameters differ in anything but what was attached. Per
  measure: the paired difference by seed, its mean, and an interval over seeds; "no difference
  shown" when the interval spans zero.
- The report leads with the outcomes asked about and shows every guard beside them, with any
  guard that moved the wrong way listed first.
- Markers: write the markers file the viewer already reads (`EMBEDDING.md`), one marker where
  each measure's running difference first leaves its interval, so the two runs can be opened
  side by side at the moments that matter.
- Demonstrate with the scripted client (assumption j) on an emergency-department manifest over
  five seeds, and with one disruption manifest against its plain twin.

**Acceptance**
- A run judged against itself shows no difference on every measure.
- Plain against disrupted shows the disruption in the measures it should touch, with the
  markers opening at the right moments in the viewer (checked once in a browser; recorded in
  `STRESS.md`).
- A pair with different seeds or different parameters is refused.

## Phase H68 — The calibrator

**Do**
- The specification, screen, search and check of §4.4. Runs are started through the H61
  subcommand as separate processes, in parallel up to a stated limit; a failed run is retried
  once and then counted as a failed candidate.
- The search: bounded, without derivatives, deterministic given the calibrator's seed. Begin
  with a pattern search over the screened settings; record in `DECISIONS.md` why that method and
  what was considered. Integer settings (people, beds) move in whole steps.
- A calibration can be stopped and resumed: every finished run is kept and never repeated.
- The outputs of §4.4: the calibrated packages and a manifest in `content/`, and the record
  under `judge/calibrations/`. `unreached.md` says, for each measure still outside its band,
  which settings were at a bound.
- A calibration writes only its own packages and manifest in `content/`, its own folder under
  `judge/calibrations/`, and `working/`. It refuses to write over a package it did not generate.
- `wardsim-judge calibrate --check <name>` regenerates the packages from the provenance and
  says whether the committed ones match.

**Acceptance**
- On an invented two-unit hospital in the judge's test fixtures, with a reference made from a
  run at known settings, the calibrator started from other settings recovers them within the
  bands, on tuning and held-out seeds.
- The same specification and seed give the same packages twice, byte for byte.
- The packages written hold only what differs, load through the ordinary loader, pass the
  content tests, and a run on them equals the run of the winning candidate.
- Pointing the calibrator at a hand-written package of the same name is refused.
- A reference that cannot be reached inside the bounds ends with a clear `unreached.md`, not a
  crash and not a silent best effort.
- Stopping and resuming gives the same result as running through.

## Phase H69 — The hospital calibrated to the national reference

**Do**
- Calibrate `hospital-two-weeks-plain` (warm start) against `us-national`: five tuning seeds,
  five held out. Free settings: those `Assumed` or `Low` from H63, inside their ranges.
- Confirm the result on a four-week run.
- For each measure in `unreached.md`, decide whether it is a model gap (to `CHANGES_NEEDED.md`
  with the evidence), a reference that does not fit a 200-bed community hospital (say so in the
  reference's README), or a setting whose range is too narrow (leave it; report it).
- The result is committed as `content/hospitals/community-200-us-national` (and a population
  package if any population setting moved), with its manifest in `content/runs/`.
- **The experiment it is for, shown end to end:** on the calibrated configuration, over five
  seeds, a run with nothing attached and a run with the scripted client attached, judged against
  each other with H67 and against the national reference with H66.

**Acceptance**
- The report shows before and after, tuning and held-out, every outcome and every guard.
- Held-out distance is within a stated margin of tuning distance; if not, say the calibration
  fits its seeds and reduce the free settings.
- No sourced setting is outside its range. The base packages are unchanged (`git diff` for
  this phase shows only new packages and manifests under `content/`).
- The calibrated hospital can be chosen in the viewer and runs with every disruption manifest.
- What it cost in runs and time is in `PROGRESS.md`.

## Phase H70 — The hospital calibrated to a region

**Do**
- Apply the region's `inputs.yaml` first; judge that hospital against the regional reference
  uncalibrated; then calibrate the free settings. The result is committed as
  `community-200-us-california` and the matching population package, beside the national one.
- Report the three side by side: national calibration, regional inputs alone, regional
  calibration. Say how much of the regional difference the inputs explain on their own.
- Write `judge/references/README.md`: how to add a region — the files, the sources required,
  the checks that will run.

**Acceptance**
- As H69, for the region.
- The same manifest and seed run on the base, the national and the regional configuration
  gives three bundles, each naming its configuration, and the judge refuses to pair any two of
  them as baseline and run.
- Adding a third, invented region in a test needs only files under `judge/references/`.

## Phase H71 — Documents, release, hand-over

**Do**
- `docs/full-hospital/JUDGE.md`: what the judge is and is not; the measures and why the guards
  are there; the two kinds of reference; how to judge a run of your own agents against a
  baseline, step by step, with the commands; how to write a different judge from the bundle
  description alone.
- Update `ARCHITECTURE.md` (the judge as an outsider), `README.md`, `CHANGELOG.md`,
  `CHANGES_NEEDED.md` (every item this part closed or opened), `docs/fhir-ig` where the log
  gained facts.
- Version 0.8.0 in every package. `make ci` green.
- `docs/full-hospital/REVIEW_PART3.md` in the form of part 2's: what contradicts a decision
  first; what was not done; what waits for Sam (push, merge, tag; assumptions f, g, i, j).

**Acceptance**
- A reader with only `JUDGE.md` and a bundle can reproduce a judgement.
- Nothing pushed, merged or tagged.

---

## 6. What this part does not do

- It builds no agent and attaches none; H67 uses a script.
- It does not make the simulator aware of standards, and adds no judgement to the viewer beyond
  the markers file the viewer already reads.
- It does not calibrate behaviours (stale record, human limits and the rest); they are judged,
  not tuned.
- It does not fix every model gap the calibrator finds. It lists them.

## 7. Open points for the review

- Assumptions f, g, i and j (§3), above all the choice of region.
- How calibrated configurations are versioned when the base hospital changes under them: this
  plan regenerates and replaces; keeping old ones would need a version in the name.
- Whether the viewer should show a judgement beside a run, and not only its markers.
- Whether a durable record of every judgement of a run belongs in the run's bundle or stays
  beside it.
