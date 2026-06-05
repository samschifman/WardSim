# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What WardSim is

A FHIR-backed **hospital / operating-room simulator** for proving out multi-agent systems. It
plays the role of the hospital so external agents can **read** records, **subscribe** to updates,
and **act** on the world. **WardSim contains no agents and no AI** — it is the world agents act
upon. Do not add agent/LLM/orchestration logic here.

The build is **staged in phases**. Phase 0 (foundation, contracts, tooling, CI) is complete;
everything runtime (HAPI FHIR, SimPy engine, FastAPI/MCP, NATS, UI app, scenarios, deploy) is
later phases that **do not exist yet**. Consult `docs/DEVELOPMENT_PLAN.md` and `git log` to find
the current phase before assuming a component exists.

## Authoritative docs — read before non-trivial work

These are the source of truth; keep them updated when the design changes (don't let code and docs
diverge). They use `§` section numbers that the rest of this file and the code reference.

- **`docs/ARCHITECTURE.md`** — system design. Key sections: §5 FHIR data model, §6 scenario
  framework, §7 simulation clock, §8 agent interaction (command/event catalogs), §11 repo layout,
  §16 concrete stack/versions/ports/health, §17 API & event payload shapes.
- **`docs/DEVELOPMENT_PLAN.md`** — the phased plan; each phase has tasks + **acceptance criteria**
  + dependencies. Work proceeds one phase at a time against its acceptance criteria.
- **`docs/FHIR.md`** — the FHIR reference. **Never hand-write/hallucinate codes**; look them up
  and verify against a FHIR terminology server (default `tx.fhir.org/r4`; public SNOMED APIs are
  unreachable). Seed data is loaded as transaction Bundles with `urn:uuid` references (§8).
- **`docs/DOMAIN.md`** — hospital/OR operations grounding. **Read before authoring any scenario**;
  scenarios must be researched and realistic, not shallow.

## Big-picture architecture

- **uv workspace monorepo.** Python packages live under `shared/` and `services/`; the UI under
  `ui/`. Members: `shared/wardsim_contracts`, `shared/wardsim_fhir`, `services/sim-engine`,
  `services/api`.
- **`shared/wardsim_contracts` is the cross-service source of truth** for run-state, the event
  taxonomy/envelope, the command catalog + bodies, and OR metrics (pydantic v2), exported to JSON
  Schema. **Change shapes here and regenerate schema — never redefine event/command shapes ad hoc
  in a service.** JSON uses camelCase aliases matching ARCHITECTURE §17.
- **Runtime topology (mostly future phases):** `sim-engine` (SimPy clock + scenario playback,
  separate pod) and `api` (FastAPI REST + SSE + MCP-over-HTTP) communicate over **NATS**; the EHR
  is **HAPI FHIR + PostgreSQL**; a **React/Vite** UI consumes the API. One component per pod.
- **Invariants that shape everything:** FHIR-first (model state as FHIR R4 in HAPI, only sim
  meta-state lives in the `wardsim` DB); **agents are external** and cannot control the clock,
  scenario selection, or reset (operator-only); **scenarios are data packs** in `scenarios/<id>/`
  (yaml + seed bundles + a sourced README), discovered at runtime — adding one needs no engine
  change. Command handlers are **built into the engine** (`builtin_handlers.py`); scenarios
  reference them via `builtin:handle_name` in their branch spec. All commands work in all
  scenarios — scenarios provide data, the engine provides functionality.
- **MCP tool documentation:** When adding new staff roles or specialties to scenarios, update the
  `list_available_staff` tool description in `services/api/wardsim_api/mcp_server.py` to include
  the new role/specialty codes. Agents rely on the tool description to know valid parameter values.
  Current role codes: `doctor`, `nurse`. Current specialty codes: `394609007` (General surgery),
  `394801008` (Trauma/ortho), `394586005` (Gynaecology), `394577000` (Anaesthetics).
- **Open-source only:** every dependency must be OSI-approved (ARCHITECTURE §13). Notably Redis is
  intentionally avoided in favor of NATS.

## Common commands

The canonical toolchain is **Python 3.12 + uv**, **Node 20 + pnpm**, pydantic v2. Targets:

```bash
make install        # uv sync + (cd ui && pnpm install)
make lint           # ruff check + eslint
make format         # ruff format
make typecheck      # mypy --strict (tests are excluded from mypy)
make test           # pytest (all Python packages) + vitest (UI)
make check-licenses # SPDX header check (enforced on code + yaml)
make schema         # regenerate wardsim_contracts JSON Schema -> build/schema/
make ci             # everything CI runs: lint + typecheck + test + check-licenses
```

Run a **single Python test** (note the workspace path):
```bash
uv run pytest shared/wardsim_contracts/tests/test_commands.py::test_assign_alternate_rep_example_parses
```
Run a **single UI test**:
```bash
cd ui && pnpm exec vitest run src/version.test.ts
```

If `uv`/`pnpm` are unavailable in an environment, the Python packages can be exercised directly
for a quick check by putting the member dirs on `PYTHONPATH`, e.g.
`PYTHONPATH="shared/wardsim_contracts:services/sim-engine:services/api" python -m pytest --import-mode=importlib shared services`.

After changing contracts, run `make schema` and update any consumers. Keep `make ci` green.

## Git workflow & branching

- **One branch per development phase**: `phase-<N>-<slug>` (e.g. `phase-1-ehr-infrastructure`).
  Do the phase's work there and **merge to `main` with `--no-ff` at the end of the phase** so the
  phase shows as a distinct merge in history. Never commit phase work directly to `main`.
- **Commit and push regularly** — after each meaningful sub-deliverable or task, not as one giant
  end-of-phase commit. Add new files as they're created. Push the phase branch frequently.
- Before committing, run `make ci` (or at least the relevant checks) and keep it green.
- End commit messages with: `Co-Authored-By: [MODEL NAME AND VERSION] <noreply@anthropic.com>`, for example `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.
- Pushing changes under `.github/workflows/` requires the `gh` token to have the `workflow`
  scope (`gh auth refresh -h github.com -s workflow`).
- Don't commit generated artifacts (`build/schema/`, `node_modules/`) — they're gitignored; a
  `ui/pnpm-lock.yaml` should be committed once first generated.

## Conventions

- **SPDX header on every source file** (`.py/.ts/.tsx/.js/.jsx/.mjs/.cjs/.yml/.yaml`):
  `SPDX-License-Identifier: Apache-2.0` in the file's comment syntax. Enforced by
  `scripts/check_license_headers.py`; markdown/JSON are exempt.
- Match existing module structure and the contract shapes in ARCHITECTURE §17 / the catalogs in §8
  and §6 rather than inventing parallel shapes.
