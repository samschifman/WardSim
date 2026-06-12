# Request: Don't emit `appointment.cancelled` for reschedule side effects

## Problem observed (Rookery cascade run, 2026-06-12)

When agents resolve a surgeon-unavailable disruption by calling the
`reschedule_appointment` MCP tool, WardSim emits an `appointment.cancelled`
domain event for the *original* slot. Downstream consumers (Rookery's event
bridge) classify `appointment.cancelled` as CRITICAL and feed it back to the
agents as a new disruption — so the system's own resolution echoes back as an
emergency, and the agents rescheduled the same patient (Patricia Adams,
Appointment 100) a second time. Each reschedule emits another cancellation, so
this is a feedback loop; it terminated only because the agents eventually
recognized the repeat.

## Where it comes from

- `services/sim-engine/wardsim_sim/builtin_handlers.py` —
  `handle_reschedule_appointment()` is implemented as cancel-then-rebook: it
  applies `EffectSpec(verb=SET_APPOINTMENT_STATUS, params={"status": "cancelled"})`
  to the original appointment.
- `services/sim-engine/wardsim_sim/event_mapping.py` — `effect_to_event_type()`
  maps `SET_APPOINTMENT_STATUS` with `status == "cancelled"` to
  `EventType.APPOINTMENT_CANCELLED`, with no awareness that the cancellation is
  one half of a reschedule.

So a reschedule is indistinguishable on the event stream from a genuine
cancellation disruption.

## Requested change

Make the reschedule's internal cancellation semantically distinct from a real
cancellation. Preferred shape (pick what fits the contracts best):

1. **New event type** `appointment.rescheduled` in
   `shared/wardsim_contracts/wardsim_contracts/events.py`, emitted once per
   reschedule with a payload carrying both sides:
   `{"original": "Appointment/100", "new": "Appointment/123", "newStart": ...}`.
   The reschedule handler's cancel effect should then *not* also emit
   `appointment.cancelled` (suppress it or map it differently when it is part
   of a reschedule).
2. **Alternative (smaller):** keep `appointment.cancelled` but add a payload
   field, e.g. `"reason": "rescheduled"` plus a reference to the replacement
   appointment, so consumers can filter.

Either way, a genuine standalone cancellation (scenario-scripted, or via a
plain `cancel_appointment` tool call) must keep emitting plain
`appointment.cancelled` — that distinction is the whole point.

## Notes

- The event envelope's `causedBy.kind` (`command` vs `timeline`) already lets
  consumers tell agent-initiated effects from scripted ones, and Rookery's
  bridge may also start using that as a defense-in-depth filter. But
  `causedBy` alone can't distinguish "agent rescheduled (benign echo)" from
  "agent cancelled outright (someone should still be notified)" — hence the
  request for a semantically distinct event.
- Please cover it with a test along the lines of: reschedule via the MCP tool →
  assert no bare `appointment.cancelled` is emitted (or that it carries the
  `rescheduled` reason), and a direct cancellation still emits the plain event.
