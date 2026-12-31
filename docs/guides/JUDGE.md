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
three: `scenario-1` (catching the patient who is getting worse; `SCENARIO_1.md`) and, since 0.12.0,
`scenario-2` (getting patients home when they are ready; `SCENARIO_2.md`) `scenario-4` (nothing falls through the cracks; `SCENARIO_4.md`) and `scenario-5` (the right bed at the right time; `SCENARIO_5.md`). `describe` lists
each scenario, the mechanisms a run must have on for it (`clinical`; for `scenario-2` also `leaving`; `scenario-4` needs `results`, `scenario-5` `placing`),
and its measures with their units and directions.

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
(`subject`, `at` in simulated seconds, `detail`, `repeat` where a seed has repeats, and since
0.11.0 the story behind it: below); and
`differing`, by seed, the cases found only in the baseline and only in the test.

- **A pair is checked as every pair is**: alike but for the declared difference, seed for seed.
- **The interval is the flow judgement's** (Student's t on the paired differences, the same
  code). Runs that carried state from one to the next get the differences and no interval.
- **Over one seed there is no interval to give**, since one difference has no spread. `difference` and
  `mean` are written, `interval` has `low` and `high` as `null` (a report prints `-inf to inf`), and `shown`
  is `false` whatever the difference. Read `null` as "without limit", not as nought or as missing.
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
`team-busy` adds the time of every nurse who attended, each nurse's hours by themselves, so two at once count twice, and a day can hold more than
24. Whose they are depends on the set-up: two response nurses a shift, or, with part 6's wards, intensive care's six.
Nothing attached changes who has a serious episode or how many are admitted, so those are
`neither`; calls, the team's time, looks and the nurses' time for them are what a system spends,
described as costs. The judge states a direction; it sets no target.

**Scenario 2's measures** (0.12.0; `scenario-2.yaml`, decision 483):

| Measure | Unit | Worse |
|---|---|---|
| `fit-to-gone` | hours, median | higher |
| `fit-days` | bed-days | higher |
| `left-with-signs-out`, `left-with-care-to-do` | share of discharges | higher |
| `came-back` (assumed: decision 482) | per 100 discharges | higher |
| `ward-bed-wait` | hours, median | higher |
| `ward-bed-wait-long` (over 4 hours) | share of requests for a bed | higher |
| `before-noon` | share of discharges | neither (no source shows a benefit) |
| `discharges` | count | neither |
| `staff-time-asked` | hours | neither (a cost) |

It refuses a run of a set-up whose stays do not end when the patient is fit (no `leaving` mechanism).

**Scenario 4's measures** (part 6, stage D; `scenario-4.yaml`, decision 525):

| Measure | Unit | Worse |
|---|---|---|
| `action-wait`: from the first result that showed a trouble to something done for it, those still waiting included | hours, summed | higher |
| `action-wait-typical` | hours, median | higher |
| `never-acted-on` | share of troubles a result showed | higher |
| `critical-wait`; `critical-late` (over 1 hour) | hours, median; share of critical results | higher |
| `flagged-never-seen` | share of flagged results | neither |
| `doctor-told`, `doctor-told-asked`, `reviews-asked` | count | neither |
| `told-needless`, `reviews-needless` | share of those asked for from outside | higher |
| `told-wrong-person`, `lost-at-sign-out` | count | higher |
| `urgent-wait-night` | hours, median | higher |
| `lost-found-again` | share of those lost | neither |

It refuses a run of a set-up whose wards have no blood tests (no `results` mechanism). It reads which results showed a trouble from the log, which the record does not say. How likely
a doctor is to act on a result is assumed, so the waits are this hospital's and not a real one's.

**Scenario 5's measures** (part 6, stage C; `scenario-5.yaml`, decision 511):

| Measure | Unit | Worse |
|---|---|---|
| `bed-wait`: every hour anyone waited for a bed, by every way, those still waiting included | hours, summed | higher |
| `bed-wait-long` (over 4 hours) | share of requests for a bed | higher |
| `wait-emergency-to-ward`, `wait-recovery-to-ward`, `wait-home-to-ward`, `wait-into-critical-care`, `wait-out-of-critical-care`: its part by each way | hours, summed | higher |
| `wrong-ward-days` | bed-days | neither (the studies of stay disagree) |
| `placed-on-wrong-ward` | share of ward beds found | neither |
| `moves` | per 100 stays | higher |
| `facts-lost-at-moves` | count | higher |
| `usable-bed-idle`: a bed that could be used stood while someone whose service it is waited | bed-hours | higher |
| `kept-bed-hours` | bed-hours | neither |
| `kept-unused`: kept, and not come to | count | higher |

It refuses a run of a set-up with no placement office for every bed (no `placing` mechanism). No operation is called off for
want of a bed in this hospital, so nothing measures it (decision 504).

**What the scenarios share** (0.12.0; decision 484). Every scenario judgement has `shared`, measures in
the same form as `measures`: `nurse-time-asked`, `doctor-time-asked` and `other-time-asked` (hours of
their work an attached system asked for, whatever it was for, being told of a patient by its asking among it), `team-time` and `team-time-asked` (the
response team's), `ward-beds-held` and `critical-care-beds-held` (bed-days). They are the same whichever
scenario is judged, because one nurse's hour is spent once; a trial's report gives them once, above
the scenarios. None has a worse direction: they are costs, described. `shared` is empty in a judgement
made before 0.12.0.

Part 6, stage C adds six (decision 511): `coordinator-time`, `porter-time`, `cleaner-time`, and each with `-asked`, the part an
attached system asked for or set off. The porter who takes a patient on a move an agent asked for, and the cleaner of the bed they
left, are that agent's. `porter-time` holds the walks from unit to unit too, one way. `other-time-asked` holds these too, so do not add them to it. A judgement made before has none of the six.

### What a scenario's cases say (0.11.0)

`ward-bed-wait` has a case for each wait its median is of (from 0.13.1); with a placement office the same patients are in scenario 5's `wait-emergency-to-ward`.

**Cases read the truth. They are for whoever ran the experiment, never for an attached system to
read during a run**: they say when a patient's hidden state changed, which nobody in the hospital
knew. A judgement is written after the runs end, from outside. **One exception**: a declared test
instrument, in an arm the trial tells its baseline (`tell: [baseline]`; `TRIALS.md`, *An arm told its
baseline*), may act on an earlier judgement's baseline cases. Its figures are marked, and are shown only
as a reference, never as a system's result.

**A side that was told** (0.12.1). `reference.told`, in either judgement of a pair, says which side was
told what: `{"test": ["baseline"]}`. The judge reads it from that side's run-set index, adds a note in
words, and takes it into the judgement's `identity`. Every measure is computed as for any other pair.
Where neither side was told, the field is not written and the identity is as before.

Besides `subject`, `at`, `detail` and `repeat`, each case has:

| Field | What it says |
|---|---|
| `troubleBegan` | When the trouble behind the case began **in the truth**, and what (`kind`). None: none had begun. **An act that is a case with no `troubleBegan` was needless** by the judge's rule, whether a call (`team-calls-needless` lists those) or a look |
| `recordHeld` | What the record held from then on that pointed to it: the first of each sort, oldest first, so the first entry is the first pointer. `at` is when the record held it, `reference` the resource. In scenario 1: `score-rose` (a score above the last one before the trouble), `score-at-sign` (a score of 5 or more), `concern` (a nurse's note), `glucose-low`. Empty: nothing did |
| `acts` | What was asked for the patient from then until it ended (or was still under way as it began), oldest first: a team call, a review by the ward's own doctors, a look. Each has `at` (when asked), `kind` (the service), `askedBy`, `ready`, `started`, `finished` (none while any of its work is still to do, begun or not), `takers`, `outcome` |
| `askedBy` | `kind` `hospital`, or `attached` with the `identity` that wrote the request in the record |
| `meanwhile` | On an act that waited: what its takers worked on between it being ready and being begun, each with who had asked for that. **Not a claim that one caused the other's wait**: a taker may have been off shift, on a break, or not yet aware |
| `ended` | How it ended, and when: in scenario 1 `turned-back` (an attendance ended the episode), `critical-care`, `left` (the hospital), or `open` when the period ended first; for a case that is itself an act, `done`, `not-done` or `open`. In scenario 2 a case is a patient fit to go: `troubleBegan` is when they became fit, `recordHeld` when a doctor said so and the order, `acts` what stood in the way. In scenario 5 a case is a wait for a bed: next table |

**Every `at`, in a case and in a moment, is in simulated seconds from the start of the run's warm-up**, as the log counts them, and not from the start of the
measured period. Take away the `measuredFrom` of the bundle's identity (1,209,600 for fourteen days) for the time since measuring began.

A wait for a bed (scenario 5; the references from 0.13.1):

| Field | In `bed-wait`, its five parts and `bed-wait-long` | In `usable-bed-idle` |
|---|---|---|
| `at`, `detail` | When the wait began, how long, by which way | When, in the wait, a bed that would do first stood ready; for how long one did, and which |
| `troubleBegan` | `bed-wanted`; `reference` the unit they waited in, none at home | The same |
| `recordHeld` | `bed-asked`; `bed-left`, when a patient last left the bed they were given, `reference` that bed | `bed-ready`: the first three such beds, when each became ready |
| `ended` | `bed-found`, `reference` the bed; or `open` | The same |

There is no `bed-left` where nobody has left that bed since the measured period began (one case in six of a demonstration week), and a bed that was ready before it began has the
beginning as its `at`.

The hours in the cases of `usable-bed-idle` add up to more than the measure: one bed two people waited for is in both cases and counted once. In scenario 2 `ward-bed-wait` has a case for
each wait its median is of (0.13.1), and an older judgement has none.

<!-- example: scenario-case -->
```json
{
  "subject": "p/1",
  "at": 3600.0,
  "detail": "breathing-fails",
  "troubleBegan": {
    "at": 3600.0,
    "kind": "breathing-fails",
    "what": "serious episode 'breathing-fails' began"
  },
  "recordHeld": [
    {
      "at": 7200.0,
      "kind": "score-rose",
      "what": "score 3, up from 1",
      "reference": "Observation/score-2"
    },
    {
      "at": 10800.0,
      "kind": "score-at-sign",
      "what": "score 5",
      "reference": "Observation/score-3"
    }
  ],
  "acts": [
    {
      "at": 11160.0,
      "kind": "rapid-response",
      "what": "the response team called",
      "askedBy": {
        "kind": "attached",
        "identity": "sys:watcher"
      },
      "request": "request/p/1/1",
      "ready": 11160.0,
      "started": 12600.0,
      "finished": 14400.0,
      "takers": [
        "team/nurse-1"
      ],
      "meanwhile": [
        {
          "what": "attend",
          "subject": "p/2",
          "started": 10800.0,
          "finished": 12600.0,
          "askedBy": {
            "kind": "attached",
            "identity": "sys:watcher"
          }
        }
      ],
      "outcome": "ended 'breathing-fails'"
    }
  ],
  "ended": {
    "at": 14400.0,
    "kind": "turned-back",
    "what": "'breathing-fails' ended by an attendance"
  }
}
```

What to know before using them:

- **`recordHeld` is seen looking back.** Readings vary by themselves, so a score that rose after an
  episode began need not have risen because of it, and `score-rose` is easily met: a patient
  with nothing serious can show one too. It says when there was something to see, not that it was
  enough to act on.
- **An episode that passes by itself is not in the log**: its case ends when the patient leaves, or
  `open`.
- **What staff ask for of their own accord is the hospital's**, even after a look an attached
  system asked for: a call that follows a score that look found is `hospital`.
- `request`, a case id and a step id are not the same in another arm of the seed. Match on
  `subject` (`SCENARIO_1.md`, *What is the same for a patient in every arm*). The patient's id in
  the record is `subject` with `/` written `-`.
- A move to intensive care can be admitted long after it was needed, and in 0.10.x and 0.11.0
  even after the ward has sent the patient home (`CHANGES_NEEDED.md` §35.1): such a case ends
  `left`, and its `detail` still says when it was admitted.

**To add a scenario**: one module in `wardsim_judge/scenarios/` with its data file beside it, as
`scenario_1.py` and `scenario-1.yaml` are. It supplies `load_scenario`, `measure_bundle`,
`DESCRIPTIONS` and `ASSUMED` (`ScenarioModule`); nothing else names it. `wardsim_judge/casework.py`
answers who asked for what and what a taker was doing, for any scenario.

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
