# Content

Everything that says what a particular hospital is. None of it is engine code, and the engine
names nothing found here (design rule 9). See `docs/ARCHITECTURE.md` §7.2 and
`docs/history/plans/DEVELOPMENT_PLAN_PART1.md` §5.

| Directory | Holds |
|---|---|
| `vocabulary/` | The shared vocabularies — services, patient needs, roles and named points — owned by no package |
| `hospitals/<id>/` | Hospital packages: what the building is and what it has |
| `populations/<id>/` | Population packages: who comes through the door and what they need |
| `behaviours/<id>/` | Behaviour packages: how the staff work and document |
| `disruptions/` | Disruption scripts: timed changes within one run |
| `runs/` | Run manifests: one of each package, a length and a start date |
| `tests/` | Tests of the content itself |

## What is here

| Package | What it is |
|---|---|
| [`hospitals/community-200`](hospitals/community-200/README.md) | A 200-bed community hospital, every service modelled; with two variants, `-fast-track` and `-stand-ins` |
| [`hospitals/community-200-fast-track`](hospitals/community-200-fast-track/README.md) | The same hospital with emergency work divided differently; an extension of the first |
| [`populations/community-adults`](populations/community-adults/README.md) | Adult emergency arrivals: seven researched conditions and everyone else by triage level |
| [`behaviours/plain`](behaviours/plain/README.md) | Every staff-facing plug-in at its simplest |
| [`behaviours/human-limits`](behaviours/human-limits/README.md) | Staff who notice work now and then, are interrupted, and answer after a variable time |
| [`behaviours/stale-record`](behaviours/stale-record/README.md) | `human-limits`, and a record that is sometimes behind the world |

| `hospitals/community-200-wards`, `populations/community-adults-wards` (and `-demonstration`), `behaviours/clinical-wards` | Part 6's wards, extending the clinical packages (0.12.0): `docs/guides/SCENARIO_1.md` and `SCENARIO_2.md`. Not clinically reviewed |

| Run manifest | What it runs |
|---|---|
| `runs/hospital-week-wards.yaml`, `runs/hospital-week-wards-demonstration.yaml` | A settled week of part 6's wards, calibrated and sicker |
| `runs/ed-two-weeks.yaml` | Two simulated weeks of `community-200`, no agents |
| `runs/ed-two-weeks-fast-track.yaml` | The same population against `community-200-fast-track` |
| `runs/ed-two-weeks-human-limits.yaml` | The same two weeks with the `human-limits` behaviour |
| `runs/ed-two-weeks-stale-record.yaml` | The same two weeks with human limits and a lagging record |
| `runs/ed-four-weeks-human-limits.yaml` | Four weeks from empty with human limits; the run `scripts/soak.py` uses |
| `runs/community-200-warm-up.yaml` | The warm-up: two weeks from an empty hospital, seed stated |
| `runs/ed-four-weeks.yaml` | Four weeks starting already busy, from the warm-up's snapshot |

## Working with content

```bash
uv run wardsim content list
```

```bash
uv run wardsim content check community-200 community-adults plain
```

```bash
uv run wardsim content check-run ed-two-weeks
```

```bash
uv run wardsim content verify-codes
```

To start a run in a hospital that is already busy, make the warm-up snapshot once:

```bash
uv run wardsim run warmup community-200-warm-up
```

Each package is a directory with its own manifest. The directory is the package; its content hash
is its identity. Every number traces to a row of
`docs/research/parameter-register.csv`, and each package's README says which.
