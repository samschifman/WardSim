# Trials

A **trial** is how an agent system is tested: a **baseline** set of runs and a set with the system
attached, on the same seeds, judged against each other. Since part 4 the **trial runner** does it
unattended from one specification: `wardsim-trial` (`trial/`). It is an outsider like the judge
and the calibrator: it reaches the simulator and a judge by command, the stack by the operator's
HTTP face, and the system by command or network call. A trial is never an input to a calibration.

How to attach a system, what each part of the contract is for and how to read the report:
[`ATTACHING.md`](ATTACHING.md). The plan and its decisions: `DEVELOPMENT_PLAN_PART4.md`,
`DECISIONS.md` §32.

## Running one

```bash
uv run wardsim-trial check my-trial.yaml      # load and check; runs nothing
uv run wardsim-trial plan my-trial.yaml       # the baselines, what is left, a floor on the time
uv run wardsim-trial run my-trial.yaml        # everything not yet done; judge; report
uv run wardsim-trial resume my-trial.yaml     # after a stop or a crash: nothing done twice
uv run wardsim-trial add-seeds my-trial.yaml 16 17
uv run wardsim-trial report my-trial.yaml
```

The record is written beside the specification, under `trials/<name>/`: the specification as run,
provenance, the plan, the **ledger** (every execution, written ahead of each step), the **pin**,
the gate's result, each arm's index, the pairs as judged, the judgements and `report.md`. A `STOP`
file there, or an interrupt, stops the run in hand cleanly (`interrupted`: run again on `resume`,
never charged) and ends the trial. A stopped trial writes `report.md` too, with what was run and
what it cost and no judgement; the runner names the report only if there is one.

What the runner does, in order:

1. **Baselines**, with nothing attached, headless and reused by identity (warm-ups kept), in the
   record or in a shared store (below).
2. **The stack**: its own (four services under a `wardsim-trial…` project, only the API
   published, credentials required) or a given one declared dedicated to trials.
3. **Reconciliation** of anything the ledger shows unfinished; a run on the stack that is not the
   trial's is never touched.
4. **The gate** (decision T15): one run with nothing attached on the stack must be the headless
   baseline's run, digest for digest. If not, every baseline runs on the stack. From 0.10.1 the
   gate is expected to pass: a failed gate is a fault to report, with `sameness.json`.
5. **Each test run** through its lifecycle, with its outcome (`ATTACHING.md`, "What makes a run
   invalid").
6. **The pairs**, of the seeds valid on both sides; the judge; the **report**, which asks first
   whether the hospital did the same work.

**The clock.** Every test run is made with the specification's `clock:` (`tailSeconds`,
`maxHoldSeconds`, the hold limit, and `defaultLeaseTtlSeconds`), the simulator's own defaults
for what it leaves out, never the run manifest's; `limits.holdLimit` says whether a run whose hold
limit fired is dropped or counted. The defaults, and what each costs, are in `ATTACHING.md`
("Setting the clock in a trial"). The clock is part of each test run's identity, and the judge
accepts it as part of the declared difference `attached` (decision 406).

**What may differ between runs of one seed.** From 0.10.1, nothing: a seed, with the same build
and the same resolved run specification, gives one run, headless or on the stack, in any process,
to the last entry of its log (decisions 452, 460: seed 4 of the clinical week, warm-up 3 days,
length 7 days, gave one simulation digest under two hash seeds headless, in a third process, and on
a trial's own stack). On 0.10.0 a seed could give a handful of slightly different runs — a few
steps at one instant taken in another order, which followed the process's string-hash seed — with
every measure the same; so 0.10.0's digests of a seed are compared by their measures, not bit for
bit, and a 0.10.0 trial's gate could fail and send its baselines to the stack for no reason.

**Seeds side by side (0.11.0).** By default a trial makes one test run at a time. `lanes` makes that
many at once, each on a stack of its own:

```yaml
stack:
  managed:
    lanes: 2          # default 1
```

- **Each lane has** its own compose project (the first has `project`, the others
  `<project>-lane-2` and so on), its own port (the first has `apiPort`, the others a free one), its
  own broker, record server and engine, and its own folder of bundles (`stack-runs/`, then
  `lanes/<n>/stack-runs/`). The images are built once, before the second lane's stack starts.
- **What is the trial's, not a lane's**: the ledger (each entry says its `lane`), the limits, and
  the stop: a `STOP` file or an interrupt ends the run in hand on every lane. Runs are taken in the
  usual order by whichever lane is free. The gate is made on the first lane's stack only; every
  lane's build is checked. If a lane fails, the others finish the run in hand, no other is made, and
  the trial stops with the reason.
- **The headless baselines** are made that many at once too.
- **Not part of the experiment**: the count is in no run set, declaration or pin, so a record may be
  resumed with another. Never more stacks are started than there are runs left to make.
- **After a crash**, `resume` settles every lane's unfinished run, and takes down a lane's stack that
  the new count does not use (`stacks-up.json` lists those left up).

**What the system must be.** One started for each run and held: `prepare` with `stays: true`,
`ready: {kind: line}`, `alive: {kind: process}`. Each copy reads its own run card, which names its own
lane's API. With more than one lane `check` refuses, naming the field, whatever two runs at once
would share: carried state (`within-trial`); a service that stays up; a `ready` file or URL; an
`alive` URL; a `stop` or `reset` by HTTP; `apiFromSystem`; keys in one place with no `up` hook (keys
made once a trial by `up`, and only read by each run, serve every lane); and a `parallel` in the
declaration below the count. A given stack is one stack, so it has no lanes. What `check` cannot
see is yours to keep apart: a file, a port or a database your system names for itself.

**What it costs.** Memory: **about 2 GB a stack** (1.7 and 2.2 GB measured on two running at once, nearly all of it
the FHIR server), which the container machine must have free beside anything else it runs. Runs on one machine slow each other: a system whose rounds
come close to the hold limit alone can pass it with a neighbour, so read the `hold-limit` and
`ran-degraded` outcomes before adding lanes. Two lanes ask a model twice as much at once; its rate
limit is your system's to respect.

**Limits.** All in `limits:`, none part of a run's identity or the pin:

| Field | Default | What |
|---|---|---|
| `runWallSeconds` | the longer of 6 h and 3 h per simulated day measured (21 h for a week) | One test run's wall-clock limit, from asking the stack to make it until the runner finds it past; past it the run is `wall-limit`. Must be above the hold limit. `ATTACHING.md`, "Setting the clock in a trial" |
| `trialWallSeconds` | 7 days | The whole trial's, over **every session** of the runner: the ledger's `wallSeconds` adds each session's wall time. A trial that has reached it stops at once, before its next test run, on every later `run` or `resume`, until the limit is raised |
| `minimumSeeds` | 3 | Below this many seeds valid on both sides, a comparison is not judged (`incomplete`) |
| `attempts` | 1 | Attempts at one seed and repeat whose outcome is charged; `interrupted` is not charged |
| `holdLimit` | `drop` | What a fired hold limit does to a run |

`wardsim-trial check` and `plan` print the limits in effect, and `plan.json` records them.

**Baselines shared through a store** (0.10.2; decision 461). By default a trial keeps its headless
runs and warm-ups in its own record (`headless-runs/`, `warm-ups/`), so nothing is shared between
trials. Name a store and they are kept there instead:

```yaml
baselines:
  store: ../baselines        # a folder, relative to the specification
```

The runner gives the simulator `<store>/headless-runs` as its runs folder and `<store>/warm-ups`
as its warm-up cache, and the trial's own stack mounts the store's warm-ups. **Reuse stays the
simulator's decision**: a baseline is reused only when its whole identity matches — the build,
the run specification's digest and the seed — and only once it is sealed and completed; the
runner never takes another trial's record on trust. The store is not part of the pin (the
baseline's build and run specification digest are, and say what the baseline was).
`provenance.json` names the store and says, for each baseline seed, whether this trial made it or
reused it (`baseline-sources.json` keeps the first word for each). The gate still runs once a
trial — it checks this stack, not the baseline — and costs one run; if it fails, the baselines run
on the stack as before and none of those is shared. With a store, the record no longer holds
`headless-runs/` or `warm-ups/`: the bundles its indexes name are in the store, so keep the store
as long as the records that name it. Two trials may use one store at the same time: a run is
written under its own run id and reused only once sealed, and a warm-up is written whole and then
moved into place, so the worst case is the same run made twice. The lanes of one trial share it the
same way.

**Warm-ups, kept and reused.** The headless baselines keep each seed's warm-up in the trial's
record (`warm-ups/`), keyed by the simulator's build, the packages by content digest, the manifest
and the seed. The trial's own stack mounts the same folder for its engine, and a test run's clock
is given beside its manifest, not in it, so the key is the same: **a test run on the stack starts
from the warm-up its seed's headless baseline kept**, not a warm-up of its own. A stack of another
build is refused before anything runs (the build check), so it never finds a warm-up it should not
use. (Seen on a stack in 0.10.2: the gate's run of the week trial's seed 4 was made from the
headless baseline's warm-up, which no stack run wrote again; decision 460.)

**Scenarios (0.10.1).** `scenarios: [scenario-1]` judges each comparison on each scenario named
too, beside the flow judgement, with the judge's `scenario` command on the same pair: it writes
`judgements/<pair>.<scenario>.json` (`wardsim.scenario-judgement/1`) and `.md`, and `report.md`
gives a section to each after the flow judgement's. A scenario the judge refuses is recorded as a
refused flow judgement is — the trial ends `refused` — and undoes nothing of the flow judgement.
`wardsim-trial check` asks the judge's `describe` which scenarios it has, and refuses one it does
not list. With no `scenarios:` a trial is as before. What each scenario measures: `JUDGE.md`.

```yaml
scenarios: [scenario-1]   # optional; empty by default. Since 0.12.0 also scenario-2; with part 6's stage C also scenario-5, and with its stage D scenario-4
```

Naming more than one judges the same runs on each: a hospital has no switch for a scenario, and both
go on in it whichever is named. **What they share is given once**, above their sections: staff time by
who asked, the response team's time and the beds held (0.12.0; `JUDGE.md`, *What the scenarios share*).

**An arm told its baseline (0.12.1; decisions 492 to 495).** For a declared **test instrument**, and
nothing else, an arm may be told which baseline run each of its runs is paired with:

```yaml
arms:
  - name: baseline
  - name: hindsight
    tell: [baseline]        # default: nothing
    attached: {label: my-instrument, prepare: …}
comparisons:
  - {baseline: baseline, test: hindsight}
```

Each run card of that arm then carries `baseline.digest`, the simulation digest of the baseline run of
the same seed, as a judgement gives it (`ATTACHING.md`, *A test instrument told its baseline*). It
carries neither the seed nor a path.

- **`check` refuses it** where one baseline run could not be named: nothing is attached to the arm; the
  arm is the test of no comparison; it is the test of comparisons with more than one baseline arm; or
  its baseline arm has something attached.
- **The baseline is always there first.** Every arm with nothing attached is run for every seed before
  any test run is begun, with one lane or several, and again before the test runs of seeds added later.
  If a seed's baseline failed, the told arm's run of that seed is not made; the log and the report say
  why. The seed is left out of the pair, as it would be anyway.
- **The digest is the same when a baseline is reused** from a store: a reused baseline is the kept run
  itself. If the gate fails, the baselines are made on the stack: the digests are then the stack runs',
  on the cards and in the judgement alike, and may not be the store's.
- **It is part of the pin**: a trial resumed with the option changed is refused.
- **It is said wherever a figure of the arm is read**: at the top of `report.md` and under every heading
  of a comparison with the arm; in each judgement of such a pair, flow or scenario, as `reference.told`
  and a note; in the arm's index (`told`); and in the notes of each run's own log.

**The report's instrument line.** An arm whose attachment options carry an `instrument` string
has it printed at the top of `report.md`, as written; an arm without one has no such line (0.10.1:
before, the fixed words "test instrument: harms on purpose" were printed for any arm whose options
mentioned a test instrument anywhere).

The sample, `samples/early-beds/`, is a test instrument that harms on purpose; its short trial is
the first thing to run.

## Appendix: a trial by hand (part 3)

What the runner automates, as it was done before it existed.


A **trial** is how something attached to a run — in time, a multi-agent system — is tested: a
**baseline** set of runs and a **test** set that differ in one declared way, judged against each
other. There is no trial tool: a trial is two run sets, the live stack for the test set, and a
judge command (part 3, §4.4). A trial is never an input to a calibration.

## 1. Choose the configuration

Run on a calibrated configuration, so the hospital behaves like the standard on average before
anything is attached: `content/configurations/<name>.yaml`, named in each run set as
`configuration: {file: <name>}`. Record which; a calibration can go stale
(`wardsim-calibrate check`).

## 2. The baseline set — no services

```yaml
# baseline.yaml (the run set contract, wardsim_contracts.run_set)
name: my-trial-baseline
manifest: hospital-two-weeks-conditions
configuration: {file: community-200-conditions-us-national}
seeds: [11, 12, 13, 14, 15]
length: 14d
warmUp: 28d
parallel: 5
```

```bash
uv run wardsim run set baseline.yaml --index baseline.index.json
```

Nothing is attached unless the run set says so, and every bundle says what was attached.

## 3. The test set — the same, plus one declared difference

```yaml
name: my-trial-test
manifest: hospital-two-weeks-conditions
configuration: {file: community-200-conditions-us-national}
seeds: [11, 12, 13, 14, 15]
length: 14d
warmUp: 28d
attached: [scripted-client]
attachOptions: {role: emergency-nurse, place_kind: treatment-bay, waiting_status: triaged,
                every_minutes: 30}
declaredDifference: {baseline: baseline.index.json, kind: attached,
                     description: what the trial attaches}
```

Everything but the declared difference must be the same: manifest, configuration, overrides,
calendar start, warm-up, length and seeds. `kind` is `attached`, `disruptions`, `overrides`,
`configuration` or `none`.

**On the live stack.** An agent system attaches through the API and the FHIR gateway, so its
test runs are made on the stack (`make compose-up`; create each run from the operator's control
with the same manifest, configuration and seed; attach; start). The no-services path and the
engine host as the live stack drives it give the **same simulation digest** for the same seed
with nothing attached (H62), so a baseline made with no services pairs with a test made live.
Write the test set's index by hand from the bundles (the run set as asked, and for each seed its
bundle), or run the scripted client with `wardsim run set`, as here.

## 4. Judge the pair

```bash
uv run wardsim-judge baseline --baseline baseline.index.json --run test.index.json \
  --out pair.json --markers markers/ --thresholds thresholds.yaml
```

The judge accepts the pair only when the bundles show exactly the declared difference and nothing
else; it refuses different seeds, an undeclared parameter change, a different warm-up or calendar
start, and a declared difference the bundles do not show — each with its reason.

Per measure: the paired difference by seed (test minus baseline), its mean, and a **95% interval
from the paired differences (Student's t)**; "no difference shown" when the interval spans zero.
The report leads with the outcomes, shows every guard beside them — any guard that moved the
wrong way first — and states the number of seeds and the method.

**What five seeds can and cannot show.** With five seeds the interval has four degrees of
freedom (t = 2.776): only a difference several times the seed-to-seed spread is shown. "No
difference shown" is not "shown to be no difference". More seeds narrow the interval as one over
the square root of their number.

## 5. Markers

`--markers <folder>` writes one file per test run, in the form the viewer reads (`EMBEDDING.md`):
a marker at each disruption, at the first request from what is attached, and — for each measure
in `--thresholds` (a YAML of measure name to a running count) — at the first moment the test
run's running count reaches the threshold where the baseline's has not (or the reverse). A marker
says what happened and when; it claims nothing about when an effect began. Open a test run in the
viewer with `?markers=<url of its file>`.

## 6. Against the standard too

Each set can also be judged against the standard (`wardsim-judge standard`), to see where the
hospital stands with and without what is attached.
