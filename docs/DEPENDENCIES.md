# Dependency & License Inventory

All direct dependencies used by WardSim, grouped by component. Every dependency is OSI-approved
(the rule is below).

**Audited for release 0.9.0 (16 December 2026)** from each package's own metadata (the installed
Python distributions' `License-Expression` or classifiers; each npm package's `package.json`).
Since 0.6.0: the judge, the calibrator and the trial runner were **added** as packages of their
own (`pyyaml`, `httpx`); `pyjwt[crypto]` was **added** to the API for agents' signed tokens
(part 4); `anyio` is now a direct dependency of the API; `@fontsource/atkinson-hyperlegible` was
**added** to the viewer (its typeface, under the SIL Open Font License, which the OSI approves);
the container base images are now listed. Licences are unchanged for everything carried over.

The audit at 0.6.0 recorded, since 0.5.0: `mcp` **removed** with the MCP server; `echarts`,
`react-calendar-timeline`, `interactjs` and `moment` **removed** from the UI with the
operating-room views; `numpy` and `pyarrow` **added**; SUSHI **adopted** as a build tool for the
FHIR guide; Keycloak an optional, unused container.

## The rule: open source only

Every dependency, at build time and at run time, is under a licence the Open Source Initiative
approves. WardSim itself is under **Apache-2.0**, chosen for its explicit patent grant; it ships
`LICENSE`, `NOTICE`, an SPDX header on every source file (`make check-licenses`) and this
inventory. A new dependency is added here, with its licence read from the package's own metadata,
in the change that adds it.

**Redis is not used**, on purpose: its recent releases are not under an OSI-approved licence. NATS
does what Redis would have done here; if a Redis-style store is ever needed, Valkey (BSD) keeps
the stack open.

## Python — engine/wardsim_kernel

| Package | Version spec | License |
|---------|-------------|---------|
| simpy | >=4.1 | MIT |
| numpy | >=1.26 | BSD-3-Clause (bundles components under 0BSD, MIT, Zlib, CC0-1.0) |

## Python — engine/wardsim_content

| Package | Version spec | License |
|---------|-------------|---------|
| pydantic | >=2.7 | MIT |
| pyyaml | >=6.0 | MIT |

`engine/wardsim_plugins`, `engine/wardsim_world` and `engine/wardsim_record` depend only on the
packages above and on each other.

## Python — shared/wardsim_contracts

| Package | Version spec | License |
|---------|-------------|---------|
| pydantic | >=2.7 | MIT |
| pyyaml | >=6.0 | MIT |

## Python — shared/wardsim_fhir

| Package | Version spec | License |
|---------|-------------|---------|
| httpx | >=0.27 | BSD-3-Clause |
| fhir.resources | >=7.1 | BSD-3-Clause |
| pydantic | >=2.7 | MIT |

## Python — services/sim-engine

| Package | Version spec | License |
|---------|-------------|---------|
| simpy | >=4.1 | MIT |
| sqlalchemy | >=2.0 | MIT |
| psycopg[binary] | >=3.1 | LGPL-3.0-only |
| httpx | >=0.27 | BSD-3-Clause |
| pyyaml | >=6.0 | MIT |
| nats-py | >=2.0 | Apache-2.0 |
| pyarrow | >=15.0 | Apache-2.0 — the run bundle's Parquet log |

## Python — services/api

| Package | Version spec | License |
|---------|-------------|---------|
| fastapi | >=0.115 | MIT |
| uvicorn[standard] | >=0.30 | BSD-3-Clause |
| sse-starlette | >=2.0 | BSD-3-Clause |
| nats-py | >=2.0 | Apache-2.0 |
| httpx | >=0.27 | BSD-3-Clause |
| pyjwt[crypto] | >=2.8 | MIT — checks an agent's signed token (part 4, H77); with `cryptography` (Apache-2.0 OR BSD-3-Clause) |
| anyio | >=4.0 | MIT |

## Python — judge, calibrator (part 3)

Each depends on `wardsim-contracts` and nothing else of WardSim's.

| Package | Version spec | License |
|---------|-------------|---------|
| pyyaml | >=6.0 | MIT |

## Python — trial (the trial runner, part 4)

| Package | Version spec | License |
|---------|-------------|---------|
| pyyaml | >=6.0 | MIT |
| httpx | >=0.27 | BSD-3-Clause |

## Python — samples/early-beds (an example attached system, not part of WardSim)

| Package | Version spec | License |
|---------|-------------|---------|
| pyjwt[crypto] | >=2.8 | MIT |

## Python — workspace (run bundle, research analysis, development)

| Package | Version spec | License |
|---------|-------------|---------|
| pyarrow | >=15.0 | Apache-2.0 — also a dependency of services/sim-engine, for the run bundle's Parquet log |
| numpy | >=1.26 | BSD-3-Clause |
| pandas | >=2.2 | BSD-3-Clause |

## UI (Node/pnpm)

| Package | Version spec | License |
|---------|-------------|---------|
| react | ^18.3.0 | MIT |
| react-dom | ^18.3.0 | MIT |
| react-router-dom | ^7.16.0 | MIT |
| vis-network | ^10.1.7 | Apache-2.0 OR MIT (the viewer's record graph, H52) |
| vis-data | ^8.0.6 | Apache-2.0 OR MIT (vis-network's data sets) |
| @mantine/core | ^7.15.0 | MIT |
| @mantine/dates | ^7.17.8 | MIT |
| @mantine/hooks | ^7.15.0 | MIT |
| @mantine/notifications | 7.15.0 | MIT |
| dayjs | ^1.11.21 | MIT |
| @fontsource/atkinson-hyperlegible | ^5.3.1 | OFL-1.1 (the typeface; OSI-approved) |

## Container images

| Image | Tag | License |
|-------|-----|---------|
| postgres | 16-alpine | PostgreSQL License (OSI-approved) |
| hapiproject/hapi | v7.4.0 | Apache-2.0 |
| nats | 2.10-alpine | Apache-2.0 |
| python | 3.12-slim | PSF-2.0 (Python) on Debian — base of the engine and API images |
| node | 22-alpine | MIT (Node.js) — builds the UI; not in the image that runs |
| nginxinc/nginx-unprivileged | stable | BSD-2-Clause (nginx) — serves the UI |
| quay.io/keycloak/keycloak | 26.0 | Apache-2.0 — optional and unused; started only under the compose `identity` profile or with `identity.enabled` in Helm |

## Build / dev tooling

| Tool | License |
|------|---------|
| uv | MIT / Apache-2.0 |
| ruff | MIT |
| mypy | MIT |
| pytest | MIT |
| pytest-xdist (and execnet) | MIT | Runs the test suite across all cores (`make test`); added in part 2 at Sam's request |
| pytest-timeout | MIT | Fails a test that hangs, instead of stalling the run (test clean-up, 16 December 2026) |
| hatchling | MIT |
| vite | MIT |
| vitest | MIT |
| jsdom, @testing-library/* | MIT — the UI's tests |
| eslint | MIT |
| typescript | Apache-2.0 |
| pnpm | MIT |
| SUSHI (`fsh-sushi`) | Apache-2.0 — compiles the FHIR guide's Shorthand (`make ig`); not a runtime dependency |

## Notes

- **psycopg** uses LGPL-3.0. WardSim imports psycopg as a library (no modifications), which
  is permitted under LGPL for application use. If this is a concern, psycopg can be replaced
  with `asyncpg` (Apache-2.0).
- All licenses listed are OSI-approved.
- Redis is intentionally avoided in favour of NATS (Apache-2.0).
- **Data, not software:** the research under `docs/research/` draws on public
  datasets with their own terms. Derived tables are not published until confirmed
  (`docs/DECISIONS.md` §18.44).
