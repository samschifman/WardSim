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
> [`docs/full-hospital/ARCHITECTURE.md`](docs/full-hospital/ARCHITECTURE.md).

![Status: Experimental](https://img.shields.io/badge/status-experimental-orange)
![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)

> **Status:** Experimental / pre-1.0, and mid-rebuild. The v0.5 operating-room simulator was
> retired in December 2026 and is preserved at the tag `v0.5.0`. The content today is one
> emergency department; every other service of the hospital is a stand-in. See
> [`docs/full-hospital/PROGRESS.md`](docs/full-hospital/PROGRESS.md) for what is built.

## Documentation

| Doc | What it covers |
|---|---|
| [docs/full-hospital/ARCHITECTURE.md](docs/full-hospital/ARCHITECTURE.md) | The design: kernel, world, plug-ins, content packages, record, faces. |
| [docs/full-hospital/DEVELOPMENT_PLAN.md](docs/full-hospital/DEVELOPMENT_PLAN.md) | The phased plan, H0–H26, with acceptance criteria. |
| [docs/full-hospital/PROGRESS.md](docs/full-hospital/PROGRESS.md) | What each phase built, and what it did not. |
| [docs/full-hospital/DECISIONS.md](docs/full-hospital/DECISIONS.md), [ASSUMPTIONS.md](docs/full-hospital/ASSUMPTIONS.md) | Decisions taken, and assumptions made while building. |
| [content/README.md](content/README.md) | The content packages: hospitals, populations, behaviours, run manifests. |
| [docs/fhir-ig/](docs/fhir-ig/README.md) | **For agent builders:** the agent guide, every variation from standard FHIR, the event stream, the API reference, and the FHIR profiles. |
| [docs/DOMAIN.md](docs/DOMAIN.md) | Hospital operations grounding — read before authoring content. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to build, test, and contribute (incl. the SPDX header convention). |

Documents under `docs/` that describe v0.5 carry a banner saying so.

## Repository layout

```
engine/                     # the simulator's libraries: kernel, plug-ins, content, world, record
services/sim-engine/        # the engine service: hosts a run, answers over NATS; the `wardsim` CLI
services/api/               # FastAPI: operator controls, FHIR gateway, event stream, observer face
shared/wardsim_contracts/   # run lifecycle and the CloudEvents envelope
shared/wardsim_fhir/        # FHIR client + terminology helper
content/                    # content packages and run manifests — what a particular hospital is
ui/                         # React + Vite operator UI
deploy/                     # compose (Podman/Docker) + Helm chart
docs/                       # the documents above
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

Wait ~30 seconds for HAPI FHIR to initialise, then:

- **UI** → [http://localhost:8088](http://localhost:8088)
- **API** → [http://localhost:8000/docs](http://localhost:8000/docs)
- **FHIR** → [http://localhost:8080/fhir/metadata](http://localhost:8080/fhir/metadata)

### Running a run

Choose a run manifest in the UI and press **Create run**, then **Start** — or via the API:

```bash
curl -X POST http://localhost:8000/api/sim/runs -H 'Content-Type: application/json' -d '{"manifest": "ed-two-weeks"}'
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

### Stopping

```bash
make compose-down     # stop the stack
make compose-reset    # stop, destroy volumes, and restart clean
```

For Helm/OpenShift deployment, see [`deploy/README.md`](deploy/README.md).

## License

Apache-2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE). Every source file carries an
`SPDX-License-Identifier: Apache-2.0` header (enforced in CI).
