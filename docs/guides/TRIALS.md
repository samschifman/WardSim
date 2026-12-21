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
file there, or an interrupt, ends the trial after the run in hand is stopped cleanly.

What the runner does, in order:

1. **Baselines**, with nothing attached, headless and reused by identity (warm-ups kept).
2. **The stack**: its own (four services under a `wardsim-trial…` project, only the API
   published, credentials required) or a given one declared dedicated to trials.
3. **Reconciliation** of anything the ledger shows unfinished; a run on the stack that is not the
   trial's is never touched.
4. **The gate** (decision T15): one run with nothing attached on the stack must be the headless
   baseline's run. If not, every baseline runs on the stack.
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

**Warm-ups, kept and reused.** The headless baselines keep each seed's warm-up in the trial's
record (`warm-ups/`), keyed by the simulator's build, the packages by content digest, the manifest
and the seed. The trial's own stack mounts the same folder for its engine, and a test run's clock
is given beside its manifest, not in it, so the key is the same: **a test run on the stack starts
from the warm-up its seed's headless baseline kept**, not a warm-up of its own. A stack of another
build is refused before anything runs (the build check), so it never finds a warm-up it should not
use. (0.10.1: read from the code, not seen on a stack run.)

**Scenarios (0.10.1).** `scenarios: [scenario-1]` judges each comparison on each scenario named
too, beside the flow judgement, with the judge's `scenario` command on the same pair: it writes
`judgements/<pair>.<scenario>.json` (`wardsim.scenario-judgement/1`) and `.md`, and `report.md`
gives a section to each after the flow judgement's. A scenario the judge refuses is recorded as a
refused flow judgement is — the trial ends `refused` — and undoes nothing of the flow judgement.
`wardsim-trial check` asks the judge's `describe` which scenarios it has, and refuses one it does
not list. With no `scenarios:` a trial is as before. What each scenario measures: `JUDGE.md`.

```yaml
scenarios: [scenario-1]   # optional; empty by default
```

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
