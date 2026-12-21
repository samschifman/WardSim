# Judges

A **judge** reads what the simulator produced — run bundles and population samples — and a
reference, and writes a **judgement**. It changes nothing. It gives no single number. The
simulator never judges and never imports a judge; a judge imports `wardsim_contracts` and nothing
else of WardSim's (part 3, rules 1 and 2; `judge/tests/test_walls.py`).

One judge is built here, `wardsim-judge` (`judge/wardsim_judge`). Any program that honours the
contracts below is a judge, and can be used by the calibrator and by a trial in its place.

## What a judge is not

- Not part of the simulator: it reads the bundle after the run, from outside.
- Not an inspector of agents: it measures **outcomes** — what happened to patients, staff,
  places and the record — never what an agent did or how (decision d).
- Not a scorer: it reports each measure against the reference. Which measures are required, how
  they combine into one distance and what disqualifies a candidate belong to whoever reads the
  judgement — the calibrator's specification, a trial's reader.

## The contracts (`shared/wardsim_contracts`)

| Contract | Module | What it says |
|---|---|---|
| Run bundle | `bundle.py` | `identity.json` (build, the effective run specification and its digest, the mechanisms on, the measured window, the simulation digest), `opening.ndjson` (the opening state as log entries), `log.ndjson` (the log). Which fields are execution details |
| Population sample | `population.py` | Patients a population brings, with no hospital: arrivals with their times, bookings by ordinal, each patient's journey, acuity, needs, services, durations and course |
| Standard | `standard.py` | `standard.yaml`: figures about who arrives and what happens, each with a measure specification, figure, band, role, fewest cases and source row |
| Judge description | `judgement.py` | What `describe` prints: name, version, measures digest, commands, and each measure with its specification |
| Scenario judgement | `scenario_judgement.py` | A scenario's measures, judged on one run set or a pair (0.10.1): see *Scenarios* |
| Judgement | `judgement.py` | Who judged, against what, what was judged (by what happened, not by what was asked), and per measure: its unit and which way is the worse, value by seed (and the baseline's, against a baseline), mean, spread, cases, status, figure and band or paired difference and interval. No overall number |

The commands: `describe`; `standard --standard <dir> --out <file> <bundles…>`;
`population --standard <dir> --out <file> <samples…>`;
`baseline --baseline <index> --run <index> --out <file>`;
`scenario --name <scenario> --baseline <index> [--run <index>] --out <file>` (0.10.1). Each exits
non-zero with a message when it cannot. A judge need not support all; `describe` says which.

## Measures

A measure is a **form** — code — and a **definition** — data:

- the forms (`judge/wardsim_judge/measures.py`): a duration between named points (median, mean,
  a quantile, or the share of cases at most or at least a threshold); a share of cases passing a
  point; a rate or a count of a point or of an event the log notes; a time-weighted level of
  places held or of things held open; a share of days on which the latest case ended after a
  time of day; a share of bookings with a status. Over a population sample: rates and shares of
  needs, services, arrival months and hours, and bookings kept.
- the definitions (`judge/measures/*.yaml`): a **measure specification** — the fields a
  standard's figure must match — and a **binding** that names the hospital: which units' cases,
  which kinds of place, and the mechanism the measure depends on. The code names nothing of any
  hospital.

**The opening state.** A measured period begins with patients in beds, steps under way and
intentions open. A judge reads the bundle's opening entries first, then the log. A stay begun
before the window counts toward occupancy from the window's start; a duration counts only cases
that start and stop inside the window unless the definition says `open_at_start:
counted-from-start` or `still_in_care: counted-to-end`; something open at both ends is open.

**Statuses.** `compared`; `too_few` (fewer cases than the figure needs, on the least of the
seeds — a rate, count or level is never too few: none seen is a value); `unavailable` (nothing
to compute from); `inactive` (the configuration does not turn the mechanism on — so a zero that
means "off" is never taken for "none happened"); `not_comparable` (the specification differs,
fields named); `no_figure` (the judge supplies the measure and the standard has none — reported,
never counted for or against).

## Comparability

Two numbers are compared only if they measure the same thing (rule 8). A standard's figure states
its cohort, where the clock starts and stops, the statistic, what is done with patients still in
care and the unit; the judge compares it with one of its measures only when every field matches
(`differing_fields`). A mean is not a median; order-to-report is not examination-to-report; all
ages is not adults. `research/findings/J/J3-comparability.md` is the table for the standards
shipped.

## Why the guards

A calibration or an agent can improve one outcome by harming another. Every standard names
guards beside its outcomes, and a report never shows an outcome without them: the harm and load
part 2.5 puts in the log (dues dropped, calls not made, harm after waiting, intentions not acted
on, facts lost at handover, patients placed outside their service, slots lost, tasks done apart,
messages that interrupt), staff (breaks missed, interruptions), other units (boarding), who
benefits (waits by acuity, as quantiles), devices. A calibration may make a guard a
disqualifier, with a limit.

## Pairs from a trial (part 4, H82)

The trial runner pairs arms with this judge's `baseline` command. What part 4 added:

- **Throughput first** (`CHANGES_NEEDED.md` §19.1). Measures with the role `throughput`
  (operations done, emergency patients seen, admissions to a ward and to critical care,
  departures, each a day) are reported before anything else, with every measure **available on
  one side only** (§19.2), which a pair's judgement now names (`onlyOn`). If any moved, the report
  says the outcomes must be read against it: a system that makes the hospital do less shows as
  shorter waits.
- **The order of a pair's report**: did the hospital do the same work; guards that moved the
  wrong way; the other guards; outcomes; what nothing moved and what could not be compared; how
  much the system differs from itself.
- **Repeats.** A run-set index of form 2 keys a run by seed and repeat. Each seed's repeats are
  averaged before pairing, and the spread within each seed is reported (`withinSeedSpread`): how
  much a system differs from itself, the noise a difference must clear. The runner passes only
  seeds whose every repeat is valid (decision T9).
- **The clock of an attached pair** (decision 406). A test run made with a clock setting carries
  it in its run specification (`clock`); a run with nothing attached never does. Under the
  declared difference `attached`, a pair may differ in `clock` when one of its two runs has
  nothing attached; when both have something attached, their clocks must be the same. Under any
  other declared difference a clock is refused.
- **Runs that carried state** (an index marked `dependent`, decision T11) are not independent:
  their pair gets differences by seed and the mean, and no interval.
- **Two guards fixed.** `dues-dropped-per-day` counts `due_lapsed`, which is what dues write
  (§19.5); the two interruption guards depend on `plugin:response=interrupting`, the only
  response that interrupts, so elsewhere they are `inactive`, not zero (§19.6).

The judge's version is 0.9.0 and its measures' digest changed: no earlier judgement is reused.

## Both sides, units and directions (0.10.1)

Asked by WardLab (request 4). Additive, in `wardsim.judgement/1`; nothing that was there changes
meaning.

- **Whose `bySeed`.** In a judgement against a baseline, `bySeed`, `cases`, `mean`, `spread`,
  `low` and `high` are the **test** side's, as they always were. The baseline's values by seed are
  now beside them, in `baselineBySeed` (each seed's repeats averaged, as on the test side).
  `pairedDifferences` is test minus baseline, by seed.
- **`unit`**: the measure's unit, as `describe` gives it in its specification (`minutes`,
  `days`, `share`, `per_day`, `count`).
- **`worse`**: which way of the measure is the worse — `higher`, `lower` or `neither`. Data, on
  each definition in `judge/measures/*.yaml` and in `describe`: a wait, a delay, or a count of harm
  or of work missed is worse `higher`; a share of things done in time is worse `lower`; a
  throughput, a census, an occupancy, a length of stay, an admission share and every who-arrives
  measure are `neither`. **Where it is not plain, `neither`**: lengths of stay (a shorter stay
  may be a patient sent home too soon), the shares admitted, clinic bookings not attended (the
  patient's doing), and the devices taken out of service (faults and planned maintenance alike).
  The judge states a direction; it sets no target and adds nothing up.
- A pair's report puts under **"Guards that moved the wrong way"** a guard whose difference is
  shown and went the way `worse` names. A judgement written before 0.10.1 has no `worse`: there,
  as before, up is read as worse.

The measures' digest changed with `worse`, so a judgement's `identity` differs from 0.10.0's for
the same runs.

## Scenarios (0.10.1)

Besides its measures of the hospital's flow, a judge may have **scenarios**: a named question
about what the hospital does, with measures of its own and the cases behind them. This judge has
one, `scenario-1` (catching the patient who is getting worse; `SCENARIO_1.md`). `describe` lists
each scenario, the mechanisms a run must have on for it (`clinical`), and its measures with their
units and directions.

```bash
uv run wardsim-judge scenario --name scenario-1 --baseline <index> [--run <index>] \
    --out <file> [--report <file>]
uv run wardsim-judge scenario-1 --baseline <index> [--run <index>] --out <file>   # the same
```

It writes **`wardsim.scenario-judgement/1`** (`shared/wardsim_contracts/scenario_judgement.py`):
`judge`, `scenario` (its name), `reference` (for a pair: the baseline, the declared difference
and the interval's method; none for one run set), `judged`, `identity`, `notes`, and per measure
its `name`, `description`, `unit`, `worse`, whether it is `assumed`, `status` (`measured`,
`compared`, `missing`) and `reason`; `bySeed` (the test side's, or the only side's) and
`baselineBySeed`; `mean` and `baselineMean`; `pairedDifferences` (test minus baseline),
`seedsUsed`, `difference`, `interval` and `shown`; `withinSeedSpread`; `cases`, by side and seed
(`subject`, `at` in simulated seconds, `detail`, and `repeat` where a seed has repeats); and
`differing`, by seed, the cases found only in the baseline and only in the test.

- **A pair is checked as every pair is**: alike but for the declared difference, seed for seed.
- **The interval is the flow judgement's** (Student's t on the paired differences, the same
  code). Runs that carried state from one to the next get the differences and no interval.
- **Repeats of a seed are averaged** within the seed, with their spread, as the flow judgement
  does; before 0.10.1 the command refused them. A seed with repeats on either side lists every
  repeat's cases and has no `differing`.
- **A missing value is never made up.** A median over no cases is `null` on that seed; a seed
  without a value on either side has no paired difference for the measure, and `seedsUsed` says
  how many seeds the difference is over. A measure with none is `missing`, with the reason.
- The output of `scenario-1` before 0.10.1 (a JSON with no contract name) is gone: the command is
  now the short form of `scenario --name scenario-1`.

| Measure | Unit | Worse |
|---|---|---|
| `ward-admissions` | count | neither |
| `serious-episodes` | per 1,000 ward admissions | neither |
| `sign-to-response` | hours, median | higher |
| `unplanned-critical-care` | per 1,000 ward admissions | higher |
| `critical-care-needed` | per 1,000 ward admissions | higher |
| `harm-assumed` (assumed: decision 419) | per 1,000 ward admissions | higher |
| `team-calls` | per 1,000 ward admissions | neither (a cost) |
| `team-calls-needless` | share of calls | higher |
| `team-busy` | hours | neither (a cost) |
| `looks-asked` | count | neither (a cost) |
| `nurse-time-for-requests` | hours | neither (a cost) |

Units and directions are data, in `wardsim_judge/scenarios/scenario-1.yaml` (decision 447).
Nothing attached changes who has a serious episode or how many are admitted, so those are
`neither`; calls, the team's time, looks and the nurses' time for them are what a system spends,
described as costs. The judge states a direction; it sets no target.

## How to write another judge

Write a program that answers the commands with the contracts. The calibrator's tests hold one:
`calibrator/tests/fakes/second_judge.py`, about a hundred lines, sharing no code with
`wardsim_judge`. It:

1. answers `describe` with a `JudgeDescription` listing its measures, each with a
   `MeasureSpec`;
2. answers `standard` by loading the standard (`load_standard`), finding for each figure its own
   measure whose specification matches (`differing_fields` empty), computing it per seed from
   the bundles, and writing a `Judgement` with a status per figure and its measures with no
   figure as `no_figure`;
3. exits non-zero with a message for anything else.

The same calibrator, unchanged, completes a calibration with it
(`calibrator/tests/test_hospital_stage.py`).

## Reproducing a judgement

With a bundle and this page: `uv run wardsim-judge standard --standard standards/us-national
--out j.json <bundle>…`. The judgement is byte-identical for the same bundles, judge and
standard; its `identity` is a digest of what happened in each bundle (its simulation digest and
seed), the judge's name, version and measures digest, and the standard's digest.
