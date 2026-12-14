# Agent Integration Guide — `perioperative_short` Scenario

> **This document describes WardSim v0.5, which was retired in phase H22 (December 2026).**
> The scenario engine, the command catalogue, MCP, the scorecards and the scenario packs it
> describes no longer exist in this repository; they are preserved at the git tag `v0.5.0`.
> What is built now is described in [`docs/full-hospital/ARCHITECTURE.md`](./full-hospital/ARCHITECTURE.md)
> and [`docs/full-hospital/DEVELOPMENT_PLAN.md`](./full-hospital/DEVELOPMENT_PLAN.md). Kept for history.

## Scenario Overview

The `perioperative_short` scenario simulates a 2.5-week OR schedule (June 8-26, 2026) with ~164
surgical cases across 5 ORs. On **June 9 at 19:00**, the circulating nurse **Marcus Brown** calls
in sick and will not be available for the next day's cases in OR Suite 2. **Leonard Young's TKA
(case 23, June 10 at 07:30)** is at risk of cancellation. If no agent assigns a replacement nurse,
the TKA is **cancelled at 07:30 on June 10**. If an agent assigns a replacement, the cancellation
is skipped and the TKA proceeds normally.

## Timeline of Events

| Sim Time | Event | What Happens |
|----------|-------|--------------|
| June 8 09:00 | `case_23_preop_labs_ordered` | Pre-op labs ordered for Leonard Young |
| June 9 09:00 | `case_23_lab_results` | Lab results returned (CBC, BMP, PT, INR, Type & Screen) |
| June 9 09:00 | `case_23_team_confirmed` | Surgical team confirmed |
| **June 9 19:00** | **`case_23_nurse_sick`** | **DISRUPTION: Marcus Brown calls in sick. Flag raised.** |
| **June 10 07:30** | **`case_23_cancelled`** | **TKA cancelled (ONLY if `nurse-unavailable` flag is still active)** |
| June 10 05:00-07:30 | `case_23_checkin` through `case_23_pacu_discharge` | **TKA proceeds (ONLY if flag has been cleared by an agent)** |

## NATS Events to Watch

Subscribe to `wardsim.event.>` to receive all events. Key event types:

| NATS Subject | Event Type | When It Fires |
|---|---|---|
| `wardsim.event.flag.raised` | Flag raised | When Marcus Brown calls in sick — `payload.code = "nurse-unavailable"` |
| `wardsim.event.appointment.cancelled` | Appointment cancelled | At surgery time, IF the flag is still active |
| `wardsim.event.flag.cleared` | Flag cleared | When the agent assigns a replacement nurse |

## How to Resolve the Disruption

### Option 1: `assign_staff` (recommended)

Send via NATS request to `wardsim.cmd.assign_staff`:

```json
{
  "appointmentId": "<Leonard Young's appointment FHIR ID>",
  "practitionerRoleId": "<Jenny Kim's PractitionerRole FHIR ID>"
}
```

Or via MCP tool: `assign_staff(appointment_id="<id>", practitioner_role_id="<id>")`

**What it does:**
1. Validates sim time is before surgery (07:30 June 10)
2. Clears the `nurse-unavailable` flag
3. Emits a communication confirming the replacement nurse

**After success:** The `nurse-unavailable` flag is cleared. When the TKA timeline events fire:
- `case_23_cancelled` has condition `flag_active:nurse-unavailable` → **SKIPPED** (flag cleared)
- `case_23_checkin` through `case_23_pacu_discharge` have condition
  `flag_inactive:nurse-unavailable` → **EXECUTE** (surgery proceeds)

## Replacement Nurse — Jenny Kim

Jenny Kim is the float circulating nurse with no fixed OR assignment. She is available as a
replacement for Marcus Brown.

| Field | Value |
|-------|-------|
| Name | Jenny Kim |
| Role | Circulating Nurse (RN) — Float |
| Qualification | Same as Marcus Brown (circulating nurse) |
| FHIR Resource | `PractitionerRole` (search: `name=Kim` or `name=Jenny`) |

**To find her FHIR ID at runtime:**

```
GET /fhir/Practitioner?name=Kim
```

Or use the MCP tool:

```
list_available_staff(role="nurse", date="2026-06-10")
```

Look for Jenny Kim — her `practitioner_reference` and `role_id` are what you pass in the
`assign_staff` command.

### Option 2: `cancel_appointment`

If the agent decides the TKA should be cancelled:

```json
{
  "appointmentId": "<Leonard Young's appointment FHIR ID>",
  "reason": "No replacement circulating nurse available"
}
```

### Option 3: `reschedule_appointment`

If the agent wants to reschedule to a different day when Marcus Brown is available:

```json
{
  "appointmentId": "<Leonard Young's appointment FHIR ID>",
  "newSlotId": "<target slot FHIR ID>"
}
```

## Condition System

Timeline events can have a `condition` field that gates their execution:

- `flag_active:<code>` — executes only if a flag with that code has been raised and NOT cleared
- `flag_inactive:<code>` — executes only if the flag was never raised, or has been cleared

The scenario runner evaluates conditions **at fire time** (not at schedule time). This means an
agent can change the outcome by acting between the flag raise and the gated event.

## Finding Leonard Young's Appointment ID

Use the MCP tool `get_case_details` or query FHIR directly:

```
GET /fhir/Appointment?patient.name:contains=Leonard Young&status=booked
```

The appointment will have:
- `serviceType[0].text` = "Total knee arthroplasty"
- `start` = "2026-06-10T07:30:00..."
- `participant` includes Leonard Young (patient) and Dr. Vasquez (surgeon) in OR Suite 2

## Available MCP Query Tools

| Tool | Purpose |
|------|---------|
| `find_appointments(patient_name?, date?, status?)` | Search for appointments — returns appointment IDs |
| `get_case_details(appointment_id)` | Full case summary: patient, procedure, flags, staff |
| `get_care_team(appointment_id)` | Care team with coordinator, surgeon, nursing — find who to notify |
| `list_available_slots(date, or_suite?)` | Find open OR time windows for rescheduling |
| `list_available_staff(role, date)` | Check staff availability — find Jenny Kim here |
| `list_or_rooms()` | List all OR rooms with names and IDs |
| `get_sim_state()` | Current simulation state (IDLE/RUNNING/COMPLETED) |
| `get_sim_clock()` | Current sim time, speed factor |
| `get_events()` | Recent simulation events |

## Running the Scenario

1. Select scenario: `POST /api/sim/scenario` with `{"scenario": "perioperative_short"}`
2. Start: `POST /api/sim/start`
3. Subscribe to NATS `wardsim.event.>` for real-time events
4. Watch for `flag.raised` with `code: "nurse-unavailable"`
5. Find Jenny Kim's PractitionerRole ID via FHIR search
6. Resolve via `wardsim.cmd.assign_staff` with Leonard Young's appointment ID and Jenny Kim's role ID
7. Observe outcome: TKA proceeds (flag cleared) or TKA cancelled (flag still active)
