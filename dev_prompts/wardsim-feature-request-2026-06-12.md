# WardSim Feature Request — MCP Tool Enhancements

**Date:** 2026-06-12
**From:** Rookery perioperative demo
**Context:** Issues discovered during multi-pod cascade scenario testing

---

## 1. `reschedule_appointment`: add `location_id` parameter

**Priority:** High

**Problem:** The schedule-optimizer correctly identifies a free OR room and time
slot, but `reschedule_appointment` only accepts `new_start`/`new_end` — no room
parameter. WardSim assigns the room internally, which can place the case in a
different room that already has a conflicting appointment.

In testing, the optimizer identified OR Suite 5 at 09:30–11:00 as free and
called `reschedule_appointment` with that time, but WardSim placed the case in
OR Suite 1 which had Linda Walker's hernia repair at 10:00–11:30 — a direct
overlap.

**Request:** Add an optional `location_id` (or `or_suite`) parameter:
```
- location_id: (Optional) Numeric FHIR ID of the target Location (OR room).
  Find via list_or_rooms → location_id field. If omitted, WardSim assigns
  automatically (current behavior).
```

**Bonus:** If the specified room has a conflict at the requested time, return
an error (`{status: 'rejected', reason: 'OR Suite 5 occupied 09:30-11:00'}`)
rather than silently placing elsewhere.

---

## 2. `reschedule_appointment`: validate against existing schedule

**Priority:** Medium

**Problem:** Even without a room parameter, `reschedule_appointment` should not
create overlapping appointments in the same OR. The current behavior creates the
new appointment without checking for time conflicts in the assigned room.

**Request:** Before creating the new appointment, check that the assigned OR room
has no overlapping booked/arrived appointments at the requested time. If there's
a conflict, return `{status: 'rejected', reason: '...'}` so the optimizer can
try a different slot.

---

## 3. `list_available_slots`: include gap/free windows

**Priority:** Medium

**Problem:** `list_available_slots` returns each room's `booked_slots` but the
agent must calculate free windows by examining gaps between bookings. This
requires the LLM to do time arithmetic, which is error-prone.

**Request:** Add a `free_windows` array alongside `booked_slots`:
```json
{
  "or_suite": "OR Suite 5",
  "booked_slots": [...],
  "free_windows": [
    {"start": "2026-06-11T08:00:00Z", "end": "2026-06-11T09:00:00Z", "duration_min": 60},
    {"start": "2026-06-11T09:30:00Z", "end": "2026-06-11T17:00:00Z", "duration_min": 450}
  ]
}
```

This lets the agent match a case duration against available windows without
doing time math.

---

## 4. `list_available_staff`: add time-window filtering

**Priority:** Low

**Problem:** `list_available_staff` returns staff with their `booked_times` on a
date, but the agent must cross-reference manually to find who is free during a
specific window. For rescheduling, the optimizer needs "who is free 09:30–11:00
on June 11" — not "who has any availability on June 11."

**Request:** Add optional `start_time` and `end_time` parameters that filter to
staff with no overlapping bookings in that window. The existing response format
works; just pre-filter the results.
