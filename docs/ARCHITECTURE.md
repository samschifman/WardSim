# WardSim — Architecture

> **This document describes WardSim v0.5, which was retired in phase H22 (December 2026).**
> The scenario engine, the command catalogue, MCP, the scorecards and the scenario packs it
> describes no longer exist in this repository; they are preserved at the git tag `v0.5.0`.
> What is built now is described in [`docs/full-hospital/ARCHITECTURE.md`](./full-hospital/ARCHITECTURE.md)
> and [`docs/full-hospital/DEVELOPMENT_PLAN.md`](./full-hospital/DEVELOPMENT_PLAN.md). Kept for history.

> A hospital simulator that plays the role of a hospital and its participants, so that
> **multi-agent systems** can interact with a realistic, FHIR-backed environment.
> WardSim contains **no agents and no AI** — it is the world the agents act upon.

- **Status:** Proposed (reviewed with stakeholder, 2026-05-29)
- **License:** Apache-2.0 (matches Red Hat `agentic-starter-kits`)
- **Audience:** Implementers of WardSim and authors of the multi-agent demos that drive it.
- **Companion docs:** [`DEVELOPMENT_PLAN.md`](./DEVELOPMENT_PLAN.md) (build phases),
  [`FHIR.md`](./FHIR.md) (FHIR/coding reference), and **[`DOMAIN.md`](./DOMAIN.md)** — hospital &
  OR operations grounding. **Read `DOMAIN.md` before authoring scenarios**: it explains what
  makes a scenario realistic and assesses what WardSim must model to be convincing (§10 there).

---

## 1. Goals & Non-Goals

### Goals
- Simulate a hospital environment (initially **Operating Room management**) that external
  agents can **read from, subscribe to, and act upon**.
- Store as much state as possible in a real **FHIR** EHR (HAPI FHIR).
- Play out a **scripted-yet-reactive scenario** over a controllable simulation clock.
- Expose a clean **agent-facing API** (REST + SSE + MCP) plus a **demo UI**.
- Be **easy to start, stop, and reset**, runnable on a single machine (Podman/Docker)
  and on **OpenShift** (Helm, separate pods, persisted state).
- Be **scenario-pluggable** — the knee-replacement story is scenario #1 of many.

### Non-Goals
- No agents, LLMs, or orchestration logic live here. WardSim is the *simulated hospital*.
- Not a production EHR or a clinically validated system. It is a demo/simulation layer.
- Not a full FHIR UI — the UI shows enough to make the scenario legible.

---

## 2. Guiding Principles & Constraints

1. **Fully open source.** Every component, library, and base image must be OSI-approved
   open source. (See §13.)
2. **FHIR-first.** If a fact can be represented as a FHIR R4 resource, it lives in the EHR.
   Only simulation *meta-state* (scenario script, clock, sim event log) lives outside FHIR.
3. **Agents are first-class but external.** The system is designed around a stable
   read / subscribe / act contract; agents are interchangeable clients.
4. **Reactive simulation.** The scenario script defines what *would* happen; agent actions
   change what *does* happen.
5. **Resettable & reproducible.** A run can be reset to a known seed quickly, from the UI.
6. **Cloud-native, single-host friendly.** Same images run under `podman compose` and on
   OpenShift via Helm, one component per pod, state on PersistentVolumes.
7. **Starter-Kit ready.** Structure, licensing, and conventions align with Red Hat's
   `agentic-starter-kits` so WardSim can be contributed there later.

---

## 3. High-Level Architecture

```
                         ┌──────────────────────────────────────────────┐
                         │                  Agents (external)            │
                         │     LangGraph / CrewAI / ADK / custom …        │
                         └───────┬───────────────┬─────────────┬─────────┘
                          REST   │      SSE       │     MCP     │
                                 ▼               ▼             ▼
   ┌───────────────┐    ┌────────────────────────────────────────────────┐
   │  Demo UI      │◄──►│              API Layer  (pod)                    │
   │  React + Vite │REST│  FastAPI:  REST  ·  SSE stream  ·  MCP server    │
   │  + Medplum    │ SSE│  - reads (FHIR proxy + sim state)                │
   │  components   │    │  - commands (validate → publish)                 │
   └───────────────┘    │  - fan-out events to SSE & MCP notifications     │
                         └───────┬───────────────────────────▲────────────┘
                                 │ commands (request/reply)    │ events (pub/sub)
                                 ▼                             │
                         ┌────────────────────────────────────┴────────────┐
                         │              NATS  (pod)  — message bus           │
                         │   subjects: wardsim.cmd.*   wardsim.event.*       │
                         └───────┬───────────────────────────▲──────────────┘
                          commands│                            │events
                                 ▼                             │
   ┌───────────────────────────────────────────────────────────────────────┐
   │                    Simulation Engine  (pod)                             │
   │   Python + SimPy RealtimeEnvironment                                    │
   │   - simulation clock (scaled real-time, pause, step)                    │
   │   - scenario loader & timeline (declarative scenario packs)             │
   │   - external command intake (thread-safe queue)                         │
   │   - reads/writes clinical & operational state as FHIR                   │
   │   - persists sim meta-state (clock, log) for crash recovery             │
   └───────┬───────────────────────────────────────────────┬────────────────┘
           │ FHIR REST (R4)                                  │ sim meta-state
           ▼                                                 ▼
   ┌───────────────────────┐                       ┌─────────────────────────┐
   │  HAPI FHIR Server (pod)│──────────────────────►│  PostgreSQL (pod, PVC)   │
   │  EHR — FHIR R4 JPA     │   JDBC                 │  - hapi  (FHIR data)     │
   └───────────────────────┘                        │  - wardsim (sim state)   │
                                                     └─────────────────────────┘
```

### Pods (one component each, per stakeholder decision)
| Pod | Tech | Responsibility |
|-----|------|----------------|
| `hapi-fhir` | HAPI FHIR (Java) | The EHR. FHIR R4 REST API + JPA persistence. |
| `postgres` | PostgreSQL | Durable store for HAPI (`hapi` db) and sim meta-state (`wardsim` db). |
| `sim-engine` | Python + SimPy | Runs the clock and scenario; reads/writes FHIR; emits events. |
| `nats` | NATS | Internal message bus between sim-engine and api. |
| `api` | Python + FastAPI | Agent/UI-facing REST, SSE, and MCP. |
| `ui` | React + Vite (served by nginx) | Demo & FHIR-viewing front end. |

---

## 4. Components in Detail

### 4.1 EHR — HAPI FHIR + PostgreSQL
- **Image:** official `hapiproject/hapi` (Apache-2.0), FHIR **R4**.
- **Persistence:** JPA on PostgreSQL (`hapi` database) on a PVC.
- **Role:** the single source of truth for everything clinically/operationally modelable
  in FHIR. The sim-engine seeds it at scenario start and mutates it as the scenario plays.
- **Access:** sim-engine writes via FHIR REST; API layer offers a **read-only FHIR proxy**
  so agents and the UI can query records natively (`GET /fhir/...`).
- **Configuration of note:** enable `$expunge` / partition or scripted delete to support
  fast reset; disable validation strictness as needed for demo seed data.
- **FHIR specifics** — code verification, terminology server, seeding, validation — follow the
  **[FHIR Guide](./FHIR.md)**.

### 4.2 Simulation Engine — SimPy
- **Library:** [SimPy](https://simpy.readthedocs.io) (MIT). Chosen as the event engine that
  "plays out" the scenario. See §7 for the clock model and §12 for the external-event pattern.
- **Responsibilities:**
  - Own the **simulation clock** and advance scenario time.
  - Load a **scenario pack** (§6) and schedule its timeline of events.
  - Apply scheduled events and **agent commands** to FHIR (and to sim meta-state).
  - Publish every state change as an **event** to NATS.
  - Persist sim meta-state (clock position, run status, event log, RNG seed) to the
    `wardsim` Postgres database so a restart resumes/recovers a run.
- **Why SimPy is suitable (and the one caveat):** SimPy's `RealtimeEnvironment` syncs sim
  time to wall-clock with a configurable `factor`, which is exactly what a watchable,
  fast-forwardable demo needs. Its only gap is that it is single-threaded and not built for
  *external* event injection. We solve this with the standard pattern (§12): run the SimPy
  loop in its own thread/task and feed agent commands through a thread-safe queue, with a
  lightweight "heartbeat" process that keeps the loop responsive to injected commands.
  No heavier engine is warranted.

### 4.3 Message Bus — NATS
- **Why a bus:** the stakeholder chose **separate sim-engine and API pods**, so they need a
  decoupled channel. NATS (Apache-2.0, CNCF) is lightweight and gives us both patterns:
  - **Commands** (API → sim): `wardsim.cmd.<command>` via **request/reply** (API gets an
    accept/reject + correlation id back).
  - **Events** (sim → API and any subscriber): `wardsim.event.<type>` via **pub/sub**.
- **Optional durability:** NATS **JetStream** can retain the event stream so a reconnecting
  UI/agent can replay missed events and so the sim log survives restarts. (Phase-gated; see
  development plan.)

### 4.4 API Layer — FastAPI
The single externally-exposed surface. Three coordinated interfaces over the same core:

1. **REST** (`/api/...`)
   - Reads: `GET /api/sim/state`, `/api/sim/clock`, `/api/scenarios`, `/api/events?since=…`,
     `/api/sim/metrics` (the OR "scoreboard" — on-time start, cancellation, utilization,
     turnover, run score, case outcomes; see DOMAIN §7/§7b),
     `/api/sim/scorecards?scenario=…&limit=…` (run-to-run comparison; §7b)
   - FHIR proxy (read-only): `GET /fhir/...` forwarded to HAPI.
   - Control: `POST /api/sim/{start|stop|pause|resume|step|reset}`,
     `POST /api/sim/clock` (set speed factor), `POST /api/sim/scenario` (select + params).
   - Commands (agent actions): `POST /api/commands/{name}` (e.g. reschedule appointment,
     assign staff, request alternate rep, swap procedure into a slot). Validated, then
     published to NATS; returns a command id whose result arrives on the event stream.
2. **SSE** (`GET /api/stream`) — server-sent event feed of `wardsim.event.*`, the primary
   "listen for updates" channel for UI and agents. (WebSocket is a possible later add;
   SSE is simpler and sufficient for one-directional update streaming.)
3. **MCP server** — exposes the same reads and commands as **MCP tools/resources** so
   agents (and the Red Hat kit) can plug in with zero glue. Event stream surfaces as MCP
   notifications/resources. The MCP layer is a thin façade over the same internal services
   that REST uses — no duplicated business logic.
   - **Transport:** **Streamable HTTP** (the `mcp` SDK's network transport), mounted at `/mcp`
     on the api pod (port 8000) — **not** stdio, since agents connect over the network.

### 4.5 Demo UI — React + Medplum components
- **Stack:** React + Vite, served by nginx in its own pod.
- **FHIR viewing:** `@medplum/react` components (Apache-2.0) for resource tables/displays,
  pointed at WardSim's FHIR proxy via a **thin client adapter** (Medplum components assume a
  Medplum client; the adapter maps their data-fetch calls onto HAPI's FHIR REST endpoints).
- **Scenario controls:** start / stop / pause / resume / step / reset, scenario picker +
  parameters, clock-speed control, and a **timeline / event log** view fed by SSE.
- **Goal:** make the scenario legible and let a presenter drive it — not a full EHR UI.

---

## 5. Data Model — FHIR Mapping

The strategy is **FHIR-first**: model everything possible as FHIR R4 resources in HAPI. This
section maps **domain concepts → resources**. For the FHIR *mechanics* — version, **how to get
codes right**, the terminology-server strategy, per-field code systems, bundle/seeding
conventions, and validation — see the dedicated **[FHIR Guide](./FHIR.md)**, which is the
authoritative FHIR reference for the project.

| Domain concept | FHIR R4 resource(s) |
|---|---|
| Patient & demographics | `Patient` |
| Diagnosis (e.g. knee osteoarthritis) | `Condition` |
| Planned/performed operation | `ServiceRequest` (order) → `Procedure` (performed) |
| Procedure plan / requirements | `PlanDefinition`, `ActivityDefinition` |
| Vitals / labs / pre-op assessment | `Observation` |
| Allergies | `AllergyIntolerance` |
| Medications | `MedicationRequest`, `MedicationStatement` |
| OR (the room) & locations | `Location` |
| OR service / capability | `HealthcareService` |
| OR schedule | `Schedule` + `Slot` |
| Booked operation | `Appointment` → `Encounter` (when underway) |
| Staff (surgeon, nurse, anesthetist) | `Practitioner` + `PractitionerRole` |
| Vendor rep (prosthetics company) | `Practitioner`/`RelatedPerson` + `Organization` |
| Implant / instrument kit (the prosthesis) | `Device` (instance) + `DeviceDefinition` (catalog) |
| Supply needs | `SupplyRequest`, `SupplyDelivery` |
| Notifications (e.g. "rep delayed") | `Communication`, `CommunicationRequest` |
| Work items / follow-ups for agents | `Task` |
| Alerts / attention flags | `Flag` |

**Modeling depth matters.** [`DOMAIN.md`](./DOMAIN.md) (§5, §9, §10) shows the demo's real
blocker is the **implant/loaner-instrument + sterilization supply chain**, not just an absent
person. Model the implant/loaner set as `Device`/`DeviceDefinition` with **status + location +
ready-time** and a sterilization lead time; give `Slot`s a **block owner**; and include the
**coordinator/charge-nurse, anesthesia, and SPD** actors as `PractitionerRole`s. These are
scenario-data choices, not new architecture — see DOMAIN §9 for the full cheat-sheet.

**Lives outside FHIR (sim meta-state, in `wardsim` Postgres):** scenario definitions, the
simulation clock/run status, the ordered sim event log, RNG seed, command audit, and the
**observable OR metrics** (§8, DOMAIN §7). These are *about the simulation*, not clinical facts,
so they don't belong in the EHR.

### §5a. CareTeam-based coordination model (implemented)

Each surgical case has a `CareTeam` resource linking the coordinator (charge nurse) and the
surgical team. This makes the coordinator discoverable by agents via the `get_care_team` MCP
tool.

**Implementation:**

1. **Add a `CareTeam` resource per surgical case** during seed generation, with participants:
   - Coordinator (charge nurse or designated coordinator) — role code SNOMED `768820003`
     ("Care coordinator")
   - Surgeon — role code `223366009` ("Healthcare professional")
   - Anesthesia provider
   - Circulating nurse
   - Scrub technician

2. **Link `CareTeam` to the `Encounter`** via `Encounter.participant` or a reference from
   the CareTeam to the Encounter's subject.

3. **Add an MCP query tool** `get_care_team(appointment_id)` that returns the CareTeam for a
   case, making the coordinator discoverable by agents.

4. **Route disruption notifications** to the coordinator. When a `flag.raised` event fires,
   the flag's subject links to the patient, the patient links to the appointment, and the
   appointment links to the CareTeam. Agents can follow this chain to find who to notify.

**Why `CareTeam` instead of another `Appointment.participant`:** FHIR `CareTeam` is designed
for exactly this — a group of practitioners responsible for a patient's care with explicit
roles. It persists across encounters and supports role-based queries. Adding a coordinator as
just another appointment participant conflates scheduling (who is in the OR) with coordination
(who manages the case).

**Implementation status:** Complete. All four scenarios generate `CareTeam` resources. The
`get_care_team` MCP tool queries the CareTeam for any appointment. See DOMAIN.md §5 for
domain grounding.

---

## 6. Scenario Framework

WardSim is scenario-pluggable. A **scenario pack** is a self-contained, declarative bundle:

```
scenarios/
  knee_replacement/
    scenario.yaml          # metadata, parameters, schedule of events, branch hooks
    README.md              # scenario + domain documentation (narrative, realism notes, sources)
    seed/                  # initial FHIR resources (Bundle(s)) to load at start
      patient.json
      schedule.json
      staff.json
      devices.json
      ...
    handlers/              # optional Python hooks for event logic & command effects
      __init__.py
```

`scenario.yaml` (illustrative shape):
```yaml
id: knee_replacement
name: Total Knee Replacement — Vendor Rep Delay
description: >
  A patient is scheduled for a total knee replacement. The night before, the
  prosthetics vendor rep is delayed by weather, jeopardizing the operation.
parameters:
  - { key: rep_delay_hours, type: int, default: 14, min: 1, max: 48 }
  - { key: surgery_time, type: datetime, default: "2026-06-02T08:00:00" }
seed:
  bundles: [seed/patient.json, seed/schedule.json, seed/staff.json, seed/devices.json]
anchor: surgery_time         # the T-0 reference point (a parameter above)
timeline:                    # offsets are relative to `anchor`; "T-Nd"/"T-Nh" = N days/hours BEFORE anchor
  - { at: "T-7d", event: pre_op_assessment_completed }
  - { at: "T-2d", event: surgical_team_confirmed }
  - { at: "T-1d", event: vendor_rep_delayed, effect: emit_communication }  # inciting incident → Communication + Flag + Task
  - { at: "T-0",  event: scheduled_surgery_start }                         # fires only if not resolved/rescheduled
branches:                    # declarative command → effect-verb mappings (simple cases)
  - { on_command: reschedule_appointment, effect: move_slot_and_cancel_default_start }
  - { on_command: assign_alternate_rep,   effect: clear_blocking_flag }
```

**Contract a scenario pack must satisfy** (so the engine stays scenario-agnostic):
- Declare metadata + tunable **parameters** (surfaced in the UI).
- Declare an **`anchor`** parameter — the absolute datetime that `T-0` maps to. All timeline
  offsets (`T-Nd`, `T-Nh`, `T-Nm`) are computed *backward* from the anchor. At run start the
  simulation clock is set to the **earliest** timeline offset (here `T-7d`) and advances toward
  (and just past) the anchor. All datetimes are **UTC, ISO-8601**.
- Provide **seed FHIR bundles** loaded at start.
- Provide a **timeline** of events with effects expressed as engine-recognized **effect verbs**.
  The initial verb catalog (extensible per scenario via handlers):
  | Verb | Effect |
  |---|---|
  | `create_resource` / `update_resource` | Create/patch a FHIR resource. |
  | `set_appointment_status` | Change an `Appointment.status` (e.g. `booked`→`cancelled`). |
  | `emit_communication` | Create a FHIR `Communication` (the "rep delayed" message). |
  | `raise_flag` / `clear_flag` | Create/resolve a FHIR `Flag` on a subject. |
  | `open_task` / `close_task` | Create/close a FHIR `Task`. |
  | `mark_device_unavailable` / `mark_device_available` | Toggle a `Device.status`. |
  | `transition_run_state` | Move the run to a terminal/branch state (e.g. surgery cancelled). |
- Optionally provide **handlers** for richer effects and for mapping **commands → state
  changes** (the reactive part). Each handler maps a command name to the effect verbs it applies.
- Provide a **`README.md`** documenting the scenario *and its domain* — modeled on
  [`DOMAIN.md`](./DOMAIN.md) (§8/§10): the narrative, the real-world grounding (lead times,
  actors, the true blocker, constraints, agent resolution space), what it models vs. simplifies,
  the FHIR/verb/command mapping, and **cited sources** from domain research. A pack without this
  is incomplete — an undocumented or unresearched scenario tends to be a shallow one.
- When a scenario models a specific facility (hospital, clinic), include a **facility description
  document** (e.g. `hospital.md`) describing the organizations, locations, departments, and
  practitioners involved. This provides context for understanding the OR environment, staffing
  model, and operational constraints. Reference it from the `README.md`.

> **`branches` — declarative vs built-in handlers.** A branch maps a command to either
> declarative effects (simple, no code) or a built-in handler via ``builtin:handle_name``
> (for logic like participant replacement, flag clearing, deadline validation). All command
> handlers live in ``wardsim_sim/builtin_handlers.py`` — scenarios provide data, the engine
> provides functionality. All commands work in all scenarios.

### Authoring & modifying scenarios
Scenarios are **pure data + config** with no scenario-specific code. Seed bundles and timelines
provide the FHIR resources and event schedule; branches reference built-in handlers.
Design goals for authoring ergonomics:

- **Discovery & hot-add:** the engine enumerates `scenarios/<id>/` at startup; `scenarios/` is
  **mounted as a volume (compose) / ConfigMap or PVC (Helm)**, so adding or editing a pack
  needs **no image rebuild and no engine code change**. New packs become selectable via
  `POST /api/sim/scenario` and the UI picker.
- **`scenario.yaml` is schema-validated.** A published **JSON Schema** (in
  `shared/wardsim_contracts`) defines the file, so editors get completion and errors are caught
  before a run. Effect verbs and command names are validated against the catalogs (§6, §8).
- **Authoring CLI** (in `sim-engine`, no AI required):
  - `wardsim scenario new <id>` — scaffold a pack (`scenario.yaml` + `seed/` templates).
  - `wardsim scenario validate <id>` — validate the yaml against the schema **and** load the
    seed bundles into a throwaway HAPI to confirm every `urn:uuid` reference resolves.
  - `wardsim scenario dry-run <id>` — play the timeline headless (no bus/UI) and print the
    event sequence and final run state.
- **Optional Claude Code Skill** (`.claude/skills/wardsim-scenario/`, ships with the repo):
  an authoring aid that turns a clinical narrative into a *researched, documented, validated*
  pack. Its workflow: **research the domain** (consult `DOMAIN.md`, then do web research like the
  knee-scenario work behind it — realistic lead times, actors, the true blocker, constraints,
  resolution space, **with sources**) → write the pack's `README.md` → look up & verify codes
  (`FHIR.md`) → generate `scenario.yaml` + seed bundles → `validate`/`dry-run` and iterate. It
  is an **authoring convenience only**; the engine has no dependency on it. (See development
  plan, Phase 12.)
- **Modifying** an existing scenario is the same loop: edit the yaml/seed, re-`validate`,
  re-`dry-run`. No need to touch a scenario while it is running (out of scope by design).

### Scenario #1 walkthrough (knee replacement, rep delayed)
*(Domain-grounded version with realistic lead times, the supply-chain blocker, and the full
agent resolution space is in [`DOMAIN.md`](./DOMAIN.md) §8 — author the pack from that.)*
1. **Seed:** patient + knee `Condition`, OR `Schedule`/`Slot` with an `Appointment`, surgical
   `Practitioner`/`PractitionerRole`s, prosthesis `Device`/`DeviceDefinition`, vendor
   `Organization`, `PlanDefinition` for the procedure.
2. **Lead-up events:** pre-op assessment `Observation`s, team confirmation `Task`s — normal flow.
3. **Inciting incident (T-1d):** `vendor_rep_delayed` → engine creates a `Communication`
   ("rep delayed by weather"), raises a `Flag` on the `Appointment`, opens a `Task`. Event
   published to NATS → SSE → agents see it. **The real blocker** is the loaner instrument/implant
   set missing the SPD sterilization window (DOMAIN §5/§8) — not merely an absent person — so the
   case is a hard stop unless sterile, correct instruments + the implant size range are secured.
4. **Agent resolution (reactive):** agents call commands — e.g. `assign_alternate_rep`,
   `reschedule_appointment`, `swap_procedure_into_slot`. Each command mutates FHIR and may
   clear the blocking flag / cancel the default surgery-start event.
5. **Outcome:** if unresolved by T-0, the default `scheduled_surgery_start` fires into a
   failure/cancellation state; if resolved, the operation proceeds (or is rescheduled).

---

## 7. Simulation Clock & Control Semantics

Per the stakeholder decision: **scaled real-time + pause + manual step.**

- **Engine:** SimPy `RealtimeEnvironment` with a configurable **speed `factor`**
  (seconds of simulated time per 1 real second) for watchable, fast-forwardable runs.
- **Speed presets** — the UI presents human-readable presets; the API uses the underlying
  numeric factor. Default is "1 sec = 1 min" (factor 60).

  | UI label | Factor | Effect |
  |----------|--------|--------|
  | Real-time | 1 | 1:1 wall-clock pacing |
  | 1 sec = 1 min | 60 | Default — watch events closely |
  | 1 sec = 5 min | 300 | Follow a shift hour-by-hour |
  | 1 sec = 15 min | 900 | Fast-forward through hours |
  | 1 sec = 1 hour | 3,600 | Skip through a day |
  | 1 sec = 4 hours | 14,400 | Fast-forward a full day |
  | 1 sec = 12 hours | 43,200 | Cover multiple days quickly |
  | 1 sec = 1 day | 86,400 | Multi-day overview |
  | 1 sec = 2 days | 172,800 | Quick week overview |
  | 1 sec = 1 week | 604,800 | Full scenario in seconds |

- **Controls** (exposed via API/UI): `start`, `stop`, `pause`, `resume`, **`step`**
  (advance to the next scheduled event), and **set speed** (change factor live).
- **Run states:** `IDLE → SEEDING → RUNNING ⇄ PAUSED → (COMPLETED | STOPPED)`; `reset`
  returns to `IDLE`. **Scenario selection and parameters are only settable in `IDLE`** (before
  `start`); changing them mid-run requires a `reset` first.
- **Determinism:** a fixed RNG seed (persisted) makes a run reproducible given the same
  scenario, parameters, and command sequence.
- **Clock control is operator-only.** Agents are *external participants* in the simulated
  world — they cannot start/stop/pause/step the clock or change its speed, just as they
  cannot change the laws of physics inside the simulation. The clock is driven solely by the
  human operator (UI) / scenario configuration. Agents only **act within** time as it
  unfolds. Clock controls are therefore **not** part of the agent-facing command set; they
  live behind operator/control endpoints only.

---

## 8. Agent Interaction Model

Three interfaces, one core. Typical loop:

1. **Discover/read** — agent reads sim state (`GET /api/sim/state`) and records
   (`GET /fhir/Appointment?...`), or via MCP resources.
2. **Subscribe** — agent connects to `GET /api/stream` (SSE) or MCP notifications and waits
   for `wardsim.event.vendor_rep_delayed`.
3. **Act** — agent issues a command (`POST /api/commands/assign_alternate_rep` or the MCP
   tool). API validates → publishes to `wardsim.cmd.*` → sim-engine applies it to FHIR →
   emits resulting events → agent observes the outcome on the stream.

Commands are **declarative and validated**; the engine, not the agent, mutates FHIR. This
keeps the simulation authoritative and auditable (every command is logged in `wardsim`).

**Scope of agent commands:** agents may only take actions a real-world participant could take
*within* the hospital (reschedule, reassign staff, source an alternate rep, swap a procedure
into a slot, send communications, etc.). They **cannot** control the simulation itself — no
clock control, no scenario selection, no reset. Those are operator-only controls (§7), keeping
agents as external actors who work the problem rather than rewrite the world.

### Command catalog (initial — scenario #1)
Commands are named verbs with a JSON body. The engine validates against these before applying.

| Command | Body (params) | Effect |
|---|---|---|
| `reschedule_appointment` | `{ appointmentId, newSlotId }` | Move the operation to another `Slot`; cancels the default `scheduled_surgery_start`. |
| `assign_alternate_rep` | `{ appointmentId, practitionerId?, organizationId? }` | Attach an alternate vendor rep; clears the blocking `Flag`. Both targets optional — the handler resolves from the appointment alone. |
| `swap_procedure_into_slot` | `{ slotId, appointmentId }` | Place a different ready operation into the freed slot. |
| `assign_staff` | `{ appointmentId, practitionerRoleId }` | Add/replace a staff `PractitionerRole` participant. |
| `send_communication` | `{ recipientRef, payload }` | Emit a `Communication` from an agent actor. |
| `cancel_appointment` | `{ appointmentId, reason }` | Set `Appointment.status = cancelled`. |

Validation rejects (→ `command.rejected`) when referenced resources don't exist, a slot is
already busy, or the command is illegal for the current run state. New scenarios extend this
catalog via their handlers; the **shape** (named verb + validated JSON body) is constant.

### Event taxonomy (initial)
- **Lifecycle:** `sim.started`, `sim.paused`, `sim.resumed`, `sim.stepped`, `sim.completed`, `sim.reset`.
- **Clinical/operational:** `appointment.created/updated/cancelled/rescheduled`, `staff.assigned`,
  `device.unavailable`, `supply.delayed`, `instruments.unsterilized`, `communication.received`,
  `task.created/closed`, `flag.raised/cleared`.
- **Metrics:** `metrics.updated` (recomputed OR scoreboard — DOMAIN §7).
- **Command results:** `command.accepted`, `command.rejected`, `command.applied`.

`appointment.rescheduled` is emitted for the cancel-then-rebook performed by
`reschedule_appointment`; its payload carries both sides (`original`, `newAppointment`,
`newStart`, `newEnd`, `reason: "rescheduled"`). A plain `appointment.cancelled` is reserved
for genuine cancellations (scripted timeline cancels or the `cancel_appointment` command), so
consumers can distinguish a resolution from a new disruption by event type alone. Internally,
a `set_appointment_status` effect with `reason: rescheduled` maps to this event and is excluded
from the cancellation metrics; scenario authors should only set that reason when the cancel
genuinely replaces an appointment.

Every event carries: `id`, `simTime`, `wallTime`, `type`, `payload` (incl. FHIR refs), and
`causedBy` (scheduled timeline vs. command id).

---

## 9. Persistence & Reset Strategy

**Persistence (survive failures):**
- HAPI FHIR data → `hapi` database on a Postgres PVC.
- Sim meta-state (clock position, run status, event log, seed, command audit) → `wardsim`
  database on the same PVC. (Optionally NATS JetStream for event replay.)
- On restart, sim-engine reads `wardsim` to recover the current run state.

**Reset (fast, from the UI):**
- **Soft reset** (default, one click): `POST /api/sim/reset` → sim-engine stops the run,
  clears sim meta-state, and re-seeds FHIR to the chosen scenario's baseline (scripted
  delete/`$expunge` + reload of seed bundles). Fast; no redeploy.
- **Hard reset** (clean slate): tear down and recreate the data volumes —
  `podman compose down -v && podman compose up` locally, or `helm uninstall && helm install`
  (or delete the PVCs) on OpenShift. Documented for when soft reset isn't enough.

---

## 10. Deployment

**Single machine (preferred: Podman; Docker supported):**
- `deploy/compose/compose.yaml` brings up all six services with a single command
  (`podman compose up` / `docker compose up`). Named volumes for Postgres.

**OpenShift / Kubernetes:**
- `deploy/helm/wardsim/` Helm chart, **one Deployment per component**, Services for
  internal wiring, a Route/Ingress for UI + API, and **PersistentVolumeClaims** for Postgres
  (and JetStream if enabled). Values cover image tags, the speed `factor`, the default
  scenario, and resource limits.
- **Reset on OpenShift:** soft reset via the API (no privileges needed); hard reset via
  `helm uninstall`/reinstall or PVC deletion. (A guarded "redeploy" action can be wired to
  the UI later via a Job/Service Account if desired.)

**Config:** 12-factor env vars (FHIR base URL, NATS URL, Postgres DSN, default scenario,
clock factor). No secrets in images.

---

## 11. Repository Structure (proposed)

```
WardSim/
├── LICENSE                      # Apache-2.0
├── NOTICE
├── README.md                    # quickstart + doc index (Phase 0/14)
├── Makefile                     # common dev/test/lint/up targets
├── .github/workflows/           # CI: lint, type-check, test, license & terminology checks
├── .claude/
│   └── skills/
│       └── wardsim-scenario/    # authoring Skill — ships with the repo (Phase 12)
├── docs/
│   ├── ARCHITECTURE.md          # this file
│   ├── DEVELOPMENT_PLAN.md
│   ├── FHIR.md                  # authoritative FHIR reference
│   └── DOMAIN.md                # hospital & OR operations grounding
├── services/
│   ├── sim-engine/              # Python + SimPy
│   │   ├── wardsim_sim/         # clock, run-state machine, scenario loader + `wardsim` CLI,
│   │   │                        #   effect-verb engine, NATS bus client
│   │   ├── tests/
│   │   ├── pyproject.toml
│   │   └── Containerfile
│   └── api/                     # Python + FastAPI (REST + SSE + MCP-over-HTTP)
│       ├── wardsim_api/
│       ├── tests/
│       ├── pyproject.toml
│       └── Containerfile
├── ui/                          # React + Vite + Medplum components
│   ├── src/
│   ├── package.json
│   └── Containerfile
├── scenarios/
│   └── knee_replacement/        # scenario pack #1 (mounted into sim-engine)
│       ├── scenario.yaml
│       ├── README.md            # scenario + domain documentation (sourced)
│       ├── seed/                # FHIR transaction bundles (see FHIR.md §8)
│       └── handlers/            # optional Python command/effect hooks
├── shared/
│   ├── wardsim_contracts/       # pydantic event/command models + scenario JSON Schema (→ JSON Schema/OpenAPI)
│   └── wardsim_fhir/            # shared FHIR client + `terminology_lookup` helper (FHIR.md §4.4)
└── deploy/
    ├── compose/compose.yaml     # Podman/Docker single-host
    └── helm/wardsim/            # OpenShift/K8s Helm chart
```

---

## 12. Key Implementation Pattern — External Events into SimPy

To reconcile SimPy's single-threaded model with live agent commands:

1. Run the SimPy `RealtimeEnvironment` loop in a **dedicated thread** (or asyncio task)
   inside sim-engine.
2. A **NATS subscriber** receives commands and pushes them onto a **thread-safe queue**.
3. A SimPy **"command-pump" process** wakes on a short interval (and/or via an event the
   subscriber triggers), drains the queue, and applies each command as a SimPy event at the
   current sim time — mutating FHIR and emitting result events.
4. A **heartbeat** process guarantees the loop keeps stepping even when no scenario events
   are scheduled, so commands are picked up promptly and the clock stays honest.

This keeps the simulation deterministic and serialized (all mutations happen on the SimPy
thread) while remaining responsive to the outside world.

---

## 13. Licensing & Open-Source Compliance

- **Project license:** **Apache-2.0** — matches Red Hat `agentic-starter-kits`, adds an
  explicit patent grant. Ship `LICENSE`, `NOTICE`, SPDX headers on source files, and a
  dependency inventory.
- **Component licenses (all OSI-approved):**

| Component | License |
|---|---|
| HAPI FHIR | Apache-2.0 |
| PostgreSQL | PostgreSQL License (permissive) |
| SimPy | MIT |
| FastAPI / Starlette / Uvicorn | MIT / BSD |
| NATS (server + clients) | Apache-2.0 |
| React / Vite | MIT |
| `@medplum/react` | Apache-2.0 |
| MCP Python SDK | MIT |

- **Note on Redis:** intentionally **not** used; recent Redis releases are not OSI-approved.
  NATS (or Valkey/BSD if a Redis-style store is ever needed) keeps the stack fully OSS.

---

## 14. Extensibility & Future Scenarios

- New scenarios are added as **scenario packs** (§6) without touching the engine, API, or UI —
  scaffolded/validated with the authoring CLI and, optionally, the `wardsim-scenario` Skill.
- The FHIR-first model means new domains (ED throughput, bed management, supply chain,
  staffing crises) reuse the same resources and event/command machinery.
- Candidate future scenarios (grounded in the disruption taxonomy — [`DOMAIN.md`](./DOMAIN.md)
  §6/§11): emergency add-on bumping the elective schedule; anesthesia staff call-out;
  sterile-instrument reprocessing delay; ICU/PACU bed unavailable post-op; implant recall;
  first-case delay cascade.
- The agent contract (REST/SSE/MCP + event/command taxonomy) is stable across scenarios;
  only the scenario pack and its command verbs grow.

---

## 15. Risks & Open Questions

- **Medplum-component adapter:** `@medplum/react` assumes a Medplum client; the HAPI adapter
  is low-risk but needs a spike (development-plan Phase 9a, gated) to confirm coverage.
- **SSE vs WebSocket:** SSE is sufficient for one-way updates; revisit WebSocket only if
  bidirectional/low-latency needs emerge.
- **JetStream durability:** start without it (in-DB event log is enough for recovery); enable
  if event replay for late-joining clients becomes important.
- **FHIR validation strictness:** seed data may need relaxed validation; decide per resource.

> **Decided:** Agents do **not** control the simulation clock (or scenario/reset). They are
> external actors within the simulated world — see §7 and §8. Clock/scenario/reset are
> operator-only controls.

---

## 16. Concrete Tech Stack, Versions & Runtime Contract

Pin to specific, known-good versions (verify latest patch at build time; all OSI-open-source).

### 16.1 Languages, runtimes, images
| Area | Choice | Version (target) |
|---|---|---|
| Backend language | Python | 3.12 |
| Python packaging/tooling | `uv` (env + deps), `ruff` (lint+format), `mypy`, `pytest` | latest |
| FHIR server image | `hapiproject/hapi` | pin a tag, e.g. `v7.4.0` (verify) — **FHIR R4 / 4.0.1** |
| Database image | `postgres` | 16-alpine |
| Message bus image | `nats` | 2.10-alpine (enable `-js` only if JetStream chosen) |
| Frontend | Node + `pnpm`, React, Vite, `vitest`, ESLint | Node 20 LTS, React 18, Vite 5 |
| UI server image | `nginxinc/nginx-unprivileged` (OpenShift-friendly) | stable |

### 16.2 Key libraries (named, not optional)
| Service | Libraries |
|---|---|
| `sim-engine` | `simpy`, `httpx` (FHIR REST), `fhir.resources` (R4 pydantic models; or `fhirpy`), `nats-py`, `SQLAlchemy 2.x` + `psycopg` (→ `wardsim` db), `PyYAML`, `pydantic v2` |
| `api` | `fastapi`, `uvicorn`, `sse-starlette` (SSE), `nats-py`, `httpx` (FHIR proxy), `mcp` (official MCP Python SDK), `pydantic v2` |
| `ui` | `@medplum/react`, `@medplum/core` (adapter target), `react`, `react-dom` |
| shared | `shared/wardsim_contracts` (pydantic models for events/commands; exported to JSON Schema) |

### 16.3 Ports & service-discovery names
Service names below are the hostnames used in both compose and Helm.

| Service (hostname) | Container port | Purpose |
|---|---|---|
| `postgres` | 5432 | PostgreSQL |
| `hapi-fhir` | 8080 | FHIR REST (`/fhir`), readiness `/fhir/metadata` |
| `nats` | 4222 (client), 8222 (monitor/health) | Message bus |
| `sim-engine` | 8081 | Health only (`/healthz`, `/readyz`); no agent-facing API |
| `api` | 8000 | REST + SSE + MCP; health `/healthz`, `/readyz` |
| `ui` | 8080 (nginx-unprivileged) | Static SPA |

`hapi-fhir` and `ui` share *container* port 8080 but run in separate containers, so there is no
conflict on the internal network. When publishing to the host in compose, map them to distinct
host ports (e.g. `8080→hapi-fhir`, `8088→ui`, `8000→api`).

### 16.4 Startup dependencies & health
Bring-up order (enforced via compose `depends_on: condition: service_healthy` and Helm
readiness probes): **`postgres` → `hapi-fhir` + `nats` → `sim-engine` → `api` → `ui`**.

- `postgres`: `pg_isready`.
- `hapi-fhir`: HTTP 200 on `/fhir/metadata`.
- `nats`: HTTP 200 on `http://nats:8222/healthz`.
- `sim-engine` / `api`: `/healthz` (process up) and `/readyz` (dependencies reachable: FHIR,
  NATS, and for sim-engine the `wardsim` db). Helm uses these for liveness/readiness probes.

### 16.5 Time conventions (avoid common traps)
- **All timestamps are UTC, ISO-8601.** The sim clock is an absolute "sim datetime"; wall-time
  pacing is derived via the speed `factor` (§7).
- **Reset via delete:** prefer dropping/recreating the `wardsim` schema and using a scoped FHIR
  delete of seeded resources; HAPI `$expunge` must be explicitly enabled in config and can be
  slow — treat hard reset (volume teardown) as the guaranteed path.

> **FHIR mechanics** (R4 4.0.1, code verification & terminology server, transaction-bundle
> `urn:uuid` seeding, validation) are in the **[FHIR Guide](./FHIR.md)** — the authoritative
> FHIR reference. Seed authoring and the scenario tooling must follow it.

### 16.6 Security posture (demo default)
The API is **unauthenticated by default** for ease of demoing, bound inside the cluster/compose
network. An optional static bearer token can be enabled via env (`WARDSIM_API_TOKEN`). CORS is
restricted to the UI origin. This is intentional for a simulation/demo and is called out so it
is a conscious choice, not an oversight. Production hardening is Phase 14.

---

## 17. API & Event Payload Examples

Concrete shapes so all components (and agents) agree. These are illustrative but normative in
structure; authoritative schemas live in `shared/wardsim_contracts` (exported as JSON Schema).

**Command request** — `POST /api/commands/assign_alternate_rep`
```json
{ "appointmentId": "Appointment/123", "organizationId": "Organization/ortho-supply-2" }
```
**Command response (HTTP 202)** — when the run is active, the sim-engine waits briefly
(up to ~8 s) for the command to be applied and replies with the **apply-time outcome**, so
callers get authoritative results (including validation rejections such as OR overlap
conflicts) rather than an optimistic acceptance:
```json
{ "commandId": "cmd_01HQ...", "status": "applied", "new_appointment_id": "123", "new_start": "..." }
```
Apply-time rejections surface as HTTP 409 with the reason. If the outcome isn't available in
time (e.g. the sim is paused and the command stays queued), the reply falls back to the
acceptance envelope; the final outcome then arrives via `command.applied` / `command.rejected`
events:
```json
{ "commandId": "cmd_01HQ...", "status": "accepted" }
```

**Domain event** (as delivered on SSE and published to NATS `wardsim.event.flag.cleared`)
```json
{
  "id": "evt_01HQ...",
  "type": "flag.cleared",
  "simTime": "2026-06-01T18:00:00Z",
  "wallTime": "2026-05-29T14:32:10Z",
  "payload": { "flag": "Flag/77", "subject": "Appointment/123" },
  "causedBy": { "kind": "command", "commandId": "cmd_01HQ..." }
}
```
`causedBy.kind` is `"command"` or `"timeline"` (with `event` name for the latter).

**Command result event** — `command.applied` / `command.rejected` carry the originating
`commandId` and, on rejection, a `reason`:
```json
{ "id": "evt_...", "type": "command.rejected", "simTime": "...", "wallTime": "...",
  "payload": { "commandId": "cmd_...", "reason": "slot_busy" }, "causedBy": {"kind":"command","commandId":"cmd_..."} }
```

**SSE framing** — `GET /api/stream` emits standard SSE: `event: <type>` and `data: <json>` per
event, with the event `id:` set so clients can reconnect with `Last-Event-ID`.

**OR metrics** — `GET /api/sim/metrics` (the demo scoreboard, DOMAIN §7/§7b); `metrics.updated`
events carry the same shape:
```json
{ "firstCaseOnTime": true, "cancellations": 0, "utilizationPct": 72.5,
  "turnoverMinAvg": 28, "caseStatus": "saved", "runScore": 0.857,
  "caseOutcomes": [
    {"appointmentRef": "Appointment/105", "patientName": "Leonard Young",
     "outcome": "saved", "delayMinutes": null, "score": 1.0}
  ],
  "orUtilization": [
    {"locationRef": "Location/1", "locationName": "OR Suite 1",
     "usedMinutes": 435.0, "availableMinutes": 600, "utilizationPct": 72.5}
  ]
}
```

**Run scorecards** — `GET /api/sim/scorecards?scenario={id}&limit={n}` returns persisted
end-of-run scorecards for run-to-run comparison (DOMAIN §7b). Also available via MCP
`get_scorecards` tool:
```json
{ "scorecards": [
    {"runId": "abc-123", "scenarioId": "perioperative_cascade",
     "completedAt": "2026-06-10T15:30:00Z", "runScore": 0.857,
     "finalMetrics": { ... }}
  ]
}
```

---

## 18. References & Links

**Project / licensing**
- Red Hat agentic-starter-kits: https://github.com/red-hat-data-services/agentic-starter-kits
- Apache-2.0 license text: https://www.apache.org/licenses/LICENSE-2.0
- SPDX header convention: `// SPDX-License-Identifier: Apache-2.0` — https://spdx.dev/learn/handling-license-info/

**EHR / FHIR** — see the **[FHIR Guide](./FHIR.md)** for the full FHIR reference (resources,
code systems, terminology server, seeding, validation, links).
- HAPI FHIR (docs): https://hapifhir.io/ · JPA server starter: https://github.com/hapifhir/hapi-fhir-jpaserver-starter
- FHIR R4 (4.0.1) spec home: https://hl7.org/fhir/R4/
- `fhir.resources` (Python R4 models): https://pypi.org/project/fhir.resources/

**Simulation**
- SimPy docs: https://simpy.readthedocs.io/ · RealtimeEnvironment: https://simpy.readthedocs.io/en/latest/topical_guides/real-time-simulations.html

**Messaging / API**
- NATS docs: https://docs.nats.io/ · `nats-py` client: https://github.com/nats-io/nats.py · JetStream: https://docs.nats.io/nats-concepts/jetstream
- FastAPI: https://fastapi.tiangolo.com/ · `sse-starlette`: https://github.com/sysid/sse-starlette
- Model Context Protocol spec: https://modelcontextprotocol.io/ · MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk

**UI**
- Medplum: https://www.medplum.com/ · React components: https://www.medplum.com/docs/react · Storybook: https://storybook.medplum.com/ · repo: https://github.com/medplum/medplum

**Deployment**
- Podman Compose: https://docs.podman.io/en/latest/markdown/podman-compose.1.html
- Helm: https://helm.sh/docs/ · OpenShift: https://docs.openshift.com/
