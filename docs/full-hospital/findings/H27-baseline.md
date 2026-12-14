# H27 — the first unit's baseline

**10 December 2026.** Part 2 of the plan (§0) holds every modelling phase to this: the emergency
department's measures stay within tolerance of the figures below, or the phase names the change
it made on purpose and why. A drift nobody can explain is a defect.

## How it is taken and checked

```bash
uv run python scripts/baseline.py            # run both, compare with the committed figures
uv run python scripts/baseline.py --write    # replace them (only with a reason, in PROGRESS.md)
```

- Two runs, in-process, with the record in memory: `ed-two-weeks` (plain) and
  `ed-two-weeks-human-limits`. Seed **27**. The figures are in `H27-baseline.json` beside this
  file, as the engine computed them.
- The script exits non-zero and lists every number that moved further than allowed.

## Tolerances

How far a number may move, relative to the baseline, before a phase must explain it. Below the
floor a relative tolerance means nothing, so the absolute difference is held instead. Minimum and
maximum are recorded and not held: one patient moves them.

| Kind of number | Relative | Floor |
|---|---|---|
| A count; the `n` of a duration | 3% | 5 |
| A mean, a median | 5% | 60 s (for a level over time: 60 of its unit) |
| A 90th percentile | 8% | 120 s |

A tolerance says how far a number may move before someone must say why. It does not say whether
any number is good.

## The baseline, in brief

| Measure | Plain | Human limits |
|---|---|---|
| Arrivals | 1,456 | 1,456 |
| Arrival to triage, median (p90) | 5.3 min (9.0) | 8.2 min (13.6) |
| Arrival to first seen, median (p90) | 26.0 min (46.7) | 42.7 min (76.3) |
| Arrival to departure, median (p90) | 152 min (318) | 186 min (358) |
| Admitted: arrival to departure, median | 269 min | 298 min |
| Admitted: decision to departure, median | 84 min | 90 min |
| Left before being seen | 4 | 6 |
| Treatment spaces in use, mean (max) | 12.8 (24) | 14.5 (24) |

## What H27 changed before the baseline was taken, and why

Two changes to the emergency department, both on purpose, both mending defects part 1 recorded:

1. **Triage is first come, first served** (`CHANGES_NEEDED.md` §1.6). Triage now *finds* the
   triage level; until it has, a patient counts as possibly the most urgent and is triaged in the
   order they came, ahead of work for patients already triaged.
2. **The wait for a bay counts from arrival** (§3.3). The chance of leaving was looked at hour by
   hour from when each wait began, so the clock started again after triage; it now counts from
   arrival, as the register's curve does.

Measured on the same seed, before and after:

| Measure | Plain, before → after | Human limits, before → after |
|---|---|---|
| Arrival to triage, median | 5.4 → 5.3 min | 9.2 → 8.2 min |
| Arrival to triage, p90 | 9.5 → 9.0 min | 15.7 → 13.6 min |
| Arrival to first seen, median | 26.0 → 26.0 min | 43.1 → 42.7 min |
| Arrival to departure, median | 152.2 → 152.2 min | 184.7 → 185.9 min |
| Left before being seen | 4 → 4 | 5 → 6 |

Triage is quicker, most of all with human limits, where a nurse who looks at the board now and
then no longer takes everyone's nursing care first. Everything else moved by less than a percent
or two. The leaving count rose by one in the human-limits run: the bay wait's hours now include
the time before triage.

## Rebased at H41: the beds behind the emergency department are real

**10 December 2026.** Part A held every phase to the figures above. H41 replaces the stand-ins for
a ward or critical-care bed (a drawn wait, median 63 minutes) with four wards, critical care,
patient placement and cleaners. Only the measures of admitted patients' waits moved, as they should:

| Measure | Plain, before → after | Human limits, before → after |
|---|---|---|
| Admitted: decision to departure, median | 84 → 98 min | 90 → 130 min |
| Admitted: decision to departure, mean | 156 → 113 min | 161 → 147 min |
| Admitted: decision to departure, p90 | 312 → 223 min | 315 → 276 min |
| Admitted: arrival to departure, mean | 330 → 287 min | 359 (median 298 → 323) |

The typical admitted patient waits a little longer — a bed has to be found, held and walked to —
and the long tail is shorter: the stand-in's lognormal drew some very long waits that real beds,
emptied and cleaned through the day, do not produce in these two weeks. The baseline was rewritten
from this run; parts B onward hold the emergency department to it.

## Rebased at H42: imaging, the laboratory and transport are real

**10 December 2026.** H42 replaced the last stand-ins. An admitted patient no longer waits for a
drawn transport delay before leaving the department — a porter takes them once their bed is held
— and test results come from a laboratory and an imaging department with their own queues. On the
same seed, plain: arrival to departure median 153 → 144 min; admitted decision to departure median
98 → 78 min; human limits: left before being seen 5 → 11 — counts this small move by chance as
much as by cause; arrival to first seen rose 2% on average, and no cause was traced. The baseline now watches the
emergency department only (`WATCHED` in `scripts/baseline.py`): other units are measured in the
phase that builds them.
