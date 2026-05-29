<!-- SPDX-License-Identifier: Apache-2.0 -->
# WardSim

A FHIR-backed **hospital / operating-room simulator** for proving out multi-agent systems.
WardSim plays the role of the hospital and its participants so that external agents can **read**
records, **subscribe** to live updates, and **act** on the simulated world — initially around
**Operating Room (OR) management**.

> **WardSim contains no agents and no AI.** It is the world the agents act upon. It exposes a
> clean agent-facing API (REST + SSE + MCP), a FHIR EHR, a controllable simulation clock, and a
> demo UI. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Status

**Phase 0 — Foundation & Contracts** (monorepo skeleton, shared contracts, tooling, CI). The
build is staged; see the [development plan](docs/DEVELOPMENT_PLAN.md). Subsequent phases add the
EHR, simulation engine, message bus, API, UI, and deployment.

## Documentation

| Doc | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design, components, contracts, tech stack, ports, payloads. |
| [docs/DEVELOPMENT_PLAN.md](docs/DEVELOPMENT_PLAN.md) | Phased build plan with acceptance criteria. |
| [docs/FHIR.md](docs/FHIR.md) | Authoritative FHIR reference — coding, terminology server, seeding, validation. |
| [docs/DOMAIN.md](docs/DOMAIN.md) | Hospital & OR operations grounding — read before authoring scenarios. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to build, test, and contribute (incl. the SPDX header convention). |

## Repository layout

```
shared/wardsim_contracts/   # event/command/run-state schemas (this phase's core deliverable)
shared/wardsim_fhir/        # shared FHIR client + terminology helper (Phase 1+, stub for now)
services/sim-engine/        # Python + SimPy simulation engine (Phase 3+, stub for now)
services/api/               # FastAPI REST + SSE + MCP (Phase 7+, stub for now)
ui/                         # React + Vite demo UI (Phase 9+, tooling only for now)
scenarios/                  # pluggable scenario packs (Phase 2/4+)
deploy/                     # compose (Phase 10) + Helm (Phase 11)
docs/                       # the documents above
```

## Quickstart (Phase 0)

Phase 0 ships the skeleton and the shared contracts; there is no running system yet. To work on
the Python packages:

```bash
# Prereqs: Python 3.12 and uv (https://docs.astral.sh/uv/), Node 20 + pnpm for the UI.
make install          # uv sync (Python) + pnpm install (UI)
make lint             # ruff + eslint
make typecheck        # mypy
make test             # pytest (all packages) + vitest (UI)
make check-licenses   # SPDX header check
make schema           # export wardsim_contracts JSON Schema to build/schema/
```

(See the [Makefile](Makefile) for the exact commands; `make help` lists targets.)

## License

Apache-2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE). Every source file carries an
`SPDX-License-Identifier: Apache-2.0` header (enforced in CI).
