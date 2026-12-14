# Agent Integration Guide

> **This document describes WardSim v0.5, which was retired in phase H22 (December 2026).**
> The scenario engine, the command catalogue, MCP, the scorecards and the scenario packs it
> describes no longer exist in this repository; they are preserved at the git tag `v0.5.0`.
> What is built now is described in [`docs/full-hospital/ARCHITECTURE.md`](./full-hospital/ARCHITECTURE.md)
> and [`docs/full-hospital/DEVELOPMENT_PLAN.md`](./full-hospital/DEVELOPMENT_PLAN.md). Kept for history.

This guide explains how to integrate an external agent with WardSim. WardSim provides a
FHIR-backed hospital simulation with a controllable clock, event stream, and command interface.
Your agent reads state, subscribes to events, and acts on the simulated world.

**WardSim contains no agents and no AI.** It is the environment agents interact with.

## Standing up WardSim

See the [README quickstart](../README.md#quickstart) for prerequisites and `make compose-up`.
For Helm/OpenShift, see [`deploy/README.md`](../deploy/README.md).

Once running, the API is at `http://localhost:8000` and the FHIR server at
`http://localhost:8080/fhir`.

## Architecture overview

```
Agent  ──REST/SSE/MCP──▶  API (port 8000)  ──NATS──▶  sim-engine
                              │
                              ▼
                        HAPI FHIR (port 8080)
```

- **sim-engine** owns the simulation clock, scenario playback, FHIR mutations, and event
  publishing.
- **API** is a thin gateway: it forwards commands/queries over NATS and proxies FHIR reads.
- Agents **never** talk directly to the sim-engine or NATS — only through the API.

## API reference

All endpoints return JSON. Errors use `{"error": "...", "detail": "..."}`.

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/healthz` | Liveness probe — always `{"status": "ok"}` |
| GET | `/readyz` | Readiness probe — checks NATS and FHIR connectivity |

### Read endpoints (agent-facing)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/sim/state` | Current run state and run ID |
| GET | `/api/sim/clock` | Simulation clock: sim time (ISO-8601), speed factor, running flag |
| GET | `/api/sim/metrics` | OR metrics snapshot (case status, utilisation, cancellations) |
| GET | `/api/scenarios` | List of available scenario pack IDs |
| GET | `/api/events?since=N` | Events since sequence number N (default: all) |

### FHIR proxy (read-only)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/fhir/{path}` | Proxied read to HAPI FHIR — any valid FHIR R4 read/search |

Examples:

```bash
curl http://localhost:8000/fhir/Patient
curl http://localhost:8000/fhir/Appointment?status=booked
curl "http://localhost:8000/fhir/Observation?patient=Patient/abc&category=vital-signs"
```

The proxy is GET-only by design: agents do not write FHIR directly; the sim-engine owns all
FHIR mutations (via command effects).

### Command endpoint (agent-facing)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/commands/{name}` | Submit an agent command (see Command reference below) |

Returns **202 Accepted** with `{"commandId": "...", "status": "accepted"}` on success,
**409 Conflict** if rejected, or **422 Unprocessable Entity** if the body fails validation.

### Control endpoints (operator-only)

These are for the human operator / UI, not for agents. Included for completeness.

| Method | Path | Body | Description |
|--------|------|------|-------------|
| POST | `/api/sim/scenario` | `{"scenarioId": "..."}` | Load a scenario |
| POST | `/api/sim/start` | — | Start the simulation |
| POST | `/api/sim/stop` | — | Stop the simulation |
| POST | `/api/sim/pause` | — | Pause |
| POST | `/api/sim/resume` | — | Resume |
| POST | `/api/sim/step` | — | Advance one tick |
| POST | `/api/sim/reset` | — | Reset to idle |
| POST | `/api/sim/clock` | `{"factor": 120.0}` | Set speed factor |

### SSE event stream

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/stream` | Server-Sent Events stream of all simulation events |

Each SSE message has:
- `event:` — the event type (e.g. `flag.raised`)
- `data:` — the full event JSON envelope
- `id:` — the event ID for reconnection

To reconnect from where you left off, send the `Last-Event-ID` header. The stream sends
keepalive comments every 15 seconds.

## MCP integration

The API exposes an [MCP](https://modelcontextprotocol.io/) endpoint at `/mcp` using Streamable
HTTP transport. This is the recommended integration path for LLM-based agents.

### MCP tools (6 commands)

| Tool | Parameters | Description |
|------|-----------|-------------|
| `reschedule_appointment` | `appointment_id`, `new_slot_id` | Reschedule an appointment |
| `assign_alternate_rep` | `appointment_id`, `practitioner_id?`, `organization_id?` | Assign an alternate vendor rep |
| `swap_procedure_into_slot` | `slot_id`, `appointment_id` | Swap a procedure into a slot |
| `assign_staff` | `appointment_id`, `practitioner_role_id` | Assign staff to an appointment |
| `send_communication` | `recipient_ref`, `payload` | Send a communication |
| `cancel_appointment` | `appointment_id`, `reason` | Cancel an appointment |

### MCP resources (5 state + 1 FHIR template)

| URI | Description |
|-----|-------------|
| `wardsim://sim/state` | Current run state and run ID |
| `wardsim://sim/clock` | Simulation clock |
| `wardsim://sim/metrics` | OR metrics snapshot |
| `wardsim://scenarios` | Available scenario packs |
| `wardsim://events` | Recent events for the current run |
| `fhir://{resource_type}/{resource_id}` | Read any FHIR resource by type and ID |

## Event reference

All events conform to a common envelope:

```json
{
  "id": "evt_01HQ...",
  "type": "flag.raised",
  "simTime": "2026-06-01T14:00:00Z",
  "wallTime": "2026-05-29T10:30:00Z",
  "payload": { ... },
  "causedBy": { "kind": "timeline", "event": "or_conflict_identified" }
}
```

`causedBy` indicates what triggered the event: a `"command"` (carries `commandId`) or a
`"timeline"` entry (carries `event` name from the scenario).

### Event types

**Lifecycle:**

| Type | Description |
|------|-------------|
| `sim.started` | Simulation started |
| `sim.paused` | Simulation paused |
| `sim.resumed` | Simulation resumed |
| `sim.stepped` | One tick advanced |
| `sim.completed` | Scenario reached terminal state |
| `sim.reset` | Simulation reset to idle |

**Clinical / operational:**

| Type | Description |
|------|-------------|
| `appointment.created` | New appointment created |
| `appointment.updated` | Appointment status/details changed |
| `appointment.cancelled` | Appointment cancelled |
| `staff.assigned` | Staff member assigned to an appointment |
| `device.unavailable` | Device marked as unavailable |
| `supply.delayed` | Supply delivery delayed |
| `instruments.unsterilized` | Instruments not yet sterilised |
| `communication.received` | Communication sent to a recipient |
| `task.created` | Task created (action needed) |
| `task.closed` | Task completed or cancelled |
| `flag.raised` | Flag raised on a resource (attention needed) |
| `flag.cleared` | Flag cleared |

**Metrics:**

| Type | Description |
|------|-------------|
| `metrics.updated` | OR metrics snapshot updated |

**Command results:**

| Type | Description |
|------|-------------|
| `command.accepted` | Command validated and queued |
| `command.rejected` | Command failed validation or was illegal |
| `command.applied` | Command effects committed to FHIR |

## Command reference

Commands are named verbs with a validated JSON body. Agents submit commands via
`POST /api/commands/{name}` or the corresponding MCP tool. JSON bodies use **camelCase** keys.

### `reschedule_appointment`

Move an appointment to a different slot.

```json
{ "appointmentId": "Appointment/123", "newSlotId": "Slot/456" }
```

### `assign_alternate_rep`

Assign an alternate vendor representative. At least one of `practitionerId` or `organizationId`
is required.

```json
{ "appointmentId": "Appointment/123", "practitionerId": "Practitioner/789" }
```

### `swap_procedure_into_slot`

Swap a procedure into a specific slot (used when re-ordering OR schedules).

```json
{ "slotId": "Slot/456", "appointmentId": "Appointment/123" }
```

### `assign_staff`

Assign a staff member to an appointment.

```json
{ "appointmentId": "Appointment/123", "practitionerRoleId": "PractitionerRole/456" }
```

### `send_communication`

Send a message to a recipient.

```json
{ "recipientRef": "Practitioner/789", "payload": "OR Suite 5 schedule updated" }
```

### `cancel_appointment`

Cancel an appointment with a stated reason.

```json
{ "appointmentId": "Appointment/123", "reason": "Patient condition requires emergency priority" }
```

### Command lifecycle

1. Agent submits command → API validates body → returns **202 Accepted** with `commandId`
2. sim-engine receives command → emits `command.accepted` event
3. sim-engine evaluates command against scenario state:
   - If valid: applies effects (FHIR mutations + domain events) → emits `command.applied`
   - If invalid: emits `command.rejected` with reason

## Authentication

WardSim supports optional bearer-token authentication via the `WARDSIM_API_TOKEN` environment
variable on the API service.

- **Disabled** (default): no token required — suitable for local development.
- **Enabled**: set `WARDSIM_API_TOKEN=your-secret-token` and include
  `Authorization: Bearer your-secret-token` on all API requests.

Health endpoints (`/healthz`, `/readyz`) are always public. The MCP endpoint at `/mcp` is also
exempt (MCP has its own auth mechanisms).

## JetStream / event replay

WardSim uses **plain NATS pub/sub** (no JetStream). Late-joining agents can retrieve past events
via `GET /api/events?since=0` (backed by the sim-engine's in-database event log). This is a
conscious design decision: JetStream adds operational complexity for a feature the in-DB log
already provides. If event replay for late-joining SSE clients becomes critical, JetStream can
be enabled later (see ARCHITECTURE.md section 15).

## Example agent loop

A minimal agent in Python that connects via SSE and responds to events:

```python
import json
import httpx
import sseclient  # pip install sseclient-py

API = "http://localhost:8000"

def run_agent():
    # Wait for the simulation to be running
    state = httpx.get(f"{API}/api/sim/state").json()
    print(f"Sim state: {state}")

    # Read the current FHIR state
    patients = httpx.get(f"{API}/fhir/Patient").json()
    appointments = httpx.get(f"{API}/fhir/Appointment").json()

    # Connect to the SSE stream
    response = httpx.stream("GET", f"{API}/api/stream")
    client = sseclient.SSEClient(response)

    for event in client.events():
        data = json.loads(event.data)
        event_type = data["type"]
        print(f"[{data['simTime']}] {event_type}")

        # React to events
        if event_type == "flag.raised":
            flag_subject = data["payload"].get("subject", "")
            print(f"  Flag on {flag_subject} — deciding action...")

            # Example: cancel the flagged appointment
            if "Appointment" in flag_subject:
                resp = httpx.post(
                    f"{API}/api/commands/cancel_appointment",
                    json={
                        "appointmentId": flag_subject,
                        "reason": "Automated response to raised flag",
                    },
                )
                print(f"  Command response: {resp.status_code} {resp.json()}")

        elif event_type == "sim.completed":
            print("Simulation complete.")
            break

if __name__ == "__main__":
    run_agent()
```

This is a simplified example. A production agent would:
- Handle reconnection (using `Last-Event-ID`)
- Read FHIR resources to understand the full context before acting
- Use the MCP endpoint for LLM-based reasoning
- Track command results (`command.applied` / `command.rejected`)
