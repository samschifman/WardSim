# WardSim Code Review — 2026-05-31

Reviewer: Claude (Opus 4.8), automated code review.
Scope: full repository at `main` (`1416149`). ~75 commits / +11.7k lines since the prior review
(`f8f357c`), dominated by a large UI build-out (scheduling board/timeline, EHR tables, patient
chart, dashboards) and a new `perioperative` scenario (~232 cases). Per the request, this review
gives **special attention to the client and its state management / refresh behavior**, while still
covering the backend.

No source changes were made (report only). The only environment actions were installing
`uv`/`pnpm` and bringing the stack up under Docker (Podman is unavailable) to validate behavior
live.

---

## 1. How this review was conducted

Machine: Docker 29.5, Node 22.10, Python 3.11; `uv`/`pnpm` installed during review.

Ran and verified:
- **Python**: `ruff` ✓, `mypy --strict` ✓ (45 files), `pytest` → **357 passed** locally.
- **UI**: `eslint` ✓ (1 minor warning), `tsc` ✓, `vite build` ✓ (succeeds; 1.48 MB single chunk).
  `vitest` **still cannot run on Node 22** (see CL‑9 / carry-over).
- **Full six-service stack** built and brought up under Docker; all healthy. Drove **all three
  scenarios** through the REST API and observed the SSE stream, FHIR growth, and the OR metrics.
- Confirmed the prior review's headline bugs are fixed (see §2), and exercised the live
  refresh path of the perioperative scenario.
- Inspected GitHub Actions history with `gh`.

---

## 2. Status of prior-review findings (good progress)

| Prior finding | Status | Evidence |
|---|---|---|
| **C‑1** CI red (plain `uv sync` missed deps) | ✅ Fixed | CI now uses `uv sync --all-packages`; recent `main` runs are green. |
| **C‑2** Knee "saved" path unreachable via the agent API | ✅ Fixed | Runner now registers raised flags into `label_refs` as `flag_{code}` (`scenario_runner.py:339`); handler resolves `flag_instruments-unavailable` (`knee_replacement/handlers/__init__.py:50`). **Verified live**: a contract‑valid `assign_alternate_rep` (no `flag_ref`) produced `command.applied → flag.cleared → caseStatus: saved, firstCaseOnTime: true`. |
| **H‑3** Per‑run metrics/events not reset | ✅ Fixed | `load_and_start` resets `_events_fired=[]` and `_metrics=MetricsComputer()` (`scenario_runner.py:117‑118`). |
| **H‑4** `recover()` not wired into daemon | ✅ Fixed | `main.py:107` calls `engine.recover()` and resumes a recovered run. |
| **H‑1 / H‑2** Shared SQLAlchemy `Session` across threads (flaky test) | ✅ Fixed 2026‑05‑31 | An `RLock` was added (commit `50f78bf`) but two paths still bypassed it and intermittently failed CI (e.g. run `26704007042`). Now fully closed on branch `fix-b1-session-threading`. See B‑1. |

---

## 3. Client & state management (focus area)

### 3.1 The refresh architecture (how it works)

State is split across three mechanisms:

1. **Polling (2 s)** — `useSimState`/`useClock`/`useMetrics` poll `/api/sim/*` every 2000 ms via
   `usePolling`. Drives the run state, clock, and OR scoreboard.
2. **SSE event stream** — `useEventStream` opens `EventSource('/api/stream')` and accumulates
   events; `SimContext` watches the stream and derives two counters:
   - **`dataVersion`** — bumped (debounced 500 ms) when the latest event is
     `appointment.updated|cancelled|created` or `encounter.updated` (`SimContext.tsx:108‑120`).
     Consumed by the **live scheduling views** (`OrBoard`, `OrTimeline`, `UtilizationHeatmap`,
     `CareTeamPanel`) which pass it as the `refreshKey` to their FHIR hooks → refetch.
   - **`loadVersion`** — bumped only on the `→ RUNNING` transition (`SimContext.tsx:99‑105`).
     Consumed by the **snapshot views** (EHR, patient chart + all sections, staff directory, all
     detail pages) so they load once per run and don't flash on every appointment change.
3. **FHIR fetch hooks** — `useFhirSearch` / `useFhirSearchParams` / `useFhirRead` fetch through the
   read‑only `/fhir` proxy; their reducers **keep prior data while `loading`** (the deliberate
   "flash‑free" behavior) and replace on success.

This is a coherent and largely well‑executed design. I **verified live** that it works: running the
perioperative scenario, no `*.updated` events fire during the quiet pre‑op weeks, then on the first
surgery day (sim 2026‑06‑01) `appointment.updated`/`encounter.updated` begin streaming and
`dataVersion` drives the scheduling views to refetch. EHR pagination (`_count`/`_offset`/`_sort`/
`_total=accurate` + `name:contains`, 300 ms‑debounced) is solid — I confirmed `_offset` truly
paginates on HAPI v7 (`total=232`, distinct pages).

### 3.2 Client issues found

**CL‑1 [Medium] — Unbounded SSE event buffer; O(n²) event rendering.**
`useEventStream`'s reducer prepends every event with **no cap**
(`{ events: [action.event, ...state.events] }`, `useEventStream.ts:18`). Over a long
perioperative run this array grows into the thousands and is held in memory indefinitely.
`DashboardPage` passes the **entire** array to `MetricsCharts`, `EventTimeline`, and `Timeline`
(`DashboardPage.tsx:48,59,62`); `EventTimeline` rebuilds its full series in a `useMemo` keyed on
`events` (`EventTimeline.tsx:28‑86`), so each new event re‑processes all prior events → O(n²) work
and growing render cost. Recommend capping the buffer (e.g. keep the last N, or a ring buffer) and/
or virtualizing the timeline.

**CL‑2 [Medium] — FHIR fetch hooks have no request cancellation / stale‑response guard.**
`useFhirSearch`, `useFhirSearchParams`, and `useFhirRead` fire `fetch` in an effect keyed on
`params`/`refreshKey` but never abort the previous request or check whether a resolved response is
still the latest (no `AbortController`, no request‑id/"ignore" flag). When `refreshKey` (dataVersion)
and user‑driven `params` change in quick succession, **multiple in‑flight requests can resolve out
of order and the last to *resolve* wins — not the last *issued*** — leaving the view showing stale
results. The 500 ms `dataVersion` debounce reduces but does not eliminate this (page/sort/search
changes are independent). This is the most consequential correctness risk in the client. Standard
fix: capture an `ignore`/`AbortController` in the effect and discard late responses.

**CL‑3 [Medium] — `OrTimeline` drops all but one encounter per room.**
In the encounter loop, `if (result.some((i) => i.group === locRef)) continue;`
(`OrTimeline.tsx:223`) skips an encounter whenever *any* item already exists in that room — so once
a room has an appointment (or one encounter), **no further encounters render for that room**. With
`stackItems` enabled specifically to show overlapping cases, this dedup contradicts the intent and
hides legitimate concurrent/sequential cases and phase encounters. Likely a bug.

**CL‑4 [Medium] — Snapshot views never update mid‑run; most lack a manual refresh.**
Patient chart and **all** its sections (vitals, labs, conditions, meds, devices, …), the staff
directory, and every detail page use `loadVersion`, so they refresh only at run start. Only `EhrPage`
and `FhirPage` expose a manual **Refresh** button. Clinical data created *during* a run (e.g. the
perioperative scenario writes Observations/lab results as cases progress) will **not appear** in an
open patient chart until a new run starts or the user navigates away and back. If "watch a patient's
chart fill in live" is a demo goal, this is a gap; at minimum add a Refresh control to these pages.

**CL‑5 [Low/Medium] — `dataVersion` ignores most resource changes.**
It bumps only on appointment/encounter events. Changes to `Device`, `Flag`, `Observation`,
`Condition`, `Location.operationalStatus`, etc. trigger **no** live refresh anywhere — e.g. the OR
board won't reflect a device flag or a room‑status change live. Combined with B‑2 (the engine emits
no event at all for `create_resource`), purely‑created resources never trigger a live refresh; the
perioperative views only update because that scenario drives **status transitions** via
`update_resource`/`set_appointment_status`.

**CL‑6 [Low] — Transient fetch errors blank the view.**
`useFhirSearch`/`useFhirSearchParams` reducers set `data: []` on `error` (`useFhirSearch.ts:28`),
so a single failed refetch (e.g. a momentary 504 from the proxy during a busy high‑factor run)
wipes the table to empty instead of retaining the last good data. Consider keeping stale data on
error.

**CL‑7 [Low] — `SimContext` debounce inspects only `events[0]`.**
The effect checks only the newest event (`SimContext.tsx:110`). If a relevant appointment event and
a non‑matching event are dispatched within the same React batch, the matching one can be "masked"
and no `dataVersion` bump occurs. Low‑risk in practice (events generally arrive one per SSE
callback), but a `for`‑scan of newly‑added events, or bumping on any relevant type seen, is more
robust.

**CL‑8 [Low] — Minor smells.**
- `EhrPage` uses `combinedKey = refreshKey + loadVersion` (`EhrPage.tsx:14`) — summing two
  counters. It happens to work because both are monotonic, but it's fragile; prefer a composite
  dependency array or a single key.
- `useFhirRead` leaves `loading: true` forever when `id` is `undefined` (the effect early‑returns
  without dispatching) (`useFhirRead.ts:41`).
- `ScenarioPicker.tsx` exports a non‑component (`formatScenarioName`) → the one eslint
  `react-refresh` warning.

**CL‑9 [carry‑over] — UI tests don't run on Node 22.**
`vitest` still aborts with `ERR_REQUIRE_ESM` (`jsdom@29 → html-encoding-sniffer@6 → @exodus/bytes`).
CI passes on Node 20, but `make test` is broken on the Node‑22 dev machine. Pin Node 20
(`.nvmrc`/`engines`) or move to a Node‑22‑compatible jsdom/test stack.

### 3.3 Client scalability notes

- **`_count: "500"` hardcoded** in `OrBoard`/`OrTimeline` (`OrTimeline.tsx:153,159`) with no
  pagination. Perioperative seeds 232 appointments + 232 encounters, and a multi‑phase model can
  exceed 500 encounters — the timeline would silently truncate. The live views also refetch *three*
  ~500‑row FHIR searches per `dataVersion` bump, across four components, which on a high‑factor
  surgery day (dozens of `*.updated` events) is a lot of proxy/HAPI load; the 500 ms debounce is the
  only throttle.
- **Bundle**: `vite build` emits a single 1.48 MB JS chunk (ECharts + react‑calendar‑timeline +
  Mantine all eager). Consider route‑level code‑splitting / `manualChunks`.

---

## 4. Backend findings

**B‑1 [High, carry‑over] — ✅ FIXED (2026-05-31, branch `fix-b1-session-threading`).**
`SimEngine` shares one `self._session` between the clock thread (timeline/pump/command callbacks),
the NATS bridge thread (control/query handlers), and the main thread — Sessions are not
thread‑safe. The shared session is serialized by an `RLock`, but two paths bypassed that
serialization and were the root cause of the intermittent `'prepared' state` failures (e.g. CI run
`26704007042`):
- `SimEngine.close()` tore down the session/engine **outside** the lock, racing any in‑flight
  locked op on another thread.
- the test helper `_collect_events()` read `engine._session.execute()` **directly** on the test
  thread the instant the run reached a terminal state, racing the clock thread's still‑in‑flight
  `emit_event(SIM_COMPLETED)`.

The fix completes the lock‑based serialization: `close()` now stops the clock thread first (so it
can't be holding or waiting on the lock — avoiding deadlock) and then tears the session down
**under the lock**; the test reads through the thread‑safe `engine.get_events()` API instead of
touching the Session. Verified: 20× repeats of the previously‑flaky `test_scenario_runner` tests
all pass; full suite 357 passed. (Other findings below remain open.)

**B‑2 [Medium] — `MARK_DEVICE_AVAILABLE` emits the wrong event.**
`event_mapping.py:37‑40` maps **both** `MARK_DEVICE_UNAVAILABLE` and `MARK_DEVICE_AVAILABLE` to
`EventType.DEVICE_UNAVAILABLE`. Confirmed live in the knee "saved" run: after the device is made
available, a second `device.unavailable` event appears. There is no `DEVICE_AVAILABLE` event type;
marking a device available is indistinguishable from marking it unavailable on the stream.

**B‑3 [Medium] — Dead/unemitted event types; `create_resource` emits nothing.**
`APPOINTMENT_CREATED`, `STAFF_ASSIGNED`, `SUPPLY_DELAYED`, `INSTRUMENTS_UNSTERILIZED` are defined in
the `EventType` enum (and the UI listens for `appointment.created`) but are **never emitted** by the
engine or any scenario. `effect_to_event_type` returns `None` for `create_resource`/`update_resource`
of non‑appointment/encounter refs (`event_mapping.py:45‑53`), so creating a new appointment/encounter
fires no event and never bumps the client's `dataVersion`. Either emit `appointment.created` on
`create_resource` of an `Appointment` (so live views react to genuinely new cases) or remove the
dead types and the UI listener.

**B‑4 [Low] — `/api/events` is capped at 500.** The query path returns at most 500 events
(`persistence.query_events` `limit=500`); observed live as the events count plateauing at exactly
500. The live UI uses SSE (unbounded), so the dashboard is unaffected, but any agent polling
`/api/events?since=` cannot page past 500 in one call and there's no `next` cursor — document or
implement cursoring.

**B‑5 [Low] — `tz.local_offset_str` makes seed times environment‑dependent and DST‑fragile.**
Seed/timeline datetimes are stamped with a **fixed** UTC offset computed from "now" and
`WARDSIM_TZ` (`wardsim_fhir/tz.py`). The same scenario therefore seeds **different absolute times**
on hosts in different zones (hurts the project's reproducibility goal), and a single fixed offset is
wrong for a multi‑week scenario that crosses a DST boundary. Prefer storing zone‑aware datetimes or
normalizing to UTC.

**B‑6 [Low] — Test‑run noise.** ~9.8k `PydanticDeprecatedSince20` warnings (`fhir_core` calling the
deprecated `.dict()`), plus the Starlette/httpx TestClient deprecation. Harmless today but a
future‑breakage signal; consider pinning/upgrading `fhir.resources`/`fhir_core` and filtering known
warnings so real ones surface.

**B‑7 [Low, carry‑over] — R4B Python models vs. R4 server.** Still using `fhir.resources.R4B`
against an R4‑configured HAPI. Works in practice for the modeled resources, but remains an
inconsistency with the documented R4 data model.

---

## 5. What's good

- The prior review's two Critical and two High issues are genuinely fixed and **verified live** —
  CI is green, and the knee scenario now resolves to *saved* purely through the agent API.
- The UI is a substantial, cleanly‑typed (`tsc` strict) build with a thoughtful, intentional split
  between live (`dataVersion`) and snapshot (`loadVersion`) refresh, and genuinely flash‑free
  refetch (data retained during `loading`).
- EHR tables do proper **server‑side** pagination/sort/search with accurate totals — verified
  against live HAPI.
- The `perioperative` scenario is impressive in scope (232 cases, full pre‑op→PACU journey via a
  programmatic `timelineLoader`) and drives the live scheduling views convincingly.
- Sensible operational details: SSE proxying with `proxy_buffering off`, longer NATS timeouts for
  slow seeding operations, parameterized compose, and an `ErrorBoundary` + connection‑status UI.

---

## 6. Requirements coverage (vs. Definition of Done)

| Requirement | Status | Notes |
|---|---|---|
| Knee scenario end‑to‑end via agent API, state in FHIR | ✅ | Both cancel and **saved** paths verified live via REST. |
| One‑command local deploy (Docker/Podman) | ✅ | Docker compose verified; Podman untested here. |
| Soft reset from UI | ✅ | Reset works; metrics now reset between runs. |
| State persists / crash recovery | ✅ (now wired) | `recover()` called at daemon startup; Postgres‑backed in compose. |
| Helm/OpenShift | ❓ Not validated | `helm` not installed; chart reviewed by reading only. |
| Reproducibility (same seed ⇒ identical run) | ⚠️ | Undercut by `tz` local‑offset seeding (B‑5). |
| Live, watchable demo UI | ✅ (with caveats) | Live scheduling verified; snapshot/clinical views don't update mid‑run (CL‑4) and event buffer is unbounded (CL‑1). |
| Green, trustworthy CI | ✅ | The B‑1 threading flake is fixed (2026‑05‑31); the remaining CI is green. |

---

## 7. Recommended priority order

1. **B‑1** — ✅ **Done** (2026‑05‑31): cross‑thread `Session` sharing fixed (lock‑guarded `close()`
   + thread‑safe test read).
2. **CL‑2** — add stale‑response/abort guards to the three FHIR hooks (out‑of‑order responses are a
   silent correctness bug in the live views).
3. **CL‑1** — cap the SSE event buffer and stop re‑processing all events per tick (long‑run memory
   and perf).
4. **CL‑3 / CL‑4** — fix the OR‑timeline encounter dedup; decide whether clinical/snapshot views
   should refresh mid‑run (add Refresh buttons at minimum).
5. **B‑2 / B‑3** — correct the device‑available event mapping; emit `appointment.created` or delete
   the dead event types and the UI listener.
6. **Scale/cleanups** — `_count` pagination in scheduling views (CL‑scalability), Node‑20 pin for
   UI tests (CL‑9), `tz` reproducibility (B‑5), bundle code‑splitting, deprecation‑warning cleanup
   (B‑6), and the minor smells in CL‑8.
