# Request: OR overlap check defeated by HAPI search-result caching

## Problem observed (Rookery soak run, 2026-06-12 ~22:43Z)

Two agent-initiated reschedules landed in the **same OR and overlapping
slot**: Diana Martinez (Appointment 32425, 2026-06-11 13:00–15:30Z, OR
Suite 1 / Location/30074) and Patricia Adams (Appointment 32431,
2026-06-11 13:00–14:30Z, same OR). `handle_reschedule_appointment`'s
`_check_or_overlap` validation did not reject the second one.

## Root cause (verified empirically)

HAPI FHIR caches **search result sets per search URL** for
`reuse_cached_search_results_millis` (default **60000 ms**). The overlap
check's search URL is fully determined by the target *date*
(`Appointment?date=ge<d>&date=lt<d+1>&_count=200`), so two reschedules
onto the same date within 60s run the **identical** search — and the
second gets the first's cached, pre-write result set.

Sequence from our run (sim-engine processed both commands in one pump
drain, 261 ms apart):

1. 22:44:30.4 — Diana's handler runs `_check_or_overlap` → search for
   June 11 → primes HAPI's cache (no conflicts; correct).
2. 22:44:30.533 — Diana's new appointment 32425 created (booked,
   13:00–15:30, Location/30074).
3. 22:44:30.7 — Patricia's handler runs the **identical** search →
   HAPI returns the **cached** result set from step 1 → 32425 invisible
   → no conflict → 32431 created at .794, double-booked.

Reproduction against a live HAPI (v7.4.0, your deploy config):

```
GET  /fhir/Appointment?date=ge2026-06-11&date=lt2026-06-12&_count=200   → total 15
POST /fhir/Appointment  (booked, June 11, Location participant)         → id 32961
GET  same URL immediately                                               → total 15  ← stale
GET  same URL with header "Cache-Control: no-cache"                     → total 16  ← correct
```

## Requested change

Make consistency-critical reads bypass the search cache. Options:

1. **Targeted (recommended):** send `Cache-Control: no-cache` on the
   searches inside `_check_or_overlap` (and any other read-before-write
   validation, e.g. slot/staff availability used by
   `list_available_slots` / `assign_staff` — they have the same
   staleness window).
2. **Backend-wide:** `LiveFHIRBackend.search` always sends
   `Cache-Control: no-cache` — simpler to reason about; the cache buys
   little for a single-tenant sim store.
3. **Server config:** set `reuse_cached_search_results_millis: 0` in the
   HAPI deployment — but a code-level fix keeps the guarantee even on
   default-configured servers.

A regression test along the lines of: reschedule A into a slot, then in
the same command drain reschedule B into an overlapping slot in the same
OR → second is rejected with the "occupied" message.

## Secondary observation (worth a look while you're in there)

The agents received detailed *success* results for both reschedules at
~22:43:19–28, but the commands were applied at 22:44:30 (~70–90 s later,
in one pump drain). Two implications:

- The MCP tool's result is optimistic — if apply-time validation rejects
  a command (as it should have here), the agent has already been told it
  succeeded. A `command.rejected` event fires, but agent-facing flows
  treat the tool result as authoritative. Synchronous validation (or
  having the tool result reflect apply-time outcome) would close that
  gap.
- If the ~70 s queue-to-apply latency at slow clock factor isn't
  intended (inject_command schedules an "immediate pump tick"), that may
  be a separate scheduling issue.
