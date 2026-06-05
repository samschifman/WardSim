<!-- SPDX-License-Identifier: Apache-2.0 -->
# WardSim

A FHIR-backed **hospital / operating-room simulator** for proving out multi-agent systems.
WardSim plays the role of the hospital and its participants so that external agents can **read**
records, **subscribe** to live updates, and **act** on the simulated world — initially around
**Operating Room (OR) management**.

> **WardSim contains no agents and no AI.** It is the world the agents act upon. It exposes a
> clean agent-facing API (REST + SSE + MCP), a FHIR EHR, a controllable simulation clock, and a
> demo UI. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

![Status: Experimental](https://img.shields.io/badge/status-experimental-orange)
![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)

> **Status:** Experimental / pre-1.0. The API surface, scenario format, and data model are all
> subject to breaking changes. See [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) for
> the current phase of development.

## Documentation

| Doc | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design, components, contracts, tech stack, ports, payloads. |
| [docs/DEVELOPMENT_PLAN.md](docs/DEVELOPMENT_PLAN.md) | Phased build plan with acceptance criteria. |
| [docs/FHIR.md](docs/FHIR.md) | Authoritative FHIR reference — coding, terminology server, seeding, validation. |
| [docs/DOMAIN.md](docs/DOMAIN.md) | Hospital & OR operations grounding — read before authoring scenarios. |
| [docs/AGENT_INTEGRATION.md](docs/AGENT_INTEGRATION.md) | How to integrate an external agent with WardSim. |
| [docs/SCENARIO_AUTHORING.md](docs/SCENARIO_AUTHORING.md) | How to author a new scenario pack. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to build, test, and contribute (incl. the SPDX header convention). |

## Repository layout

```
shared/wardsim_contracts/   # event/command/run-state schemas (pydantic v2, JSON Schema export)
shared/wardsim_fhir/        # shared FHIR client + terminology helper
services/sim-engine/        # Python + SimPy simulation engine (clock, scenario playback, NATS)
services/api/               # FastAPI REST + SSE + MCP API gateway
ui/                         # React + Vite demo UI
scenarios/                  # pluggable scenario packs (knee_replacement, emergency_addon)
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

### Running a scenario

Select a scenario in the UI, or via the API:

```bash
# Load a scenario
curl -X POST http://localhost:8000/api/sim/control/scenario \
  -H 'Content-Type: application/json' \
  -d '{"scenarioId": "knee_replacement"}'

# Start the simulation
curl -X POST http://localhost:8000/api/sim/control/start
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
