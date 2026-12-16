# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What WardSim is

A FHIR-backed **hospital simulator** for proving out multi-agent systems. It plays the role of the
hospital so external agents can **read** the record, **subscribe** to updates, and **act** on the
world. **WardSim contains no agents and no AI, and it does not judge** — it is the world agents act
upon. Do not add agent/LLM/orchestration logic, scores or targets here.

The v0.5 operating-room simulator (scenario engine, command catalogue, MCP, scorecards, scenario
packs) was **retired in phase H22** and is preserved at the tag `v0.5.0`. Do not bring any of it
back. Phases H0–H26 (`docs/full-hospital/DEVELOPMENT_PLAN.md`) and H27–H60
(`docs/full-hospital/DEVELOPMENT_PLAN_PART2.md`) are built, with the fixes after their reviews
(R1–R3, `CHANGES_NEEDED.md` §9, §10, §12, §14; `REVIEW_PART2.md`). Part 2.5
(`docs/full-hospital/DEVELOPMENT_PLAN_PART2_5.md`, phases M1–M13: the general conditions documented
hospital failures grow from) is **built, reviewed and merged to `main`** (PR #1, 14 December 2026).
**Part 3** (`docs/full-hospital/DEVELOPMENT_PLAN_PART3.md`, phases H61–H73: judges, a calibrator
and trials) is **frozen part-done** and merged to `main` with the lever audit (`LEVER_AUDIT.md`).
What is left is listed in `REVIEW_PART3.md` §6, to resume later on a branch of its own.
**Part 4** (`docs/full-hospital/DEVELOPMENT_PLAN_PART4.md`, phases H74–H85: the trial runner) is
**the current plan**, on the branch `part-4-trial-runner`: built (15 December 2026), with its
real-stack checks batched for the review (`REVIEW_PART4.md`). The judge,
the calibrator, the standards and the trial runner (`judge/`, `calibrator/`, `standards/`,
`trial/`) are **outsiders**: they
read what the simulator writes and reach it by command only; the simulator still does not judge. **No scenario, speciality, medicine or test is named in
`engine/`, `services/` or `shared/`**; everything part 2.5 added is off until content turns it on;
runs of the shipped manifests stay byte-identical (`content/tests/test_runs_unchanged.py`). Read
`docs/full-hospital/PROGRESS.md` and `git log` for what each phase did.

## Authoritative docs — read before non-trivial work

- **`docs/full-hospital/ARCHITECTURE.md`** — the design: kernel, world, plug-ins, content packages,
  the record, the gateway, events, the control and observer faces.
- **`docs/full-hospital/DEVELOPMENT_PLAN.md`** — the phased plan; §0 is how the plan is run.
- **`docs/full-hospital/DEVELOPMENT_PLAN_PART2.md`** — phases H27–H60, the whole hospital and its
  viewer (built).
- **`docs/full-hospital/DEVELOPMENT_PLAN_PART2_5.md`** — phases M1–M13 (built and merged).
- **`docs/full-hospital/DEVELOPMENT_PLAN_PART3.md`** — phases H61–H73, frozen part-done (what is
  left: `REVIEW_PART3.md` §6).
- **`docs/full-hospital/DEVELOPMENT_PLAN_PART4.md`** — phases H74–H85, the trial runner: **the
  current plan**. It inherits §0 of the earlier plans, with its own §0 on top (four large commits,
  few test runs; the stack is never the development stack).
  A session resuming work reads it, then `PROGRESS.md`, and continues from the first phase not
  marked done.
  `findings/M1-audit.md` says what the engine had for each capability; `wardsim_world/harness.py`
  is how each phase's acceptance reads a run's log.
- **`docs/full-hospital/PROGRESS.md`, `DECISIONS.md`, `ASSUMPTIONS.md`** — what was built, decided
  and assumed. Keep them current: code and docs must not diverge.
- **`docs/full-hospital/CHANGES_NEEDED.md`** — the running list of changes found to be needed in
  the engine, the content, the API and the UI. **Add to it whenever a need is found**, with where
  it came from. It is a backlog, not a plan.
- **`docs/full-hospital/VIEWER_DESIGN.md`** — the proposal for the viewer, with a mock-up under
  `docs/full-hospital/mockups/`.
- **`docs/fhir-ig/`** — the FHIR implementation guide source: the agent guide, every variation
  from standard FHIR, the event stream, and the profiles, extensions and code systems as FHIR
  Shorthand. Tests fail if it drifts from the simulator; keep it true when behaviour changes.
  **Never hand-write/hallucinate codes**; verify them on a FHIR terminology server
  (`uv run wardsim content verify-codes`; default `tx.fhir.org/r4`).
- **`docs/DOMAIN.md`** — hospital operations grounding. **Read before authoring content**; content
  must be researched and realistic, and every number traces to a row of
  `docs/full-hospital/research/parameter-register.csv`.
- The v0.5 documents (`docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_PLAN.md` and the rest) were
  deleted; they are at the tag `v0.5.0`.

## Big-picture architecture

- **uv workspace monorepo.** Libraries under `engine/` (`wardsim_kernel`, `wardsim_plugins`,
  `wardsim_content`, `wardsim_world`, `wardsim_record`); services under `services/` (`sim-engine`
  hosting `wardsim_engine`, and `api`); shared packages under `shared/`; the UI under `ui/`;
  content under `content/`.
- **The engine names no kind of unit or service** (design rule 9). A test scans `engine/`,
  `services/` and `shared/` for such names and fails if it finds one outside test fixtures. What a
  hospital is lives in `content/`: hospital, population and behaviour packages, the shared
  vocabularies, and run manifests. Adding a unit should need no engine change; test fixtures use
  invented names only.
- **`shared/wardsim_contracts`** holds what the two services must agree on: the run lifecycle and
  the CloudEvents envelope.
- **Runtime topology:** `sim-engine` (the kernel's clock, the world, the record writer) and `api`
  (FastAPI: operator controls, the FHIR gateway, SSE, the observer face) talk over **NATS**; the
  record is **HAPI FHIR + PostgreSQL**; a **React/Vite** UI consumes the API.
- **Invariants that shape everything:** the truth and the record are separate, and agents see only
  the record; agents are external and cannot control the clock, choose a run or reset (operator
  only); the same seed and the same resolved parameters give the same run; numbers live in data
  with a traced source, never in code; behaviour that may change is a plug-in with a contract test.
- **The FHIR record is the one place for descriptive data** (Sam, 10 December 2026): a patient's
  name, birth date and record number, a person's name and qualifications, a device's kind and
  owner, a place's name. Content supplies it, the documenter writes it, and the viewer and agents
  read it from the record. Do not repeat it in the engine's model unless the engine's own
  behaviour needs it, and then keep only the code. `CHANGES_NEEDED.md` §0.
- **Open-source only:** every dependency must be OSI-approved. Redis is intentionally avoided in
  favor of NATS.

## Common commands

The canonical toolchain is **Python 3.12 + uv**, **Node 20 + pnpm**, pydantic v2. Targets:

```bash
make install        # uv sync + (cd ui && pnpm install)
make lint           # ruff check + eslint
make format         # ruff format
make typecheck      # mypy --strict (tests are excluded from mypy)
make test           # pytest (all Python packages) + vitest (UI)
make check-licenses # SPDX header check (enforced on code + yaml)
make schema         # regenerate contract and content JSON Schema -> build/schema/
make ci             # everything CI runs: lint + typecheck + test + check-licenses
```

Run a **single Python test** (note the workspace path):
```bash
uv run pytest engine/wardsim_kernel/tests/test_clock.py -k horizon
```
Run a **single UI test**:
```bash
cd ui && pnpm exec vitest run src/version.test.ts
```

After changing contracts, run `make schema` and update any consumers. Keep `make ci` green.

## How work is done here

Rules from Sam (8 and 9 December 2026) that override the habits most sessions default to. They are
recorded in `docs/full-hospital/DECISIONS.md` §14 and §17, and `docs/full-hospital/DEVELOPMENT_PLAN.md`
§0 is the full version — read it before doing any plan work.

1. **Do not stop for small incremental reviews.** Sam does not want a small amount of code, then a
   review, then another small amount. Each part of the plan has **one review, after its last
   phase** (H26 for part 1, done; H60 for part 2, done; M13 for part 2.5, done; H73 for part 3, frozen; H85 for part 4). Build straight through. A phase's **Acceptance** criteria are self-checks to
   run and record, not review gates. Never ask "shall I continue?", never end a session by offering
   a choice of what to do next — the next thing is the next phase.
2. **Commit locally; never push, merge to `main` or tag without Sam's explicit approval.** Make a
   local checkpoint commit after each **group** of phases (part 4: four large commits, §0 of its
   plan), not after every phase. Nothing leaves the machine and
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

- **Part 4 is built on one branch, `part-4-trial-runner`,** with four large local commits, each
  naming its phases (`H74–H76: …`). Part 3 was built on `part-3-judges-calibrator`; parts 1–2.5
  on `full-hospital-expansion`. The older convention of one branch per
  phase (`phase-<N>-<slug>`) applied to the v0.5 plan. Never work directly on `main`.
- The branch **merges to `main` with `--no-ff`** once, and only when Sam says to, per rule 2 above.
- Keep `make ci` green and run it **once before each checkpoint commit**. Between commits run
  tests only after a significant change or when feedback is really needed, and only the files
  the change touches (Sam, 15 December 2026).
- End commit messages with: `Co-Authored-By: [MODEL NAME AND VERSION] <noreply@anthropic.com>`, for example `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.
- Pushing changes under `.github/workflows/` requires the `gh` token to have the `workflow`
  scope (`gh auth refresh -h github.com -s workflow`).
- Don't commit generated artifacts (`build/schema/`, `node_modules/`) — they're gitignored; a
  `ui/pnpm-lock.yaml` should be committed once first generated.

## Conventions

- **SPDX header on every source file** (`.py/.ts/.tsx/.js/.jsx/.mjs/.cjs/.yml/.yaml`):
  `SPDX-License-Identifier: Apache-2.0` in the file's comment syntax. Enforced by
  `scripts/check_license_headers.py`; markdown/JSON are exempt.
- Match existing module structure and the shapes in `docs/full-hospital/ARCHITECTURE.md` rather than
  inventing parallel ones.
