# WardSim Code Review — 2026-05-30

Reviewer: Claude (Opus 4.8), automated code review.
Scope: full repository at `main` (`f8f357c`, after the `getting-it-running` merge). All 14
development-plan phases are present.

This review covers functionality vs. requirements, dead/unused code, and improvement
opportunities. Findings are graded **Critical / High / Medium / Low**. No source changes were made
as part of the review (per instructions); the only environment action was bringing the stack up
under Docker to validate behavior.

---

## 1. How this review was conducted

Tooling on the review machine: Docker 29.5, Node 22.10, system Python 3.11. `uv` and `pnpm` were
installed during the review. Podman is not installed, so the stack was exercised with Docker.

What was run:

- **Python unit suite** (`uv run pytest`, default markers): **337 passed, 1 failed** (the failure
  is a flaky test-isolation bug — see H‑2). `ruff` and `mypy --strict` both pass cleanly (43
  files) **when the workspace is synced with `--all-packages`**.
- **UI** (`pnpm`): `eslint` and `tsc` pass. `vitest` **cannot run on Node 22** (see L‑6).
- **Integration / NATS suites** (`-m "integration or nats"`) against live HAPI + NATS: mixed —
  see M‑2 / H‑1.
- **Full six-service stack** built and brought up under Docker (`postgres`, `hapi-fhir`, `nats`,
  `sim-engine`, `api`, `ui`) — all healthy. Drove the knee scenario end-to-end through the REST
  API and inspected the resulting FHIR resources.
- **GitHub Actions history** inspected via `gh`.

What works end-to-end (verified live): scenario discovery, scenario selection, start, the full
timeline playback, event stream (`/api/events`), the OR metrics scoreboard, the read-only FHIR
proxy, and — importantly — **real FHIR writes to HAPI** (Patient/Appointment/Device/Flag/Task/
Communication/Condition/Practitioner all created and interlinked; `Appointment?_include=*`
resolves Slot, PractitionerRoles, ServiceRequest). The no-command knee run correctly plays through
to **cancellation** with the right events and metrics.

---

## 2. Critical findings

### C‑1. CI has been red on every merge to `main`; the lint/type/test gates never actually ran

`gh run list` shows **`failure` on every push to `main` from Phase 8 through the latest commit**.
The Python job fails in ~10–50s at the mypy step:

```
pyproject.toml:1: error: Error importing plugin "pydantic.mypy": No module named 'pydantic'
```

Root cause: `.github/workflows/ci.yml` installs dependencies with `uv sync`, but the workspace
root (`pyproject.toml` has `[tool.uv] package = false` and does not depend on the members) means a
plain `uv sync` installs **only the dev-tool group** — not `pydantic`, `fastapi`, `simpy`, etc. I
reproduced this exactly: after a fresh `uv sync`, `uv run python -c "import pydantic"` fails, and
`uv run pytest` aborts at collection with `ModuleNotFoundError: No module named 'wardsim_contracts'`.

The **Makefile uses `uv sync --all-packages`** (which works), so local `make ci` passed while CI
failed — the two diverged and nobody noticed because the badge was never green. Consequence: for
most of the project's life **ruff, mypy, and pytest were not enforced in CI at all**. (The code
itself is currently clean under those tools, but that's luck, not gating.)

Fix: change CI to `uv sync --all-packages` (matching the Makefile). Recommend also failing CI if
the lock/sync is incomplete, and adding a branch-protection check so a red CI blocks merge.

### C‑2. The knee scenario cannot be "saved" through the agent API — the core demo outcome is unreachable

The entire point of WardSim is that an **external agent**, acting **only through the API/MCP**,
resolves the disruption. The "save the case" path is broken through that public interface:

- The scenario handler `handle_assign_alternate_rep` clears the flag via
  `params={"ref": body.get("flag_ref", "Flag/unknown")}` — it **requires `flag_ref` in the command
  body** (`scenarios/knee_replacement/handlers/__init__.py:53`; identical in `emergency_addon`).
- But the API/MCP command contract `AssignAlternateRepBody` is `extra="forbid"` and only permits
  `appointmentId` / `practitionerId` / `organizationId` (`commands.py:56`). Sending `flag_ref`
  through `POST /api/commands/assign_alternate_rep` returns **422**.
- Sending a **contract-valid** body (no `flag_ref`) makes the handler fall back to
  `Flag/unknown`; `clear_flag` then targets a non-existent resource. The flag is created at
  runtime (not seeded) and is never captured into `label_refs`, so there is **no `@flag` label**
  the handler could use instead.

Verified live: with the full stack running, injecting a contract-valid `assign_alternate_rep` the
moment `flag.raised` fired returned **`202 accepted`**, but the run still ended in
`appointment.cancelled` / `sim.completed` with **no `flag.cleared` and no `command.applied`** in
the event stream. The case cannot be saved via REST or MCP.

The reason this isn't caught by the test suite: the passing unit/NATS "saved" tests call
`runner.inject_command(...)` / publish to NATS **directly with `flag_ref` included**, bypassing the
API's `AssignAlternateRepBody` validation. So the tests exercise a path no real agent can take.

Fix options: have the runner track runtime-created resources (e.g. register the raised Flag under
an `@flag` label so the handler resolves it without client input), and/or make the handler locate
the active Flag by search rather than by a client-supplied id. The command contract, the handler,
and the MCP tool signature must agree.

---

## 3. High findings

### H‑1. A single SQLAlchemy `Session` is shared across threads — a real concurrency bug

`SimEngine` creates one `self._session` (`engine.py:49`) and uses it from multiple threads:

- the **clock thread** runs timeline/pump/command callbacks that call `emit_event`,
  `append_command`, `_persist_run_state` (the clock runs in a background thread —
  `clock.py:78`);
- the **NATS bridge thread** runs control/query handlers that call `engine.stop/pause/step/reset`
  and `query_events(engine._session, ...)` directly (`nats_adapter.py`, handlers dispatched on the
  bridge's asyncio thread — `nats_bridge.py:109`).

SQLAlchemy `Session` is explicitly **not thread-safe**. This manifests today as a flaky test
(H‑2) with errors like `This session is in 'prepared' state; no further SQL can be emitted`, and
in production (Postgres) it is a latent source of race conditions and corruption under any
concurrent control/query + clock activity. The command-injection path itself is correctly designed
(thread-safe `queue.Queue` drained on the clock thread) — it's the **shared Session and the
unguarded engine state machine** that are the problem.

Fix: confine the Session to the clock thread (e.g. a scoped/`sessionmaker`-per-thread, or a single
writer thread), or serialize all engine mutations through the command queue, or wrap DB access in a
lock. The state machine should likewise be mutated from one place.

### H‑2. Flaky test from the shared Session (test pollution)

`uv run pytest` fails intermittently in `services/sim-engine/tests/test_scenario_runner.py` — a
**different test** fails on each run (`test_command_via_branch_effects`,
`test_unknown_command_rejected`, …), always with the `'prepared' state` SQLAlchemy error; each
passes in isolation. Same root cause as H‑1: the background clock thread and the test thread race
on the shared Session. This makes the suite non-deterministic and will cause spurious CI failures
once C‑1 is fixed.

### H‑3. Per-run state is not reset between runs (stale metrics / events)

`ScenarioRunner.load_and_start` resets `_manifest`, `_params`, `_label_refs`, `_branches`, but
**not `self._metrics` (a `MetricsComputer`) nor `self._events_fired`** (`scenario_runner.py:96`).
`engine.reset()` doesn't touch the runner either. The runner is a long-lived singleton in the
daemon, so both leak across runs.

Verified live: after one knee run cancelled, a `reset` + fresh `start` reported
`caseStatus: "cancelled", cancellations: 1` **while the new run had only emitted `sim.started`**,
and the new run produced **zero `metrics.updated` events** — because the `MetricsComputer` was
stuck in the previous run's terminal `CANCELLED` state, so `raise_flag` no longer transitioned. So
the "easily resettable" requirement is violated in an observable, functional way: the scoreboard is
wrong after the first run.

Fix: reset `_metrics = MetricsComputer()` and `_events_fired = []` at the start of
`load_and_start` (and/or in `engine.reset()`).

### H‑4. Crash recovery is implemented and unit-tested but never wired into the daemon

`SimEngine.recover()` exists and is tested, but `grep` shows it is **called only from tests** —
the daemon `main()` never calls it on startup (`services/sim-engine/wardsim_sim/main.py`). On
restart the engine always starts fresh. DEVELOPMENT_PLAN Phase 3 ("resume/recover on restart") and
Phase 11 acceptance ("kill `sim-engine` mid-run; confirm recovery from `wardsim`"; "pods survive
restart with state intact") are therefore **not actually met** — the recovery code is dead from the
deployment's point of view. Also note the compose default for the engine is Postgres (good), but
the daemon default `WARDSIM_DB_URL` is `sqlite:///:memory:`, which cannot persist at all.

Fix: call `engine.recover()` during `main()` startup before deciding to auto-start, and add an
integration test that restarts the engine mid-run.

---

## 4. Medium findings

### M‑1. FHIR R4B Python models against an R4 server (version mismatch)

The architecture pins **R4 / 4.0.1** and HAPI is configured `hapi.fhir.fhir_version: R4`, but the
Python side uses **`fhir.resources.R4B`** models throughout (`client.py:15`, `effects.py:97`). R4B
is FHIR 4.3.0. It works in practice for the resources this demo seeds (verified — all writes
succeeded against R4 HAPI), but it's a latent correctness risk for any resource/field that differs
between R4 and R4B, and it contradicts the stated data model. Either move to `fhir.resources.R4`
models or change the documented/served version to R4B and be explicit about it.

### M‑2. Integration & NATS tests are excluded from CI and have bit-rotted

The root `pyproject.toml` sets `addopts = "... -m 'not integration and not nats'"`, and CI runs
plain `uv run pytest`, so the integration/NATS tests **never run in CI**. Running them now against
live infra surfaces failures (the racy NATS test below; MCP/acceptance tests that assume the API is
already up). The end-to-end behavior these tests are supposed to guard is the most important part of
the product. Recommend a CI job (or a scheduled job) that spins up the compose infra and runs
`-m "integration or nats"`.

### M‑3. The "saved" NATS test is inherently racy (extreme clock factor)

`services/sim-engine/tests/test_nats_integration.py` uses `_FACTOR = 10_000_000.0`. At that factor
the simulation reaches the T‑0 cancellation in microseconds of wall time, so by the time the test
injects `assign_alternate_rep` over NATS (after a network round-trip and `sleep` calls) the run has
usually already completed — `test_command_via_nats_saves_case` fails consistently for this reason.
Beyond the test: a command can be **accepted (NATS replies `accepted`) and then silently dropped**
if the run completes before the pump drains it (`_drain_command_queue` `break`s on a terminal
state — `scenario_runner.py:195`). Agents get an `accepted` reply for a command that never applied.
Recommend a sane factor in the test and an explicit `command.rejected`/late-command signal instead
of a silent drop.

### M‑4. `smoke-test.sh` exits after the first check (`set -e` + `((pass++))`)

`deploy/compose/smoke-test.sh` uses `set -euo pipefail` together with `((pass++))`. When `pass` is
`0`, `((pass++))` evaluates to the old value `0`, which is a non-zero **exit status**, so `set -e`
kills the script immediately after the first `ok`. Observed live: the script prints only
`✓ API healthy` and stops — none of the scenario/start/reset assertions run. Use `pass=$((pass+1))`
(or `((++pass))`, or append `|| true`).

### M‑5. CORS uses a single origin but the deploy serves the UI on a different port

`compose.yaml` sets `CORS_ORIGIN: http://localhost:8088` (the UI), which is correct for the
compose topology, but the API default is `http://localhost:5173` (the Vite dev port). Fine as-is,
but worth a note in the docs that browser calls from any other origin will be blocked. (Not a bug.)

---

## 5. Low findings, dead code, and cleanups

- **L‑1. Missing CVX data file.** `terminology.py` reads `wardsim_fhir/data/cvx.txt`
  (`_load_cvx`), but no `data/` directory exists in the package. CVX `find`/`verify` therefore
  always return empty/`not-found` silently. Either ship the file (and add it to the wheel via
  package-data) or drop the CVX code path. (The knee/emergency scenarios don't use CVX, so this is
  latent, not currently breaking.)
- **L‑2. Dead `@dataclass` decorator.** `LiveFHIRBackend` is decorated `@dataclass` but defines an
  explicit `__init__` and no fields (`effects.py:85`). The decorator does nothing; remove it.
- **L‑3. Clock docstring/architecture say `RealtimeEnvironment`, code uses `simpy.Environment`.**
  `clock.py` wraps `simpy.Environment(...)` and paces manually via `threading.Event` waits
  (`clock.py:30`, `:122`), but the module docstring and DEVELOPMENT_PLAN Phase 3 describe
  `RealtimeEnvironment`. The manual approach is fine, but the docs should match the code.
- **L‑4. `Last-Event-ID` replay is documented but not implemented.** `stream.py`'s docstring says
  it "Supports `Last-Event-ID` for reconnect replay," but the handler never reads that header, and
  with core NATS pub/sub (no JetStream) replay isn't possible anyway. Remove the claim or implement
  replay (would require JetStream or replaying from the DB event log).
- **L‑5. `assign_staff` / `send_communication` are surfaced as MCP tools and command names but no
  scenario provides a branch for them**, so they're always rejected as "Unknown command." That's an
  acceptable generic surface, but worth documenting so integrators don't assume they do something.
- **L‑6. UI tests don't run on Node 22.** `vitest` aborts with `ERR_REQUIRE_ESM`
  (`jsdom@29 → html-encoding-sniffer@6 → @exodus/bytes`, an ESM-only module `require()`d under
  Node 22). The UI CI job passes on **Node 20**, and CLAUDE.md/docs specify Node 20 — but the dev
  machine here runs Node 22, so `make test` fails locally. Pin Node 20 via `.nvmrc` / `engines`, or
  bump the jsdom/test stack to a Node‑22‑compatible set.
- **L‑7. Engine writes on every event with `commit()` per row.** `append_event`/`append_command`
  commit individually; fine for demo volumes, but at high clock factors the pump/heartbeat plus
  per-event commits are chatty. Not urgent.
- **L‑8. Repo hygiene.** `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`, and `.idea/` are present
  in the working tree (they appear gitignored, but `.idea/` is committed-ish noise to double-check).

---

## 6. What's good

- Clean module boundaries; `wardsim_contracts` really is the shared source of truth, and the
  services/UI consume it. `ruff` + `mypy --strict` pass with zero issues across 43 files.
- The effect-verb engine and the `FHIRBackend` protocol (live vs. dry-run) are a tidy abstraction;
  scenarios are genuinely data-driven (two packs, no engine changes between them).
- Real FHIR modeling is solid: the seed produces correctly-coded, interlinked R4 resources that
  load into HAPI as a transaction bundle and resolve via `_include`.
- The external-command pattern (thread-safe queue + pump) is the right shape; the NATS sync/async
  bridge is well thought through; the API is a thin, correct façade with sensible error mapping
  (503/504 on NATS issues, 502 on FHIR proxy failure).
- Deployment is real: the six-service compose stack builds and comes up healthy, with proper
  `depends_on: service_healthy` ordering; Helm chart and docs are present.

---

## 7. Requirements coverage (vs. Definition of Done)

| Requirement | Status | Notes |
|---|---|---|
| Knee scenario runs end-to-end via the agent API, state in FHIR | ⚠️ Partial | Cancellation path works fully; **the "saved" path is unreachable via REST/MCP** (C‑2). |
| One-command local deploy (Docker/Podman) | ✅ | Docker compose verified; Podman not testable here. |
| Soft reset from the UI | ⚠️ | Reset works, but per-run metrics/events leak across resets (H‑3). |
| State persists across restarts; crash recovery | ❌ | `recover()` not wired into the daemon (H‑4). |
| Helm deploy on OpenShift | ❓ Not validated | `helm` not installed here; chart reviewed by reading only. |
| Fully OSS deps; Apache-2.0 + SPDX | ✅ | SPDX check passes; license inventory present. |
| Second scenario + authoring CLI/Skill, no engine changes | ✅ (with C‑2 caveat) | `emergency_addon` exists; shares the same `flag_ref` handler defect. |
| Green CI | ❌ | Red since Phase 8 (C‑1). |

---

## 8. Recommended priority order

1. **C‑1** — fix CI (`uv sync --all-packages`) and add branch protection. One-line change; restores
   all the gates.
2. **C‑2 / H‑3** — make the save path work through the real API (track the runtime Flag as a label
   or look it up) and reset per-run metrics/events. This is the demo's headline behavior.
3. **H‑1 / H‑2** — fix the cross-thread Session sharing; it removes the flaky test and the
   production race in one stroke.
4. **H‑4** — wire `engine.recover()` into daemon startup and add a restart test.
5. **M‑1 / M‑2 / M‑3 / M‑4** — R4 vs R4B decision; run integration/NATS in CI; de-race the NATS
   test and stop silently dropping accepted commands; fix `smoke-test.sh`.
6. **L‑\*** — cleanups (CVX file, dead decorator, doc/code mismatches, Node 20 pin).
