# Agent Integration Guide — `perioperative_cascade` Scenario

> **This document describes WardSim v0.5, which was retired in phase H22 (December 2026).**
> The scenario engine, the command catalogue, MCP, the scorecards and the scenario packs it
> describes no longer exist in this repository; they are preserved at the git tag `v0.5.0`.
> What is built now is described in [`docs/full-hospital/ARCHITECTURE.md`](./full-hospital/ARCHITECTURE.md)
> and [`docs/full-hospital/DEVELOPMENT_PLAN.md`](./full-hospital/DEVELOPMENT_PLAN.md). Kept for history.

## Scenario Overview

A single OR day (June 10, 2026) at Riverside Medical Center with **three cascading disruptions**
across 5 ORs. 13 elective cases + 1 emergency add-on. Disruptions interact — resolving one
creates contention for another.

## Disruption Timeline

| Sim Time | Event | What Happens |
|----------|-------|--------------|
| 06:00 | `morning_briefing` | All 5 ORs confirmed, full staffing |
| **06:45** | **`case_2_nurse_sick`** | **Marcus Brown (OR 2 circ nurse) calls in sick** — TKA at risk |
| **07:15** | **`case_4_nurse_sick`** | **Sofia Garcia (OR 3 circ nurse) ALSO calls in sick** — lap chole at risk |
| **07:20** | **`case_6_vendor_delay`** | **Vendor rep delayed** — hip implants for OR 4 hysterectomy won't arrive |
| 07:30 | Surgery start | Cases proceed or cancel based on flag state |
| **08:00** | **`emergency_arrival`** | **ED patient needs urgent appendectomy** — needs a free OR |
| **09:30** | **`case_1_surgeon_unavailable`** | **Dr. Kowalski has family emergency** — hernia repair (11:30) must be cancelled/rescheduled. Cannot be resolved by substitution. |
| 11:30 | `case_1_cancelled` | Hernia repair cancelled if `surgeon-unavailable-or1` flag still active |

## The Cascade (why this is hard)

1. **Phase 2:** Brown sick → assign Jenny Kim (only float nurse) → Kim used up
2. **Phase 3a:** Garcia sick → no float nurses left → who covers OR 3?
3. **Phase 3b:** Vendor delay → OR 4 hysterectomy at risk → may need to cancel
4. **Phase 4:** Emergency arrives → needs a room → if OR 4 is cancelled, room is free
5. **Trade-off:** Cancelling OR 4 frees a room for the emergency but leaves Diana Martinez
   without her surgery. Can the agents find a creative staffing solution for OR 3 instead?

## Cases

| Case | OR | Time | Procedure | Patient | Disruption |
|------|----|------|-----------|---------|------------|
| 0 | 1 | 07:30 | Bowel resection | Robert Chen | None |
| 1 | 1 | 11:30 | Hernia repair | Patricia Adams | **Surgeon unavailable (Kowalski) — must cancel/reschedule** |
| 2 | 2 | 07:30 | TKA | Leonard Young | **Nurse sick (Brown)** |
| 3 | 2 | 11:30 | Rotator cuff | Maria Santos | None |
| 4 | 3 | 07:30 | Lap chole | James Wilson | **Nurse sick (Garcia)** |
| 5 | 3 | 10:00 | Appendectomy | Emily Taylor | None |
| 6 | 4 | 07:30 | Hysterectomy | Diana Martinez | **Vendor delay** |
| 7 | 4 | 11:00 | Ovarian cystectomy | Karen Lee | None |
| 8 | 4 | 13:30 | D&C | Sarah Johnson | None |
| 9-12 | 5 | 07:30-12:00 | Minor cases | Various | None |
| 13 | — | waitlist | **Emergency appendectomy** | Carlos Rivera | **Add-on** |

## How to Resolve Each Disruption

### Disruption 1: Brown sick (OR 2) — `nurse-unavailable-or2`

**Resolution:** `assign_staff(appointment_id="<case 2 appt>", practitioner_role_id="<Kim's role>")`

Find Jenny Kim via `list_available_staff(role="nurse", date="2026-06-10")`. She's the float
nurse with `appointments_on_date: 0`.

### Disruption 2: Garcia sick (OR 3) — `nurse-unavailable-or3`

**Challenge:** If Kim was already assigned to OR 2, she's no longer available.

**Options:**
- Reassign a nurse from a less critical case (e.g., OR 5 minor cases — Robert Davis)
- Cancel the OR 3 lap chole
- Find another qualified nurse (check `list_available_staff`)

**Resolution:** `assign_staff(appointment_id="<case 4 appt>", practitioner_role_id="<replacement>")`

### Disruption 3: Vendor delay (OR 4) — `vendor-rep-delayed-or4`

**Resolution:** `assign_alternate_rep(appointment_id="<case 6 appt>")` — assigns Sarah Cooper

Must be called before the sterilization deadline (6.5h before surgery = 01:00 June 10).
Since the delay is reported at 07:20 and surgery is at 07:30, the deadline has already
passed — **this case cannot be saved**. Agents should cancel it.

**Cancel:** `cancel_appointment(appointment_id="<case 6 appt>", reason="Vendor delay, past sterilization deadline")`

### Disruption 4: Emergency add-on (Case 13)

**After OR 4 is freed by cancellation:**

`swap_procedure_into_slot(slot_id="<any>", appointment_id="<case 13 appt>")` — books the
emergency appendectomy.

## NATS Events to Watch

| Subject | When | Meaning |
|---------|------|---------|
| `wardsim.event.flag.raised` | 06:45, 07:15, 07:20 | Disruption detected — check `payload.code` |
| `wardsim.event.flag.cleared` | After agent resolves | Disruption resolved |
| `wardsim.event.appointment.cancelled` | 07:30 (if unresolved) | Case cancelled |
| `wardsim.event.communication.received` | 08:00 | Emergency arrival notification |

## Resource Contention Map

```
Jenny Kim (float nurse)
  ├── Needed for OR 2 (Brown sick)
  └── Needed for OR 3 (Garcia sick)  ← CONTENTION

Sean Murphy (scrub tech)
  ├── Assigned to OR 3
  └── Assigned to OR 4  ← shared but not disrupted

Dr. Park (anesthesia)
  ├── Covers OR 1, 2, 3  ← if Park were unavailable, 3 ORs affected
  └── (Not disrupted in this scenario)
```

## MCP Tools for This Scenario

| Tool | Use Case |
|------|----------|
| `find_appointments(date="2026-06-10")` | Find all appointment IDs for the day |
| `get_case_details(appointment_id)` | Inspect a specific case |
| `get_care_team(appointment_id)` | Find the coordinator and team |
| `list_available_staff(role="nurse", date="2026-06-10")` | Find replacement nurses |
| `assign_staff(appointment_id, practitioner_role_id)` | Assign replacement nurse |
| `assign_alternate_rep(appointment_id)` | Assign alternate vendor rep |
| `cancel_appointment(appointment_id, reason)` | Cancel an unresolvable case |
| `swap_procedure_into_slot(slot_id, appointment_id)` | Book emergency into freed slot |
| `send_communication(recipient_ref, payload)` | Notify staff |
| `get_events()` | Check what's happened so far |
| `get_sim_clock()` | Check current sim time |

## Running the Scenario

1. `POST /api/sim/scenario` with `{"scenario": "perioperative_cascade"}`
2. `POST /api/sim/start`
3. Subscribe to `wardsim.event.>` on NATS
4. Phase 2: Watch for `flag.raised` code `nurse-unavailable-or2` → assign Kim → flag cleared
5. Phase 3a: Watch for `flag.raised` code `nurse-unavailable-or3` → find creative solution
6. Phase 3b: Watch for `flag.raised` code `vendor-rep-delayed-or4` → vendor deadline past → cancel
7. Phase 4: Watch for emergency communication → swap into freed OR 4
8. Verify: 3 flags raised, resolutions applied, emergency booked
