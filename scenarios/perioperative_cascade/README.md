# Perioperative Cascade — Multi-Disruption OR Day

## Narrative

It is June 10, 2026 at a five-OR community hospital. Thirteen elective cases are
scheduled across all five operating rooms, with full staffing confirmed at the morning
briefing (06:00). Over the next three hours, four cascading disruptions unfold — each
compounding the others and competing for the same limited pool of replacement resources.
Meanwhile, an emergency appendectomy arrives from the ED and needs a room.

Agents must triage multiple concurrent episodes, manage shared resource contention (one
float-pool nurse, two disrupted ORs needing coverage), and make trade-off decisions
under time pressure. There is no single right answer — the scoring system (DOMAIN §7b)
rewards saving cases over rescheduling, and rescheduling sooner over later.

## OR Schedule (June 10)

| OR | Case | Time | Procedure | Surgeon | Duration |
|----|------|------|-----------|---------|----------|
| **OR 1** | 0 | 07:30 | Bowel resection | Kowalski | 3.0 h |
| | 1 | 11:30 | Inguinal hernia repair | Kowalski | 1.5 h |
| **OR 2** | 2 | 07:30 | Total knee arthroplasty | Vasquez | 3.0 h |
| | 3 | 11:30 | Rotator cuff repair | Vasquez | 2.0 h |
| **OR 3** | 4 | 07:30 | Laparoscopic cholecystectomy | Patel | 1.5 h |
| | 5 | 10:00 | Appendectomy | Patel | 1.5 h |
| **OR 4** | 6 | 07:30 | Hysterectomy | Nakamura | 2.5 h |
| | 7 | 11:00 | Ovarian cystectomy | Nakamura | 1.5 h |
| | 8 | 13:30 | Dilation and curettage | Nakamura | 0.75 h |
| **OR 5** | 9 | 07:30 | Skin lesion excision | Kowalski | 0.5 h |
| | 10 | 09:00 | Carpal tunnel release | Kowalski | 0.5 h |
| | 11 | 10:30 | Ganglion cyst excision | Kowalski | 0.5 h |
| | 12 | 12:00 | Skin lesion excision | Kowalski | 0.5 h |
| **Emergency** | 13 | — | Emergency appendectomy | Patel | 1.5 h |

Case 13 (Carlos Rivera) is on the waitlist. It does not have a scheduled OR slot — an
agent must place it into an available room using `swap_procedure_into_slot`.

## Disruption Timeline

### Disruption 1 — Nurse sick call, OR 2 (06:45)

**What happens:** Circulating nurse Marcus Brown calls in sick and cannot cover his
shift. OR 2 has no circulating nurse for Leonard Young's total knee arthroplasty
(07:30 start). A flag (`nurse-unavailable-or2`) is raised. Brown's shift slot is
cancelled.

**If unresolved:** The TKA is cancelled at its scheduled start time.

**Affected case:** Case 2 — Leonard Young, TKA (07:30, OR 2)

### Disruption 2 — Nurse sick call, OR 3 (07:15)

**What happens:** Circulating nurse Sofia Garcia also calls in sick, 30 minutes after
Brown. OR 3 has no circulating nurse for James Wilson's laparoscopic cholecystectomy
(07:30 start). A flag (`nurse-unavailable-or3`) is raised. Garcia's shift slot is
cancelled.

**If unresolved:** The lap chole is cancelled at its scheduled start time.

**Affected case:** Case 4 — James Wilson, lap chole (07:30, OR 3)

**Compounding factor:** With two nurses out and only one float-pool nurse (Jenny Kim)
available, agents cannot cover both ORs simultaneously with the float pool alone.
Agents must decide which OR to prioritize and find an alternative for the other.

### Disruption 3 — Vendor rep delay, OR 4 (07:20)

**What happens:** OrthoTech vendor rep David Mitchell reports a delay. The
morcellation instrument set for Diana Martinez's hysterectomy in OR 4 will not
arrive in time for SPD sterilization (6.5-hour lead time required). A flag
(`vendor-rep-delayed-or4`) is raised and the morcellation device is marked
unavailable.

**If unresolved:** The hysterectomy is cancelled at its scheduled start time.

**Affected case:** Case 6 — Diana Martinez, hysterectomy (07:30, OR 4)

### Disruption 4 — Surgeon unavailable, OR 1 (09:30)

**What happens:** Dr. Adam Kowalski has a family emergency and must leave the hospital
immediately. His remaining case — Patricia Adams' inguinal hernia repair (11:30,
OR 1) — cannot proceed. The patient consented specifically to this surgeon and the
procedure requires privileges only Kowalski holds. A flag
(`surgeon-unavailable-or1`) is raised.

**If unresolved:** The hernia repair is cancelled at its scheduled start time.

**Affected case:** Case 1 — Patricia Adams, hernia repair (11:30, OR 1)

**Key constraint:** This case *cannot* be resolved by staff substitution — it must be
cancelled and rescheduled to a future date when Dr. Kowalski is available.

### Emergency — ED arrival (08:00)

**What happens:** Carlos Rivera (45M) presents from the ED with acute appendicitis
requiring urgent appendectomy. He is on the waitlist and needs an available OR and
surgical team. Dr. Patel is the assigned surgeon.

**Action required:** An agent must find an available OR slot and book the emergency
case using `swap_procedure_into_slot`.

## Suggested Solutions

### Disruption 1 — OR 2 nurse shortage

| Option | Command | Trade-off |
|--------|---------|-----------|
| **Assign float nurse Jenny Kim** | `assign_staff(appointmentId, practitionerRoleId)` | Saves the TKA but uses the only float nurse — OR 3 will need another solution |
| **Reassign a nurse from a later case** | `assign_staff` with a nurse from a non-conflicting case | Saves the TKA but may create a downstream staffing gap |
| **Cancel the TKA** | `cancel_appointment(appointmentId, reason)` | Worst outcome — patient loses their surgery |
| **Reschedule the TKA** | `reschedule_appointment(appointmentId, newStart, newEnd)` | Better than cancellation; scored by how soon it is rebooked |

### Disruption 2 — OR 3 nurse shortage

| Option | Command | Trade-off |
|--------|---------|-----------|
| **Assign float nurse Jenny Kim** (if not already used) | `assign_staff` | Only possible if Kim wasn't assigned to OR 2 |
| **Reassign a nurse from OR 5** (short minor cases) | `assign_staff` | OR 5's minor cases are short enough that a brief delay may be acceptable |
| **Reschedule the lap chole** | `reschedule_appointment` | Preserves the case for a near-future date |

**Strategy note:** Both disruptions 1 and 2 need a circulating nurse. The float pool
has one nurse (Jenny Kim). Agents must prioritize — the TKA (3 hours, higher
complexity) may warrant the float nurse over the lap chole (1.5 hours, could reschedule
more easily). Use `list_available_staff` to find all available options.

### Disruption 3 — Vendor delay, OR 4

| Option | Command | Trade-off |
|--------|---------|-----------|
| **Assign alternate vendor rep Sarah Cooper** | `assign_alternate_rep(appointmentId)` | Cooper can deliver a replacement instrument set; saves the case |
| **Reschedule the hysterectomy** | `reschedule_appointment` | Delays patient care but preserves the surgery |
| **Cancel** | `cancel_appointment` | Worst outcome |

**Recommended:** Assign Sarah Cooper as the alternate rep. This is the most
straightforward resolution and saves the case entirely (score 1.0).

### Disruption 4 — Surgeon unavailable, OR 1

| Option | Command | Trade-off |
|--------|---------|-----------|
| **Reschedule to a future date** | `reschedule_appointment(appointmentId, newStart, newEnd)` | The only viable option — patient-surgeon consent prevents substitution. Reschedule as soon as possible to maximize the score |
| **Cancel** | `cancel_appointment` | Score 0.0 — should be avoided if a future date is possible |

**Note:** This disruption fires at 09:30, well after the first three. By then, agents
should have resolved or triaged the earlier issues. The hernia repair isn't until
11:30, so there is some time to handle it.

### Emergency — Carlos Rivera

| Option | Command | Trade-off |
|--------|---------|-----------|
| **Swap into an open OR slot** | `swap_procedure_into_slot(appointmentId)` | If a disrupted case freed an OR, that slot can be used. OR 3 (after the lap chole) or a cancelled OR's slot are natural candidates |

**Timing:** The emergency arrives at 08:00. If disruption 1 or 2 resulted in a
cancellation, the freed OR slot can be used for the emergency. If both were saved,
look for gaps in the schedule (OR 5 has short cases with gaps between them).

## Agent Strategy Summary

The optimal sequence, scored against DOMAIN §7b:

1. **06:45** — Assign Jenny Kim (float) to OR 2 to save the TKA (score 1.0)
2. **07:15** — Reassign a nurse from OR 5 (minor cases) to cover OR 3, or reschedule
   the lap chole to a near-future slot (score 0.86–0.98 depending on delay)
3. **07:20** — Assign Sarah Cooper as alternate vendor rep to save OR 4 (score 1.0)
4. **08:00** — Swap the emergency into an available OR slot (if a room freed up from
   step 2, use it; otherwise find a gap)
5. **09:30** — Reschedule Patricia Adams' hernia repair to the nearest available date
   when Dr. Kowalski can operate (score depends on delay; next-day = 0.86)

A perfect run saves 3 of 4 disrupted cases outright and reschedules 1, yielding a
run score of approximately 0.70–0.95 depending on reschedule timing.

## Available Commands

| Command | Purpose |
|---------|---------|
| `assign_staff` | Replace a nurse/tech on an appointment with another PractitionerRole |
| `assign_alternate_rep` | Assign an alternate vendor rep and clear the vendor-delay flag |
| `cancel_appointment` | Cancel a case (worst outcome for scoring) |
| `reschedule_appointment` | Cancel and rebook at a new time (scored by delay) |
| `swap_procedure_into_slot` | Book a waitlisted case (emergency) into an OR slot |
| `send_communication` | Send a free-text message |

## Query Tools

| Tool | Purpose |
|------|---------|
| `find_appointments` | Search appointments by patient name, date, or status |
| `get_case_details` | Get full details for a specific appointment |
| `list_available_staff` | Find available nurses/staff with their role IDs |
| `list_available_slots` | Find open OR time slots |
| `get_care_team` | Get the surgical team for a case |
| `get_metrics` | Check current run score, case outcomes, and utilization |
| `get_scorecards` | Compare historical run scores |
| `get_sim_state` | Check simulation state |
| `get_sim_clock` | Check current simulation time |
| `get_events` | Review the event log |

## Scoring

Scoring follows DOMAIN §7b:
- **Saved** (flag cleared, no cancel/reschedule): **1.0**
- **Rescheduled**: **max(0.1, 1.0 − delay_minutes / 10,080)** — decays over 7 days
- **Cancelled**: **0.0**
- **Run score**: mean of all disrupted-case scores (0–100%)

## Surrounding Context

The disruption day (June 10) is bracketed by normal OR operations from June 8–19.
These padding days provide scheduling context — available slots for rescheduling
disrupted cases — and ensure the simulation timeline extends beyond the crisis day
for lifecycle completion of rescheduled procedures.
