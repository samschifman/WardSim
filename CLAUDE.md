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

## How work is done here

Rules from Sam (8 and 9 December 2026) that override the habits most sessions default to. They are
recorded in `docs/full-hospital/DECISIONS.md` §14 and §17, and `docs/full-hospital/DEVELOPMENT_PLAN.md`
§0 is the full version — read it before doing any plan work.

1. **Do not stop for small incremental reviews.** Sam does not want a small amount of code, then a
   review, then another small amount. For the full-hospital plan there is **one review, after the
   last phase (H26)**. Build straight through. A phase's **Acceptance** criteria are self-checks to
   run and record, not review gates. Never ask "shall I continue?", never end a session by offering
   a choice of what to do next — the next thing is the next phase.
2. **Commit locally; never push, merge to `main` or tag without Sam's explicit approval.** Make a
   local checkpoint commit after each phase passes its self-checks. Nothing leaves the machine and
   nothing reaches `main` until he has reviewed it.
3. **Assume, log, continue.** When a question comes up, pick the most defensible answer, record it
   in `DECISIONS.md` with an **[A]** mark and the reasoning, add it to `ASSUMPTIONS.md`, and carry
   on. If a check finds against a recorded decision, take the fallback the plan names, log it
   prominently, and carry on.
4. **Stop early only** for something unsafe, outward-facing or irreversible, or when no workable
   path exists at all. A failed acceptance check, a missing credential or broken tooling is logged
   in `PROGRESS.md` and worked around.
5. **Resume without asking.** A session that starts mid-plan reads
   `docs/full-hospital/PROGRESS.md`, `ASSUMPTIONS.md` and `git log`, and continues from the first
   phase not marked done.

## Git workflow & branching

- **The full-hospital plan is built on one branch, `full-hospital-expansion`,** with a local
  checkpoint commit per phase (message prefix `H<N>:`). The older convention of one branch per
  phase (`phase-<N>-<slug>`) applied to the v0.5 plan. Never work directly on `main`.
- The branch **merges to `main` with `--no-ff`** once, and only when Sam says to, per rule 2 above.
- Keep `make ci` green and run it **before each checkpoint commit**.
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
