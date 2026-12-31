<!-- SPDX-License-Identifier: Apache-2.0 -->
# WardSim

A FHIR-backed **hospital simulator** for proving out multi-agent systems. WardSim plays the role
of the hospital and the people in it so that external agents can **read** the record,
**subscribe** to live updates, and **act** on the simulated world.

> **WardSim contains no agents and no AI, and it does not judge.** It is the world agents act
> upon. Agents read and write a FHIR record through a gateway, follow a CloudEvents stream, and
> talk to simulated staff. An operator controls the clock and the run. What a hospital *is* —
> its units, its patients, how its staff behave — is content, in [`content/`](content/README.md);
> the engine names no kind of unit. See
> [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

![Status: Experimental](https://img.shields.io/badge/status-experimental-orange)
![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)

> **Status:** Experimental / pre-1.0 — version 0.14.0, 31 December 2026. The
> reference hospital models every unit: an emergency department, five wards, intensive care, bed
> placement, environmental services, imaging, the laboratory, porters, an operating suite and an
> outpatient clinic. A **viewer** replays any run, or watches one live, from the run's own record
> of itself. Outside the simulator, a **trial runner** (`wardsim-trial`) puts an agent system
> against a baseline and reports what changed (`docs/guides/ATTACHING.md`). Since 0.10.0 a
> patient's clinical state can change: vital signs and NEWS2 in the record, the hospital's own
> calls, and a set-up for catching the patient who is getting worse (`docs/guides/SCENARIO_1.md`;
> **not clinically reviewed**). 0.10.1 answers WardLab's requests (gateway addresses, events by
> ward, a look's Task, a scenario judged in a named contract, one digest per seed) and gives the
> viewer one frame, a restyled Record and a patient's story; 0.10.2 answers WardLab's week-trial
> requests (a run's wall-clock limit scaled to its length, how far a run got, a stopped trial's
> report, baselines shared through a store). 0.11.0 has a scenario's judgement tell the story of
> each case, makes a trial's seeds side by side, and adds two set-ups that hold level for the
> measured week; 0.11.1 changes tests only (the nightly's slow tier). 0.12.0 has richer wards and
> a second scenario, getting home once fit (`docs/guides/SCENARIO_2.md`), and corrects the older
> clinical set-ups, whose runs change; 0.12.1 lets a trial tell a test instrument which baseline
> run it is paired with, and changes no run. 0.13.0 has one office find every bed and a third
> scenario, the right bed at the right time (`docs/guides/SCENARIO_5.md`), in new set-ups; no
> older set-up's runs change; 0.13.1 corrects a hold on a bed that has gone to someone else and says
> more of beds in the record, in those set-ups only. 0.14.0 has blood tests on the
> wards and a fourth scenario, nothing falls through the cracks (`docs/guides/SCENARIO_4.md`), in
> new set-ups; no older set-up's runs change. The v0.5
> operating-room simulator is preserved at the tag `v0.5.0`. See
> [`docs/README.md`](docs/README.md) for the documentation.

## Documentation

[`docs/README.md`](docs/README.md) is the index: every document, one line each. The ones to start
with:

| Doc | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The design: kernel, world, plug-ins, content packages, record, faces, and the outsiders. |
| [docs/fhir-ig/](docs/fhir-ig/README.md) | **For agent builders:** the agent guide, every variation from standard FHIR, the event stream, the API reference, and the FHIR profiles. |
| [docs/guides/ATTACHING.md](docs/guides/ATTACHING.md), [TRIALS.md](docs/guides/TRIALS.md) | Attaching an agent system to WardSim's runs, and trying it against a baseline. |
| [docs/guides/JUDGE.md](docs/guides/JUDGE.md), [CALIBRATOR.md](docs/guides/CALIBRATOR.md) | Judging runs against a standard or a baseline; calibrating a configuration to a standard. |
| [docs/VIEWER_DESIGN.md](docs/VIEWER_DESIGN.md), [EMBEDDING.md](docs/guides/EMBEDDING.md) | The viewer, as designed and as built; embedding it in another system's page. |
| [docs/DOMAIN.md](docs/DOMAIN.md) | Hospital operations grounding — read before authoring content. |
| [content/README.md](content/README.md), [standards/README.md](standards/README.md) | The content packages; the standards — published figures a hospital is compared with. |
| [docs/DECISIONS.md](docs/DECISIONS.md), [CHANGES_NEEDED.md](docs/CHANGES_NEEDED.md) | Decisions taken; changes found to be needed. |
| [docs/history/](docs/README.md#history) | The plans for parts 1 to 4, their reviews, and the record of what each phase built. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to build, test, and contribute (incl. the SPDX header convention). |

The v0.5 documents were deleted from the tree; they are at the tag `v0.5.0`.

## Repository layout

```
engine/                     # the simulator's libraries: kernel, plug-ins, content, world, record
services/sim-engine/        # the engine service: hosts a run, answers over NATS; the `wardsim` CLI
services/api/               # FastAPI: operator controls, FHIR gateway, event stream, observer face
shared/wardsim_contracts/   # run lifecycle and the CloudEvents envelope
shared/wardsim_fhir/        # FHIR client + terminology helper
content/                    # content packages and run manifests — what a particular hospital is
judge/                      # a judge (outside the simulator): measures, standards, baselines
calibrator/                 # the calibrator (outside the simulator) and its calibrations' records
standards/                  # published figures, as data: who arrives and what happens
trial/                      # the trial runner (outside the simulator): an agent system against a baseline
samples/                    # an example attached system
ui/                         # React + Vite: the viewer (ui/src/viewer) and the record as agents read it
deploy/                     # compose (Podman/Docker) + Helm chart
docs/                       # the documentation; docs/README.md is the index
```

## Quickstart

### Prerequisites

- Python 3.12 + [uv](https://docs.astral.sh/uv/)
- Node 20 + [pnpm](https://pnpm.io/)
- GNU Make
- [Podman](https://podman.io/) or [Docker](https://www.docker.com/) for the containerised stack

### Development

```bash
make install          # uv sync (Python) + pnpm install (UI)
make ci               # lint + typecheck + test + license check
```

See `make help` for all targets and the [Makefile](Makefile) for exact commands.

### Running the full stack

```bash
make compose-build    # build container images
make compose-up       # start the six-service stack (postgres, hapi-fhir, nats, sim-engine, api, ui)
```

To put one rebuilt service in place without touching the others or their volumes — the UI, say —
build it and recreate only it: `podman compose up -d` alone may keep the old container.

```bash
podman compose -f deploy/compose/compose.yaml build wardsim-ui
```

```bash
podman compose -f deploy/compose/compose.yaml up -d --no-deps --force-recreate wardsim-ui
```

The page itself (`index.html`) is served `no-cache`, so a browser asks for it again and finds the
new bundle without a forced reload.

Wait ~30 seconds for HAPI FHIR to initialise, then:

- **Viewer** → [http://localhost:8088](http://localhost:8088) — the runs to watch, the operator's controls, and the Record (`/ehr`): what the record server holds, as agents read it
- **API** → [http://localhost:8000/docs](http://localhost:8000/docs)
- **FHIR** → [http://localhost:8080/fhir/metadata](http://localhost:8080/fhir/metadata)

### Running a run

In the viewer, choose a run manifest and press **Create and start**: it opens the run live, to
watch, pause, scrub back and resume. A finished run opens from the list. Or via the API:

```bash
curl -X POST http://localhost:8000/api/sim/runs -H 'Content-Type: application/json' -d '{"manifest": "hospital-two-weeks-plain"}'
```

```bash
curl -X POST http://localhost:8000/api/sim/start
```

Without the stack, the command line runs content directly:

```bash
uv run wardsim content check community-200 community-adults plain
```

```bash
uv run wardsim run warmup community-200-warm-up
```

```bash
uv run wardsim run index working/runs/<run id>   # build a bundle's view index again
```

### Stopping

```bash
make compose-down     # stop the stack
make compose-reset    # stop, destroy volumes, and restart clean
```

For Helm/OpenShift deployment, see [`deploy/README.md`](deploy/README.md).

## License

Apache-2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE). Every source file carries an
`SPDX-License-Identifier: Apache-2.0` header (enforced in CI).
