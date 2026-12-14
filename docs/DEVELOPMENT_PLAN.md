# WardSim — Development Plan

> **This document describes WardSim v0.5, which was retired in phase H22 (December 2026).**
> The scenario engine, the command catalogue, MCP, the scorecards and the scenario packs it
> describes no longer exist in this repository; they are preserved at the git tag `v0.5.0`.
> What is built now is described in [`docs/full-hospital/ARCHITECTURE.md`](./full-hospital/ARCHITECTURE.md)
> and [`docs/full-hospital/DEVELOPMENT_PLAN.md`](./full-hospital/DEVELOPMENT_PLAN.md). Kept for history.

Companion to [`ARCHITECTURE.md`](./ARCHITECTURE.md). The build is sequenced into small,
**single-deliverable** phases. Each phase has a one-line **Goal**, a **Tasks** checklist of
bite-size work, **Acceptance** (how to prove it's done), the **risk it retires**, an explicit
**Depends on**, and a rough **Size** (S ≈ ≤1 day-equiv, M ≈ a few, L ≈ a week-equiv) so effort
is visible. Phases are ordered so each builds on a *verified* predecessor.

**Sequencing principle:** stand up the EHR and FHIR data first, then a scenario-agnostic engine,
then the scenario framework on top of it, then prove it headless — *before* layering the bus,
API, MCP, UI, and deployment. The authoring Skill comes late — it learns from the first worked
scenario (the knee pack) and is then proven by authoring the second scenario through it.

> **Implementers:** concrete versions, library choices, ports, service names, health endpoints,
> time/FHIR conventions, and payload shapes are pinned in
> [ARCHITECTURE §16](./ARCHITECTURE.md#16-concrete-tech-stack-versions--runtime-contract) and
> [§17](./ARCHITECTURE.md#17-api--event-payload-examples). Do not invent alternatives — follow
> those tables. Verb/command catalogs are in ARCHITECTURE §6 and §8. **All FHIR work — coding,
> terminology lookup/verification, seeding, validation — follows the
> [FHIR Guide](./FHIR.md).** **All scenario realism — what to model, realistic lead times, the
> supply-chain blocker, agent resolution space — follows the [Domain Guide](./DOMAIN.md);** read
> its §10 assessment before authoring the knee pack.

---

## Phase 0 — Foundation & Contracts
`Size: M` · `Depends on: —`
**Goal:** an open-source-compliant, CI-backed monorepo skeleton with the shared contracts in place.

**Tasks:**
- Scaffold the repo per ARCHITECTURE §11 (`services/`, `ui/`, `scenarios/`, `shared/`, `deploy/`, `docs/`).
- Add `LICENSE` (Apache-2.0), `NOTICE`, `README.md`, `CONTRIBUTING.md`; add the
  `SPDX-License-Identifier: Apache-2.0` header convention (and a check) for all source files.
- Set up tooling per §16.1/16.2: **Python 3.12 + `uv` + `ruff` + `mypy` + `pytest`**;
  **Node 20 + `pnpm` + Vite + `vitest` + ESLint**.
- Author `shared/wardsim_contracts`: pydantic models for the **event** and **command** schemas
  (§17) and the **run-state machine** enum (§7); export them to JSON Schema.
- CI (GitHub Actions): lint + type-check + unit tests per package; license/header check.

**Acceptance:** `git clone` → CI green on the skeleton; contracts import cleanly from a stub in
each service; license check passes.
**Retires risk:** licensing/compliance ambiguity; cross-service contract drift.

---

## Phase 1 — EHR Infrastructure
`Size: S–M` · `Depends on: 0`
**Goal:** HAPI FHIR + PostgreSQL running with persistence, reachable via a typed client.

**Tasks:**
- `deploy/compose` entry standing up `postgres` (16) and `hapi-fhir` (R4 / 4.0.1) with the
  `hapi` DB on a named volume; confirm data survives a restart.
- Health wiring: `pg_isready`; HAPI `/fhir/metadata` returns 200.
- Thin **FHIR client helper** (`httpx` + `fhir.resources`) in the shared `shared/wardsim_fhir`
  module, reused by `sim-engine` and the API proxy: create/read/update/search + transaction-bundle
  POST (transaction/`urn:uuid` conventions per [FHIR Guide](./FHIR.md) §8).

**Acceptance:** `podman compose up` brings up HAPI on `:8080`; `GET /fhir/metadata` is 200; the
client helper round-trips a trivial `Patient` create+read; data persists across a pod restart.
**Retires risk:** EHR infra, persistence, HAPI/Postgres wiring.

---

## Phase 2 — FHIR Data Model & Seed Loader
`Size: M–L` · `Depends on: 1`
**Goal:** the knee-replacement baseline expressed as valid, interlinked, **correctly-coded** FHIR.

> Follow the **[FHIR Guide](./FHIR.md)** throughout — it is the authoritative reference for the
> resource→coding map (§5/§6), terminology server, seeding (§8), and validation.

**Tasks:**
- Build/port the **`terminology_lookup` helper** (in `shared/wardsim_fhir`; `find`/`verify` per
  FHIR Guide §4.4/§10), defaulting to the FHIR terminology server `tx.fhir.org/r4` (public SNOMED
  APIs are unreachable — FHIR Guide §4.2). This is the tool that makes "verify every code" cheap.
- Model the baseline per ARCHITECTURE §5 **and the realism notes in [Domain Guide](./DOMAIN.md)
  §9/§10**: `Patient`, `Condition`, OR `Location`/`HealthcareService`,
  `Schedule`/`Slot`/`Appointment`, surgical `Practitioner`/`PractitionerRole`s (incl. the
  **charge-nurse/coordinator, anesthesia, and SPD** actors), vendor `Organization`,
  `PlanDefinition`, and — critically — the **implant/loaner-instrument set** as
  `Device`/`DeviceDefinition` with **status + location + ready-time** plus a sterilization lead
  time, and a **block owner** on `Slot`s. (This depth is what makes the disruption real.)
- **Verify every code** in the seed via the helper before emitting it (FHIR Guide §2). No
  hand-written/remembered codes.
- Build the **seed loader**: POST a transaction `Bundle` using the `urn:uuid` convention
  (FHIR Guide §8); capture server-assigned IDs.
- Build `wipe` (scoped delete; `$expunge` only if enabled — §16.5).
- Fold a **code-validation step** into `wardsim scenario validate` (HAPI `$validate` +
  helper `verify`) — see FHIR Guide §4.3.

**Acceptance:** one command seeds the baseline; `GET /fhir/Appointment?_include=*` returns the
booked operation with all participants and the implant device resolved (verify with one `curl`);
**every coded element resolves on the terminology server** (no unverified codes). A wipe +
re-seed returns to an identical baseline.
**Retires risk:** FHIR resource mapping & validation strictness (ARCHITECTURE §5, §15);
hallucinated/incorrect codes; transaction-bundle reference gotcha.

---

## Phase 3 — Simulation Clock & Run-State Engine
`Size: M` · `Depends on: 0`  *(parallelizable with 1–2)*
**Goal:** a scenario-agnostic clock + run-state machine that persists and recovers.

**Tasks:**
- SimPy `RealtimeEnvironment` with a live-adjustable speed `factor`; `pause`/`resume`/`step`
  (advance to next scheduled event); deterministic RNG seed.
- Implement the **run-state machine** (`IDLE → SEEDING → RUNNING ⇄ PAUSED → COMPLETED|STOPPED`,
  `reset → IDLE`) from `shared/wardsim_contracts`.
- Persist sim meta-state (clock position, run status, seed, event log) to the `wardsim` DB
  (`SQLAlchemy` + `psycopg`); **resume/recover** on restart.

**Acceptance:** a unit/integration test drives the clock through every state transition, changes
the factor mid-run, steps event-to-event, and — after a simulated crash — resumes from persisted
state at the correct sim time. No scenario logic yet.
**Retires risk:** clock/real-time pacing; state-machine correctness; crash recovery.

---

## Phase 4 — Scenario Framework & Authoring CLI
`Size: L` · `Depends on: 2, 3`
**Goal:** scenarios are data-driven packs, validated and authorable without engine changes.

**Tasks:**
- **Pack loader & discovery:** enumerate `scenarios/<id>/` (mounted dir), parse `scenario.yaml`,
  resolve parameters, parse the `anchor` + `T-Nd/T-Nh` timeline (§6).
- **`scenario.yaml` JSON Schema** in `shared/wardsim_contracts` (validates anchor, params,
  timeline, verbs, command names).
- **Effect-verb engine** implementing the §6 catalog (`create/update_resource`,
  `emit_communication`, `raise/clear_flag`, `open/close_task`, device toggles, `transition_run_state`).
- **Authoring CLI:** `wardsim scenario new|validate|dry-run` — scaffold a pack; validate yaml
  against the schema **and** load seed bundles into a throwaway HAPI to confirm references
  resolve; play a pack headless and print the event/state trace.
- Author the **knee-replacement pack grounded in [Domain Guide](./DOMAIN.md) §8** — realistic
  lead times (clearance weeks out; loaner 48h/~6.5h sterilization), the **supply-chain blocker**
  (instruments/implants miss the SPD window — not just an absent person), and the full agent
  **resolution space** (alternate rep, on-site consignment, reschedule, backfill, expedited SPD)
  with **domain-aware validation** (e.g. an alternate rep must deliver the right set in time;
  reschedule respects clearance/NPO; backfill needs a *ready* case + block release). Command
  handlers for `assign_alternate_rep`, `reschedule_appointment`, `swap_procedure_into_slot`.
- Ship the pack's **`README.md`** (scenario + domain documentation, sourced) — this is the
  **exemplar the Skill learns from** in Phase 12, so make it the quality bar (model it on
  `DOMAIN.md` §8/§10).

**Acceptance:** `wardsim scenario validate knee_replacement` passes; `dry-run` plays the
timeline and prints `vendor_rep_delayed` with its FHIR effects. A deliberately broken pack
(bad reference, unknown verb) fails validation with a clear message.
**Retires risk:** scenario-pack abstraction; authoring ergonomics; effect-verb coverage.

---

## Phase 5 — Headless End-to-End Scenario Run
`Size: M` · `Depends on: 4`
**Goal:** the knee scenario plays out fully headless, including reactive command injection.

**Tasks:**
- Wire engine + scenario + FHIR together into the `sim-engine` service.
- Implement the **external-command pattern** (ARCHITECTURE §12): SimPy loop in its own thread,
  thread-safe command queue, command-pump + heartbeat processes — fed initially by an
  **in-process test harness** (no bus yet).
- Map injected commands → effect verbs via the pack's handlers; emit result events to the log.
- Compute the **OR metrics scoreboard** (DOMAIN §7) from run state and emit `metrics.updated`.

**Acceptance:** headless, the engine seeds FHIR, advances the clock, fires `vendor_rep_delayed`
(creating the FHIR `Communication`/`Flag`/`Task`); injecting `assign_alternate_rep` (with a
deliverable set in time) clears the flag and the operation proceeds; a no-command run ends in
cancellation. The **metrics scoreboard reflects the outcome** (case saved vs cancelled). Both
outcomes are reproducible from the seed. *(Milestone: scenario plays headless.)*
**Retires risk:** SimPy external-event injection; reactive scenario logic end-to-end.

---

## Phase 6 — Message Bus Integration
`Size: S–M` · `Depends on: 5`
**Goal:** sim-engine talks over NATS instead of the in-process harness.

**Tasks:**
- Add the `nats` pod (§16.3); health-check on `:8222/healthz`.
- sim-engine **publishes** `wardsim.event.*` (pub/sub) and **consumes** `wardsim.cmd.*`
  (request/reply with accept/reject), replacing the Phase-5 harness as the command source.

**Acceptance:** a small NATS test client publishes a command and observes the resulting events;
the full knee scenario runs driven over NATS with identical outcomes to Phase 5.
**Retires risk:** cross-pod decoupling; bus semantics (request/reply + pub/sub).

---

## Phase 7 — API Layer: REST + SSE
`Size: M–L` · `Depends on: 6`
**Goal:** agents and tools can read, subscribe, and act over HTTP.

**Tasks:**
- FastAPI service with: control endpoints (`start/stop/pause/resume/step/reset`, set clock
  factor, select scenario+params); reads (`/api/sim/state`, `/api/sim/clock`, `/api/scenarios`,
  `/api/events?since=`, **`/api/sim/metrics`** — the OR scoreboard, DOMAIN §7); read-only **FHIR
  proxy** (`GET /fhir/...`); **command** endpoints
  (`POST /api/commands/{name}` → validate → publish → return command id).
- **SSE** `GET /api/stream` fanning out `wardsim.event.*` (framing + payloads per §17).
- **Health** `/healthz`,`/readyz` on `api` *and* `sim-engine` (§16.4).
- Publish **OpenAPI**; bodies match §17; contracts sourced from `shared/wardsim_contracts`.

**Acceptance:** a `curl`/script client selects the scenario, starts it, streams events via SSE,
observes `vendor_rep_delayed`, POSTs `assign_alternate_rep`, and watches `command.applied` +
`flag.cleared` — entirely over the API. *(Milestone: agents can act.)*
**Retires risk:** the agent read/subscribe/act contract; HTTP surface stability.

---

## Phase 8 — MCP Server
`Size: M` · `Depends on: 7`
**Goal:** zero-glue integration for MCP-based agents and the Red Hat kit.

**Tasks:**
- MCP server (`mcp` SDK) over **Streamable HTTP**, mounted at `/mcp` on the api pod (port 8000;
  ARCHITECTURE §4.4) — not stdio. A **façade over the same core services** REST uses, no
  duplicated logic. **Tools:** command set + sim controls. **Resources:** sim state, scenario
  catalog, FHIR reads. Surface the event stream as notifications/resources.
- Document connection details (URL/transport); provide a minimal example MCP client invocation
  (no agent).

**Acceptance:** an MCP client lists WardSim tools/resources, reads the appointment, and invokes
a command tool producing the same FHIR/event effects as the REST path.
**Retires risk:** multi-agent plug-and-play; REST/MCP parity.

---

## Phase 9 — Demo UI
`Size: L` · `Depends on: 7`
**Goal:** a presenter can drive and read the scenario from a browser.

**Tasks:**
- **9a — Medplum adapter spike (GATE):** confirm `@medplum/react` components render against the
  WardSim FHIR proxy via a thin client adapter. If coverage is inadequate, fall back to a light
  custom FHIR view *before* building further. (Retires the §15 adapter risk early.)
- React + Vite app (nginx-unprivileged pod); **sim controls** (start/stop/pause/resume/step,
  clock-speed slider, scenario picker + params, soft-reset button).
- **Timeline / event-log** view fed by SSE.
- **FHIR views** for `Patient`/`Appointment`/`Device`/schedule via the adapter (or fallback).

**Acceptance:** a user selects the knee scenario, starts it, watches the timeline reach
"rep delayed," inspects the records in the FHIR views, and resets — all from the UI.
*(Milestone: watchable demo.)*
**Retires risk:** Medplum-adapter viability; presenter UX.

---

## Phase 10 — Single-Host Deployment (Compose) & Reset
`Size: S–M` · `Depends on: 9`
**Goal:** the whole system comes up on one machine with one command, and resets easily.

**Tasks:**
- `deploy/compose/compose.yaml` for all six services with ports/service names and
  `depends_on: service_healthy` ordering (§16.3/16.4); named volumes.
- Wire **soft reset** to the UI button (API); document **hard reset** (`down -v`).

**Acceptance:** `podman compose up` (and `docker compose up`) yields a working end-to-end demo;
soft reset returns to baseline; documented hard reset clears all state.
**Retires risk:** single-host bring-up; reset UX.

---

## Phase 11 — OpenShift Deployment (Helm) & Persistence
`Size: L` · `Depends on: 10`
**Goal:** deployable on OpenShift with persisted, recoverable state.

**Tasks:**
- `deploy/helm/wardsim/`: one Deployment per component, Services, Route/Ingress for UI+API,
  PVCs for Postgres (and JetStream if enabled); liveness/readiness probes using
  `/healthz`,`/readyz`,`/fhir/metadata` (§16.4); values for image tags, clock factor, default
  scenario, resource limits.
- Mount `scenarios/` via ConfigMap/PVC so packs are addable without image rebuilds (§6).
- **Persistence/recovery test:** kill `sim-engine` mid-run; confirm recovery from `wardsim`.

**Acceptance:** `helm install` yields a working deployment on OpenShift; pods survive restart
with state intact; soft reset works without elevated privileges.
*(Milestone: deployable & resettable.)*
**Retires risk:** OpenShift readiness; persistence/recovery on cluster.

---

## Phase 12 — `wardsim-scenario` Authoring Skill
`Size: L` · `Depends on: 4 (dry-run needs 5)`
**Goal:** a Claude Code Skill that turns a clinical narrative into a **researched, documented,
validated** scenario pack — not just YAML, but a realistic, well-grounded scenario like the
knee pack.

*(Its own phase — significant effort. It depends on a stable schema/CLI and the worked example
from Phase 4, plus [`DOMAIN.md`](./DOMAIN.md) and [`FHIR.md`](./FHIR.md) as the quality bar. Its
true test is authoring the second scenario in Phase 13.)*

**Tasks:**
- Build via the `skill-creator` skill; place in `.claude/skills/wardsim-scenario/`.
- Bundle/reference: [`DOMAIN.md`](./DOMAIN.md) (the realism bar + disruption taxonomy + actor
  list), the [FHIR Guide](./FHIR.md) coding rules, the `terminology_lookup` helper, the scenario
  JSON Schema, FHIR R4 resource templates/snippets, and the verb/command catalogs (§6/§8).
- **Workflow it encodes:**
  1. **Gather** the narrative/intent.
  2. **Research the domain** — like the knee-scenario research behind `DOMAIN.md`: use
     `DOMAIN.md` first, then **web research** to ground realistic lead times, the actors
     involved, the true blocker/failure mode, real constraints, and the agent resolution space.
     **Capture cited sources.**
  3. **Write the scenario's documentation** — a `README.md` in the pack (modeled on `DOMAIN.md`
     §8/§10): narrative, domain grounding & realism notes, what it models vs. simplifies, the
     resolution space, the FHIR/verb/command mapping, and **sources**.
  4. **Look up & verify every code** (FHIR Guide §2/§4).
  5. **Generate** `scenario.yaml` + seed bundles (correct R4 shapes + `urn:uuid` linking) with
     domain-aware timeline, constraints, and command handlers.
  6. **Validate & dry-run** (`wardsim scenario validate`/`dry-run`) and iterate on failures.
  7. **Offer to extend `DOMAIN.md`** when the research surfaces broadly-useful domain knowledge
     (not scenario-specific), so the shared grounding compounds over time.
- **Smoke eval:** from a throwaway narrative, it produces a pack that passes `validate` +
  `dry-run` **and** includes a sourced `README.md` — without manual fixes. (Rigorous test: Phase 13.)

**Acceptance:** given a short narrative, the Skill produces a new pack that (a) passes `validate`
+ `dry-run`, (b) ships a researched, **source-cited** scenario `README.md` grounded in real
domain practice, and (c) is realistic enough that a domain reviewer finds the disruption and
resolution space credible. The engine has **no** dependency on the Skill.
**Retires risk:** authoring-effort/onboarding for non-FHIR-experts; **shallow/unrealistic
scenarios**; undocumented scenarios; Skill quality.

---

## Phase 13 — Second Scenario via the Skill (Extensibility + Skill Proof)
`Size: S–M` · `Depends on: 12`
**Goal:** prove *both* the framework's scenario-agnosticism *and* the Skill, by authoring the
second scenario **through the Skill** — the real test you wanted.

**Tasks:**
- Use the **Skill** to author a second pack (e.g. emergency add-on bumping the elective
  schedule) from a clinical narrative — including its **domain research, the sourced
  `README.md`**, `scenario.yaml` + seed bundles, reusing existing verbs/commands and adding
  genuinely new ones via handlers.
- Run it through `dry-run`, the API, and the UI unchanged.
- **Domain review:** a reviewer checks the generated `README.md` and behavior for realism (lead
  times, the true blocker, a credible resolution space) — not just that it runs.
- **Feed gaps back into the Skill:** any manual fix the Skill's output needed — code, docs, or
  realism — becomes a Skill fix (and, if a missing capability, an effect-verb/CLI improvement).
  Iterate until the Skill produces a runnable, documented, realistic pack unaided.

**Acceptance:** a second scenario, **authored via the Skill**, runs end-to-end through
engine/API/UI with **zero engine, API, or UI code changes** (pack handlers allowed); ships a
**researched, source-cited `README.md`**; passes a **domain-realism review**; and required no
manual correction of the Skill's final output.
**Retires risk:** the extensibility claim; hidden knee-scenario hard-coding; shallow/undocumented
scenarios; Skill real-world fitness.

---

## Phase 14 — Hardening, Docs & Release
`Size: M` · `Depends on: 11, 13`
**Goal:** make WardSim contributable and Starter-Kit-ready.

**Tasks:**
- Hardening: error handling, input validation, optional `WARDSIM_API_TOKEN` + CORS posture
  (§16.6), JetStream durability decision, structured logging + metrics (probes already in P11).
- Docs: README quickstart, **agent-integration guide** (REST/SSE/MCP + event & command
  reference), **scenario-authoring guide** (CLI path + Skill path), Starter-Kit alignment notes.
- Release hygiene: dependency/license inventory; tag a `v0.1.0`.

**Acceptance:** an external developer can stand up WardSim and integrate an agent using only the
docs; a contributor can author a scenario using only the authoring guide.
*(Milestone: contributable & extensible.)*
**Retires risk:** onboarding friction; production-readiness gaps.

---

## Cross-Cutting: Testing Strategy
- **Unit:** scenario loader, effect verbs, clock/state machine, command validation, FHIR mapping.
- **Terminology/coding:** every coded element in every scenario pack resolves on the terminology
  server (`terminology_lookup verify`) and passes HAPI `$validate` — gate this in CI (FHIR Guide §2/§4).
- **Integration:** engine ↔ HAPI (testcontainers/compose), engine ↔ NATS ↔ API.
- **Contract:** REST and MCP surfaces validated against `shared/wardsim_contracts`/OpenAPI.
- **Scenario/E2E:** scripted no-agent client drives each scenario through both resolved and
  unresolved outcomes; assert FHIR state + event stream.
- **Reproducibility:** same seed + command sequence ⇒ identical run.
- **Skill eval:** narrative → pack passes `validate`/`dry-run` unaided (Phase 13).

## Milestones

| # | Milestone | Phases |
|---|---|---|
| M1 | EHR alive & seeded | 0–2 |
| M2 | Scenario plays headless | 3–5 |
| M3 | Agents can act (bus + API + MCP) | 6–8 |
| M4 | Watchable demo (UI) | 9 |
| M5 | Deployable & resettable (compose + OpenShift) | 10–11 |
| M6 | Extensible & contributable (2nd scenario + Skill + docs) | 12–14 |

## Completed: CareTeam-based Coordination

**Motivation:** Agents resolving OR disruptions need to know who the coordinator is for a
surgical case. Currently, the charge nurse is implicit (derived from the schedule alternation)
and not explicitly linked to individual cases. Adding a `CareTeam` resource per case would make
the coordinator discoverable and let agents route notifications correctly. See DOMAIN.md §5 and
ARCHITECTURE.md §5a.

**Scope (estimated S–M):**
1. **Seed enhancement:** Generate a `CareTeam` resource per surgical case in `schedule_live.py`,
   with the charge nurse as coordinator (SNOMED `768820003`), plus the surgical team members.
   Label as `careteam_case_{i}`.
2. **MCP tool:** Add `get_care_team(appointment_id)` that reads the CareTeam for a case and
   returns the coordinator and team members with roles.
3. **Timeline integration:** Disruption events (nurse sick call, vendor delay) could reference
   the CareTeam coordinator as the notification recipient instead of broadcasting.
4. **Scenario update:** Update `perioperative_short` to use CareTeam-based coordination in the
   nurse-sick-call disruption flow.

**Status:** Implemented. All four scenarios generate CareTeam resources. The `get_care_team` MCP
tool is available. Coordinator defaults to the charge nurse on duty; scenarios can override.

**Not yet implemented:** Discharge coordination (different role, floor-based, not OR-centric).
Could be a future enhancement for scenarios that model the full patient journey post-surgery.

---

## Completed: UI Improvements — Timeline Default Date, Dashboard Metrics & Disruptions

### 1. OR Timeline defaults to the sim clock's current day (S) ✅

**Current:** `OrTimeline` defaults to `earliestStart` — the earliest appointment in the data.
For multi-week scenarios this is always the first day of the schedule, not today's OR day.

**Change:** Use the sim clock (`get_sim_clock` → `simTime`) to determine the default visible
date. When `visibleStart` is null (initial load), set it to the start-of-day-at-6am of the
sim clock's current date, not the earliest appointment. The "Today" button should also use
sim time, not wall clock `new Date()`.

**Files:** `ui/src/scheduling/OrTimeline.tsx` (use `useClock()` or `useSimContext().clock`),
`ui/src/pages/SchedulingPage.tsx` (pass sim time for initial default).

### 2. Dashboard: show cases in trouble (M) ✅

**Current:** The dashboard shows the event timeline, metrics bar, and optional metrics charts.
Active flags (disruptions) are not surfaced — agents see them via NATS but operators looking
at the dashboard don't know which cases are in trouble.

**Change:** Add an "Active Disruptions" panel to the dashboard that queries FHIR for active
Flag resources (`GET /fhir/Flag?status=active`) and displays them as alert cards. Each card
shows:
- Flag code (e.g., "nurse-unavailable-or2")
- Flag text (the disruption description)
- Patient name (from the flag's subject reference)
- Link to the affected appointment/patient chart

The panel should update on `dataVersion` changes (since flags are raised/cleared during the
sim) and disappear when no active flags exist.

**Files:** New component `ui/src/components/ActiveDisruptions.tsx`, integrated into
`ui/src/pages/DashboardPage.tsx`. Uses `useFhirSearchParams` to query flags.

### 3. Dashboard: auto-show metrics charts (M) ✅

**Current:** `MetricsCharts` and `MetricsBar` display data from the sim engine's
`MetricsComputer`, but several values are null or zero until the engine computes them.
The charts don't appear until the user clicks "Show charts" and may show empty series.

**Changes:**
- **OR Usage (utilization %):** Compute from FHIR appointment data — ratio of booked/arrived
  time to total available schedule time per OR per day. Query appointments with status
  booked/arrived/fulfilled and compare to the schedule's planning horizon. Show as a
  percentage per OR room, updating as appointments transition to fulfilled.
- **Avg Turnover Time:** Compute from sequential appointments in the same OR — gap between
  one appointment's end and the next's start. Requires fulfilled appointments with accurate
  start/end times. Show as minutes, updating after each case completes.
- **Cancellations:** Count appointments with status=cancelled. Already tracked by
  `MetricsComputer` but the chart should populate as soon as any cancellation occurs, not
  wait for a full metrics snapshot.
- **Auto-show:** Remove the "Show charts" toggle. Show the charts section automatically once
  any case has completed (at least one appointment with status=fulfilled).

**Files:** `ui/src/components/MetricsCharts.tsx` (compute from FHIR data or enhanced
metrics), `ui/src/components/MetricsBar.tsx` (update display logic),
`ui/src/pages/DashboardPage.tsx` (auto-show logic).

**Data source decision:** The sim engine's `MetricsComputer` already tracks some of these.
The choice is whether to enhance the engine-side metrics (pushed via `metrics.updated`
events) or compute client-side from FHIR data. Engine-side is more efficient; client-side
is more flexible and works even when replaying a completed scenario. Recommend enhancing the
engine-side `MetricsComputer` to emit utilization and turnover metrics, and have the UI
consume them.

---

## Definition of Done (project)
- Knee-replacement scenario runs end-to-end, driven purely through the agent API (REST/SSE/MCP),
  with all clinical/operational state in FHIR.
- One-command local deploy (Podman/Docker) and Helm deploy on OpenShift; state persists across
  restarts; soft reset from the UI.
- Fully open-source dependency set; Apache-2.0 licensing and notices complete.
- A second scenario, plus the authoring CLI and Skill, demonstrate extensibility without engine changes.
