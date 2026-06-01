# Agent Integration Guide — `perioperative_short` Scenario

## Scenario Overview

The `perioperative_short` scenario simulates a 2.5-week OR schedule (June 8-26, 2026) with ~164
surgical cases across 5 ORs. On **June 9 at 17:30**, a vendor-rep-delay disruption fires — the
loaner knee instrument set for **Paula Green's TKA (case 23, June 10 at 07:30 in OR Suite 2)** will
miss the SPD sterilization window. If no agent intervenes, the TKA is **cancelled at 07:30 on
June 10**. If an agent resolves the issue before surgery time, the cancellation is skipped and the
TKA proceeds normally.

## Timeline of Events

| Sim Time | Event | What Happens |
|----------|-------|--------------|
| June 8 09:00 | `case_23_preop_labs_ordered` | Pre-op labs ordered for Paula Green |
| June 9 09:00 | `case_23_lab_results` | Lab results returned (CBC, BMP, PT, INR, Type & Screen) |
| June 9 09:00 | `case_23_medical_clearance` | Medical evaluation completed |
| June 9 09:00 | `case_23_specialist_clearances` | MRSA screen, dental clearance, cardiac clearance |
| June 9 09:00 | `case_23_team_confirmed` | Surgical team confirmed |
| **June 9 17:30** | **`case_23_vendor_delay`** | **DISRUPTION: Vendor rep delayed. Flag raised, device marked unavailable.** |
| **June 10 07:30** | **`case_23_cancelled`** | **TKA cancelled (ONLY if `instruments-unavailable` flag is still active)** |
| June 10 05:00-07:30 | `case_23_checkin` through `case_23_pacu_discharge` | **TKA proceeds (ONLY if flag has been cleared by an agent)** |

## NATS Events to Watch

Subscribe to `wardsim.event.>` to receive all events. Key event types for the disruption:

| NATS Subject | Event Type | When It Fires |
|---|---|---|
| `wardsim.event.flag.raised` | Flag raised | When the vendor delay fires — `payload.code = "instruments-unavailable"` |
| `wardsim.event.device.unavailable` | Device unavailable | Same time — the TKA loaner set is blocked |
| `wardsim.event.appointment.cancelled` | Appointment cancelled | At surgery time, IF the flag is still active |
| `wardsim.event.flag.cleared` | Flag cleared | When the agent successfully resolves the issue |
| `wardsim.event.device.available` | Device available | Same time — the loaner set is unblocked |

## How to Resolve the Disruption

### Option 1: `assign_alternate_rep` (recommended)

Send via NATS request to `wardsim.cmd.assign_alternate_rep`:

```json
{
  "appointmentId": "<Paula's appointment FHIR ID>"
}
```

Or via MCP tool: `assign_alternate_rep(appointment_id="<id>")`

**What it does:**
1. Validates the sterilization deadline (6.5h before surgery at 07:30 → deadline is 01:00 June 10)
2. If sim time is before the deadline: clears the `instruments-unavailable` flag, marks the TKA
   device available, emits a success communication
3. If sim time is past the deadline: **rejects** the command with a reason message

**After success:** The `instruments-unavailable` flag is cleared. When the TKA timeline events fire:
- `case_23_cancelled` has condition `flag_active:instruments-unavailable` → **SKIPPED** (flag cleared)
- `case_23_checkin` through `case_23_pacu_discharge` have condition `flag_inactive:instruments-unavailable`
  → **EXECUTE** (surgery proceeds)

## Alternate Vendor Rep — Sarah Cooper

The scenario seeds an alternate vendor rep who can deliver the instruments:

| Field | Value |
|-------|-------|
| Name | Sarah Cooper |
| Role | Vendor Representative / Device Specialist (Alternate) |
| Organization | OrthoTech Implants Inc. |
| FHIR Resource | `PractitionerRole` (search: `name=Cooper`) |

**To find her FHIR ID at runtime:**

```
GET /fhir/Practitioner?name=Cooper
```

Or use the MCP tool:

```
list_available_staff(role="nurse", date="2026-06-10")
```

Look for the entry with display name "Sarah Cooper" — her `practitioner_reference` is what you
pass as `practitionerId` (optional) in the `assign_alternate_rep` command.

The `assign_alternate_rep` handler does not require `practitionerId` — it validates timing and
clears the flag regardless. But passing it makes the command semantically complete and documents
who the replacement is.

### Option 2: `cancel_appointment`

If the agent decides the TKA should be cancelled (e.g., no alternate rep available):

```json
{
  "appointmentId": "<Paula's appointment FHIR ID>",
  "reason": "No alternate vendor rep available"
}
```

### Option 3: `reschedule_appointment`

If the agent wants to reschedule to a different slot:

```json
{
  "appointmentId": "<Paula's appointment FHIR ID>",
  "newSlotId": "<target slot FHIR ID>"
}
```

## Condition System

Timeline events can have a `condition` field that gates their execution:

- `flag_active:<code>` — executes only if a flag with that code has been raised and NOT cleared
- `flag_inactive:<code>` — executes only if the flag was never raised, or has been cleared

The scenario runner evaluates conditions **at fire time** (not at schedule time). This means an
agent can change the outcome by acting between the flag raise and the gated event.

## Finding Paula's Appointment ID

Use the MCP tool `get_case_details` or query FHIR directly:

```
GET /fhir/Appointment?patient.name:contains=Paula&status=booked
```

The appointment will have:
- `serviceType[0].text` = "Total knee arthroplasty"
- `start` = "2026-06-10T07:30:00..."
- `participant` includes Paula Green (patient) and Dr. Vasquez (surgeon) in OR Suite 2

## Available MCP Query Tools

| Tool | Purpose |
|------|---------|
| `get_case_details(appointment_id)` | Full case summary: patient, procedure, flags, devices |
| `list_available_slots(date, or_suite?)` | Find open OR time windows for rescheduling |
| `list_available_staff(role, date)` | Check staff availability |

## Running the Scenario

1. Select scenario: `POST /api/sim/scenario` with `{"scenario": "perioperative_short"}`
2. Start: `POST /api/sim/start`
3. Subscribe to NATS `wardsim.event.>` for real-time events
4. Watch for `flag.raised` with `code: "instruments-unavailable"`
5. Resolve via `wardsim.cmd.assign_alternate_rep` before the sterilization deadline
6. Observe outcome: TKA proceeds (flag cleared) or TKA cancelled (flag still active)
