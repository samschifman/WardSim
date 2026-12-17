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
| Judgement | `judgement.py` | Who judged, against what, what was judged (by what happened, not by what was asked), and per measure: value by seed, mean, spread, cases, status, figure and band or paired difference and interval. No overall number |

The commands: `describe`; `standard --standard <dir> --out <file> <bundles…>`;
`population --standard <dir> --out <file> <samples…>`;
`baseline --baseline <index> --run <index> --out <file>`. Each exits non-zero with a message when
it cannot. A judge need not support all; `describe` says which.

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
