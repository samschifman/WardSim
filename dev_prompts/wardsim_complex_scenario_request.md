# Request: Complex Scenario for WardSim — Cascade Disruption

## Context

Rookery is a multi-agent system that coordinates responses to OR disruptions. We've been testing with `perioperative_short` (single nurse-sick disruption, single case affected). We now need a scenario that stresses the system with **concurrent, cascading disruptions across multiple cases and resources**.

## What We Need

A scenario that unfolds over a simulated OR day (5 rooms, ~15-20 cases) with **multiple disruptions that interact** — resolving one creates or reveals another. The goal is to force agents to:

1. **Handle multiple concurrent episodes** — two or more disruptions active at the same time, affecting different cases
2. **Deal with shared resource contention** — the replacement for disruption A is the same person needed for disruption B
3. **Make trade-off decisions** — not every case can proceed; agents must prioritize
4. **Use memory across episodes** — a resolution from episode 1 should inform decisions in episode 2
5. **Coordinate across the full agent team** — all 7 agents (event-monitor, coordinator, vendor-liaison, resource-manager, schedule-optimizer, comms-agent, case-documenter) should be actively involved

## Suggested Scenario Shape

### Phase 1 — Morning Setup (sim time ~06:00-07:00)
Normal day. 5 ORs with cases starting at 07:30. Full staffing. All equipment confirmed.

### Phase 2 — First Disruption (sim time ~07:00)
**Staffing crisis:** A circulating nurse (assigned to OR Suite 2, knee replacement) calls in sick. This is similar to `perioperative_short` but is just the opening move.

- Agents should find a replacement from the float pool (e.g., Jenny Kim)
- Flag raised → agents resolve → flag cleared

### Phase 3 — Cascade (sim time ~07:15-07:30, shortly after Phase 2 resolves)
**Vendor delay + equipment conflict:**
- The vendor rep for a **different** case (e.g., OR Suite 4, hip replacement) reports a delay — instruments won't arrive in time for the sterilization deadline.
- Meanwhile, the float pool nurse assigned in Phase 2 (Jenny Kim) was also the backup scrub tech for a **third** case (OR Suite 1). Her reassignment creates a gap there.

Now agents have **two active episodes** and a resource contention: resolving the staffing in Phase 2 degraded staffing for Phase 3.

### Phase 4 — Escalation (sim time ~08:00-08:30)
**Schedule domino:**
- The vendor delay in OR Suite 4 can't be resolved (past sterilization deadline) — case must be rescheduled or cancelled
- Cancelling/rescheduling OR Suite 4 frees the room and anesthesia team
- An emergency add-on case arrives (e.g., patient from ED needs urgent surgery)
- Agents must decide: backfill the freed slot with the emergency, or reschedule the cancelled case?

### Phase 5 — Resolution (sim time ~09:00+)
Agents should reach a stable state where all cases are either proceeding, rescheduled, or cancelled. Communications sent to all affected parties. Documentation complete.

## Technical Requirements

### Events WardSim Should Emit
Each disruption should produce the events that Rookery's event bridge can forward:
- `flag.raised` / `raise_flag` with the flag text including patient name (for episode detection)
- `flag.cleared` when a disruption is resolved
- `appointment.cancelled` if a case is cancelled
- Any new event types needed for emergency add-ons

### MCP Tools Needed
The existing MCP tools should be sufficient:
- `find_appointments`, `get_case_details`, `list_available_staff`, `assign_staff` — for staffing
- `assign_alternate_rep` — for vendor issues
- `list_available_slots`, `reschedule_appointment`, `swap_procedure_into_slot` — for schedule changes
- `send_communication` — for notifications
- `get_events` — for agents to see what's happened so far

If any new tools are needed (e.g., for emergency add-on registration), please let me know.

### Timing
- Disruptions should be spaced enough that agents have time to respond (at least 30-60 seconds of sim time at factor 1 between phases)
- The scenario should be completable in ~5-10 minutes of wall clock time at the default speed
- Flag clearing should NOT be automatic — wait for agents to call `assign_staff` or `assign_alternate_rep` before clearing flags (this was an issue with `perioperative_short` where WardSim auto-cancelled before agents could act)

### Data Setup
- At least 3 patients with overlapping care teams (shared nurses, shared anesthesia provider)
- Float pool with limited nurses (2-3) so that assigning one creates real contention
- At least one vendor-dependent case with sterilization deadline mechanics
- An emergency case that can be added mid-scenario

## What Would Make This Great

The key quality: **disruptions that interact**. The current scenario is a single problem with a single solution. A great complex scenario has problems where the solution to one creates or constrains another — forcing the agents to think across episodes and make trade-offs rather than just following a checklist.

## Scenario Name Suggestion

`perioperative_cascade` or `perioperative_complex`
