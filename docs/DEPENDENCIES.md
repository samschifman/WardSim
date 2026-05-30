# Dependency & License Inventory

All direct dependencies used by WardSim, grouped by component. Every dependency is
OSI-approved per ARCHITECTURE.md section 13.

## Python — shared/wardsim_contracts

| Package | Version spec | License |
|---------|-------------|---------|
| pydantic | >=2.7 | MIT |

## Python — shared/wardsim_fhir

| Package | Version spec | License |
|---------|-------------|---------|
| httpx | >=0.27 | BSD-3-Clause |
| fhir.resources | >=7.1 | BSD |
| pydantic | >=2.7 | MIT |

## Python — services/sim-engine

| Package | Version spec | License |
|---------|-------------|---------|
| simpy | >=4.1 | MIT |
| sqlalchemy | >=2.0 | MIT |
| psycopg[binary] | >=3.1 | LGPL-3.0 |
| httpx | >=0.27 | BSD-3-Clause |
| pyyaml | >=6.0 | MIT |
| nats-py | >=2.0 | Apache-2.0 |

## Python — services/api

| Package | Version spec | License |
|---------|-------------|---------|
| fastapi | >=0.115 | MIT |
| uvicorn[standard] | >=0.30 | BSD-3-Clause |
| sse-starlette | >=2.0 | BSD-3-Clause |
| nats-py | >=2.0 | Apache-2.0 |
| httpx | >=0.27 | BSD-3-Clause |
| mcp | >=1.0 | MIT |

## UI (Node/pnpm)

| Package | Version spec | License |
|---------|-------------|---------|
| react | ^18.3.0 | MIT |
| react-dom | ^18.3.0 | MIT |
| react-router-dom | ^7.16.0 | MIT |
| @mantine/core | ^7.15.0 | MIT |
| @mantine/hooks | ^7.15.0 | MIT |

## Container images

| Image | Tag | License |
|-------|-----|---------|
| postgres | 16-alpine | PostgreSQL License (OSI-approved) |
| hapiproject/hapi | v7.4.0 | Apache-2.0 |
| nats | 2.10-alpine | Apache-2.0 |

## Build / dev tooling

| Tool | License |
|------|---------|
| uv | MIT / Apache-2.0 |
| ruff | MIT |
| mypy | MIT |
| pytest | MIT |
| hatchling | MIT |
| vite | MIT |
| vitest | MIT |
| eslint | MIT |
| typescript | Apache-2.0 |
| pnpm | MIT |

## Notes

- **psycopg** uses LGPL-3.0. WardSim imports psycopg as a library (no modifications), which
  is permitted under LGPL for application use. If this is a concern, psycopg can be replaced
  with `asyncpg` (Apache-2.0).
- All licenses listed are OSI-approved.
- Redis is intentionally avoided in favour of NATS (Apache-2.0) — see ARCHITECTURE.md section 13.
