# Request: Add a reschedule-forcing disruption to `perioperative_cascade`

## Context

The current cascade has two disruption types that can be resolved in-place:
nurse-sick (assign replacement) and vendor-delay (assign alternate rep). We'd
like a third disruption that **cannot be resolved in the current time slot** —
forcing the agents to cancel the appointment and reschedule it to a different
slot/date.

## Suggested disruption

Surgeon becomes unavailable for the day (e.g. personal emergency, called to
another facility). Unlike a nurse or vendor rep, a surgeon can't be swapped —
the procedure is tied to a specific surgeon's privileges and patient consent.
The only option is to reschedule.

## What the scenario would need to do

1. Raise a flag (e.g. `surgeon-unavailable`) on an appointment, with details
   indicating the surgeon is out for the rest of the day.
2. Include language in the flag that makes clear this can't be resolved by
   substitution — the patient consented to *this* surgeon, or the procedure
   requires specific privileges only this surgeon holds.

## What the agents would do (using existing MCP tools)

1. Event-monitor detects the flag, forwards to coordinator
2. Coordinator recognizes this requires rescheduling (not replacement)
3. Schedule-optimizer calls `list_available_slots` to find open OR time on a
   future date
4. Schedule-optimizer calls `cancel_appointment` or `reschedule_appointment`
   on the current appointment
5. Comms-agent notifies the patient and care team
6. Case-documenter records the disruption and outcome

## Flag clearing

WardSim should clear the `surgeon-unavailable` flag when it sees the
appointment get cancelled (status → `cancelled`). That way the resolution is
driven by agent action, not a timer.

## Note on `reschedule_appointment`

The tool description says it cancels but doesn't actually book the new slot.
If you could make it actually book (set the new slot to `busy` and create a
new appointment), the agents could do a true reschedule in one call. Otherwise
the agents would need to cancel + find a slot, which still demonstrates the
workflow but leaves the rebook as a "planned" action rather than an executed
one.
