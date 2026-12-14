# WardSim UI Improvements — Development Plan

> **This document describes WardSim v0.5, which was retired in phase H22 (December 2026).**
> The scenario engine, the command catalogue, MCP, the scorecards and the scenario packs it
> describes no longer exist in this repository; they are preserved at the git tag `v0.5.0`.
> What is built now is described in [`docs/full-hospital/ARCHITECTURE.md`](./full-hospital/ARCHITECTURE.md)
> and [`docs/full-hospital/DEVELOPMENT_PLAN.md`](./full-hospital/DEVELOPMENT_PLAN.md). Kept for history.

**Date:** 2026-05-30 (updated 2026-05-30)
**Based on:** [UX Usability Report](UX_USABILITY_REPORT.md)

---

## Overview

This plan implements the findings from the usability report in five phases, ordered by dependency
and impact. Each phase produces a testable, committable increment.

### Key Decisions (from stakeholder review)

1. **No MedPlum client.** All views are read-only; MedPlum is tightly coupled to its own client.
   Build custom display-only components inspired by MedPlum, OpenMRS O3, and Epic EHR patterns.
   The UI must look and feel like a real EHR.

2. **Backend work is fully in scope** for scheduling. Simulations should be rich and represent the
   complexities of real hospital operations. Use FHIR R4 extensions for additional data; document
   all extensions in `docs/FHIR.md`.

3. **Two charting libraries:** `react-calendar-timeline` (MIT, native resource-row timeline) for
   the OR Gantt/scheduling view, plus Apache ECharts (Apache-2.0, tree-shakeable) for KPI charts,
   event log visualization, and future charting needs.

4. **Dual error approach:** Errors associated with events propagate as payload on those events.
   Standalone errors use a new `error.occurred` event type. All backend error sources (DB access,
   FHIR calls, NATS) must be reviewed to ensure they raise errors correctly.

5. **Custom dual-theme design system.** Two Mantine themes: an EHR theme (clinical blue, dense,
   information-dense — inspired by Epic's visual language) and a Dashboard theme (operational,
   slightly more spacious). The EHR and Dashboard should feel distinct. No use of the word "Epic"
   or its logo.

---

## Phase A: Design System, Quick Wins & Bug Fixes

**Effort:** Small — ~1 session
**Goal:** Establish the dual-theme design system, fix bugs, rename labels, improve text.

### A-1. Define dual Mantine theme (NEW)

**Files (new):** `ui/src/theme/ehrTheme.ts`, `ui/src/theme/dashboardTheme.ts`, `ui/src/theme/index.ts`

**EHR Theme** — clinical, dense, Epic-inspired:
- Primary: clinical blue scale (`#2B579A` center, `#1B3A6B` dark toolbar)
- Dense spacing: body text 13px, table text 12px, tight vertical spacing
- Minimal border-radius (3–4px) — flat, utilitarian, not rounded/playful
- Cards: white background, 1px light gray border, no shadows
- Tables: striped, hover highlight, compact rows
- Status colors: critical red (`#D32F2F`), warning amber (`#ED6C02`), normal green (`#2E7D32`)
- Font: Inter (or system sans-serif stack)
- Headings: modest sizes (h1: 22px, h2: 18px, h3: 15px) — information-dense, not headline-driven

**Dashboard Theme** — operational, slightly more spacious:
- Primary: a distinct color (e.g., slate/indigo) to differentiate from EHR blue
- Slightly larger spacing and font sizes than EHR
- Cards with subtle shadows for visual hierarchy
- Same font family for consistency

**Files:** `ui/src/App.tsx` — wrap EHR routes in EHR theme provider, Dashboard in dashboard theme

### A-2. Fix "[object Object]" bug in flag events (Report §3.5)
- **File:** `ui/src/components/eventSummary.ts`
- Add `extractCode()` helper that handles string values, FHIR CodeableConcept objects
  (`{coding: [...], text: "..."}`) and other object shapes
- Update `flag.raised` and `flag.cleared` cases in `summarize()` to use it

### A-3. Rename "FHIR" to "EHR" throughout (Report §1.1)
- **Files:** `ui/src/layout/AppShell.tsx`, `ui/src/pages/FhirPage.tsx`
- Nav label: "FHIR" → "EHR"
- Page title: "FHIR Resources" → "Electronic Health Record"
- Route path: `/fhir` → `/ehr` (update `AppShell.tsx` and `App.tsx`)
- Rename page file: `FhirPage.tsx` → `EhrPage.tsx`
- Keep internal module names (`fhir/`, `useFhirSearch`) — these refer to the FHIR standard, not
  user-facing labels

### A-4. Human-readable scenario names (Report §3.1)
- **File:** `ui/src/components/ScenarioPicker.tsx`
- Transform scenario IDs for display: replace underscores with spaces, title-case
- Store the raw ID for API calls, show the formatted name to the user
- Use Mantine Select's `data` format with `{ value, label }` objects

### A-5. Show active scenario name in dashboard title (Report §3.2)
- **File:** `ui/src/pages/DashboardPage.tsx`
- When `picker.selected` is set and scenario is loaded, show the formatted name as subtitle
- E.g., "Dashboard — Knee Replacement"

### A-6. Add error notifications (Report §4.1, §4.2)
- Install `@mantine/notifications`
- **File:** `ui/src/App.tsx` — wrap with `<Notifications />`
- **File:** `ui/src/components/ControlButtons.tsx` — replace `.catch(() => {})` with
  `notifications.show({ title: 'Error', message: err.message, color: 'red' })`
- **File:** `ui/src/components/ScenarioPicker.tsx` — same pattern for load failures

### A-7. Event log sort toggle (Report §3.3)
- **File:** `ui/src/components/Timeline.tsx`
- Add a sort direction toggle button (↑/↓) in the header
- Default: newest-first (current behavior). Toggle reverses the event array.

### A-8. Improve event descriptions (Report §3.4)
- **File:** `ui/src/components/eventSummary.ts`
- Add a `FLAG_LABELS` map to convert flag codes to human-readable names
  (e.g., `rep_delayed` → "Vendor Representative Delayed",
  `instruments-unavailable` → "Instruments Unavailable")
- Improve device/appointment summaries to prefer display names over raw FHIR references

### A-9. Format timestamps (Report §5.4)
- **File:** `ui/src/components/TimelineEntry.tsx`
- Format ISO timestamps as short datetime (e.g., "Jan 15, 08:00")
- Show full ISO in a tooltip on hover

### A-10. Improve metrics bar layout (Report §5.2)
- **File:** `ui/src/components/MetricsBar.tsx`
- Replace inline text row with stat cards using Mantine `Paper` components
- Label above, value below, badge for case status

**Acceptance criteria:**
- Two distinct Mantine themes applied: EHR pages feel clinical/dense, Dashboard feels operational
- No "[object Object]" in event log
- Navigation says "EHR", page title says "Electronic Health Record"
- Scenario names display as "Knee Replacement" not "knee_replacement"
- Dashboard shows active scenario name in title
- Failed API calls show red notification toast
- Event log can be sorted ascending/descending
- Event descriptions use human-readable text
- Timestamps are formatted as short datetimes
- Metrics show as distinct cards, not a flat text row
- All existing tests pass; `make ci` green

---

## Phase B: Clinical Detail Pages

**Effort:** Medium — ~2 sessions
**Goal:** Add patient chart and appointment detail pages with cross-resource navigation. Must look
and feel like a real EHR — modeled on Epic's chart layout (patient banner, tabbed sections,
dense clinical data).

### B-1. Routing restructure (Report §6.1)
- **File:** `ui/src/App.tsx`
- Add routes: `/ehr/patient/:id`, `/ehr/appointment/:id`, `/ehr/practitioner/:id`
- EHR page becomes the list/overview at `/ehr`

### B-2. FHIR data hooks for detail views (Report §6.2)
- **File (new):** `ui/src/fhir/useFhirRead.ts`
  - `useFhirRead<T>(resourceType, id)` — fetch single resource by ID
- **File (new):** `ui/src/fhir/useFhirSearchParams.ts`
  - `useFhirSearchParams<T>(resourceType, params)` — search with query params
  - Supports `?patient=Patient/123`, `?_include=...`, etc.

### B-3. Patient chart page (Report §1.2)
- **File (new):** `ui/src/pages/PatientChartPage.tsx`
- Layout modeled on Epic's chart pattern:
  - **Patient banner** (pinned top bar): Name, MRN, DOB, Age, Gender, allergies summary badge
  - **Tabbed sections** (horizontal tab bar below banner):
    - **Summary:** Snapshot card layout showing active conditions, current meds, last vitals,
      upcoming appointments — all on one screen
    - **Conditions/Problems:** `GET /fhir/Condition?patient=Patient/:id`
    - **Vitals:** `GET /fhir/Observation?patient=Patient/:id&category=vital-signs`
    - **Lab Results:** `GET /fhir/Observation?patient=Patient/:id&category=laboratory`
    - **Appointments:** `GET /fhir/Appointment?patient=Patient/:id`
    - **Devices:** `GET /fhir/Device?patient=Patient/:id`
    - **Medications/Allergies:** (may show "No data" if not in seed)
  - All appointments/devices/practitioners clickable to their detail pages
  - Dense table layouts with compact row spacing (EHR theme)

### B-4. Appointment detail page (Report §1.3)
- **File (new):** `ui/src/pages/AppointmentDetailPage.tsx`
- Display:
  - Status badge, start/end times, procedure type
  - Patient (linked to patient chart)
  - Location (OR room name — displayed as text; scheduling link added in Phase C-8)
  - Care team table: practitioner name + role (from participant references → PractitionerRole)
  - Devices/implants
  - Status timeline (if Encounter data is available)

### B-5. Practitioner detail page
- **File (new):** `ui/src/pages/PractitionerDetailPage.tsx`
- Display: Name, role(s), specialties, contact info
- Schedule/availability: show `PractitionerRole.availableTime` if present; full shift data
  (Schedule/Slot) is not available until Phase C enriches the seed — show placeholder section
  ("Schedule data available when simulation includes shift assignments")
- Links to appointments they participate in

### B-6. Remove Device top-level tab (Report §1.4)
- **File:** `ui/src/pages/EhrPage.tsx` (formerly FhirPage)
- Remove the Device tab
- Device data is now accessible through patient charts and appointment details

### B-7. Cross-resource navigation (Report §1.5)
- **File (new):** `ui/src/fhir/ResourceLink.tsx`
- A component that renders a FHIR reference as a clickable React Router link
- Resolves `Patient/123` → link to `/ehr/patient/123` with display name
- For resource types without a detail route yet (e.g., Location before Phase C), render as
  plain text with display name — no dead links
- Used throughout detail pages

### B-8. Make patient and appointment tables clickable
- **File:** `ui/src/fhir/PatientView.tsx`, `AppointmentView.tsx`
- Table rows become clickable, navigating to the detail page
- Cursor pointer, hover highlight using EHR theme

**Acceptance criteria:**
- Clicking a patient in the list opens a chart with banner, tabbed sections, clinical data
- Patient chart has a Summary tab showing snapshot of key clinical data
- Clicking an appointment shows patient, location, care team, devices
- All references are clickable links between pages
- Back navigation works (browser back button)
- Device tab removed from EHR overview; devices accessible in context
- No broken links when resources don't exist
- EHR theme applied: dense, clinical blue, flat bordered panels

---

## Phase C: Scheduling & Resource View

**Effort:** High — ~3-4 sessions
**Goal:** Add the scheduling / OR board / command center view with full backend support. This is a
**critical** feature — simulations must represent the complexities of real hospital operations.

### C-1. FHIR extensions and backend data model

Define and document WardSim FHIR extensions in `docs/FHIR.md`:

**a) OR Room Status** — `Location.operationalStatus`
- Use a custom CodeSystem: `http://wardsim.dev/fhir/CodeSystem/or-room-status`
- Codes: `available`, `in-use`, `turnover`, `blocked`
- Extension `http://wardsim.dev/fhir/StructureDefinition/or-status-since` (valueInstant) on
  Location for timestamp of last status transition
- `Location.operationalStatus` is a `Coding` with no required binding — a custom CodeSystem is
  valid R4

**b) Staff Shift Schedules** — `Schedule` + `Slot` resources
- Use standard `Schedule` (referencing PractitionerRole) and `Slot` (with start/end/status)
  for dated shift assignments — this is the R4-standard approach
- Extension `http://wardsim.dev/fhir/StructureDefinition/shift-type` (valueCoding) on Slot for
  shift metadata (primary, on-call, etc.)
- CodeSystem: `http://wardsim.dev/fhir/CodeSystem/shift-type`
- Reserve `PractitionerRole.availableTime` for default weekly patterns only

**c) Surgical Case Phases** — `Encounter` resource
- Use `Encounter.status` for coarse lifecycle (`planned`, `arrived`, `in-progress`, `finished`)
- Use `Encounter.statusHistory` for automatic phase timeline with periods
- Extension `http://wardsim.dev/fhir/StructureDefinition/surgical-phase` (valueCoding) on
  Encounter for granular phases: `pre-op`, `in-or`, `surgery`, `recovery`, `pacu-discharge`
- CodeSystem: `http://wardsim.dev/fhir/CodeSystem/surgical-phase`

**Files to update:**
- `docs/FHIR.md` — document all extensions, CodeSystems, and usage patterns
- `shared/wardsim_fhir/` — add extension builders/helpers if needed

### C-2. Backend: Scenario data enrichment

**Files:** `scenarios/*/seed/baseline.py`, `scenarios/*/scenario.yaml`

- **Shift data:** Create `Schedule` + `Slot` resources for each practitioner's shift in the seed
  bundle (e.g., surgeon scheduled 07:00–15:00, charge nurse 06:00–18:00)
- **Encounter resources:** Create `Encounter` resources linked to Appointments for case tracking;
  use `statusHistory` for phase progression
- **Location operationalStatus:** Set initial OR status to `available` in seed
- **Effects:** Add new effect verbs or update existing ones to:
  - Transition Location.operationalStatus as cases progress (available → in-use → turnover →
    available)
  - Update Encounter.status and surgical-phase extension during simulation
  - Update Slot status as staff assignments change

### C-3. Install charting libraries
- Install `react-calendar-timeline` (MIT) for OR timeline/Gantt view
- Install `echarts` + thin React wrapper (Apache-2.0) for KPI and event charts
- Create wrapper: `ui/src/charts/EChart.tsx` (~30 lines, `useRef`/`useEffect` pattern)
- Tree-shake ECharts to only import needed chart types

### C-4. Scheduling page — Care Team panel
- **File (new):** `ui/src/pages/SchedulingPage.tsx`
- **File (new):** `ui/src/scheduling/CareTeamPanel.tsx`
- List all Practitioners with roles (from PractitionerRole)
- On-duty / off-duty status (from Schedule + Slot resources)
- Current assignment (which OR, which case)
- Each practitioner clickable to detail page

### C-5. Scheduling page — OR Board
- **File (new):** `ui/src/scheduling/OrBoard.tsx`
- Visual board showing each Location (OR) as a lane/card
- Current status: Available / In Use / Turnover / Blocked (color-coded from
  Location.operationalStatus)
- Current and next case shown in each lane (from Appointment/Encounter)
- KPI header bar: OR utilization %, on-time start rate, avg turnover time, active/delayed cases
- Auto-refreshes as sim advances (poll-driven, same 2s interval as other hooks)

### C-6. Scheduling page — OR Timeline (Gantt view)
- **File (new):** `ui/src/scheduling/OrTimeline.tsx`
- Uses `react-calendar-timeline` with:
  - Groups = OR rooms (Location resources)
  - Items = surgical cases (Appointment/Encounter resources) as time blocks
  - Color-coded by case phase (from surgical-phase extension)
- Zoom/scroll for different time ranges
- Clicking a case block navigates to appointment detail

### C-7. Navigation
- Add "Scheduling" nav link in AppShell (between Dashboard and EHR)
- Route: `/scheduling`
- Apply Dashboard theme (operational feel, not clinical)

### C-8. Backfill scheduling links into Phase B detail pages
Now that scheduling routes and data exist, go back and wire up the links that were deferred:
- **AppointmentDetailPage:** Location name becomes a link to the scheduling view (or a
  Location detail panel within it)
- **PractitionerDetailPage:** Replace placeholder schedule section with real shift data from
  Schedule/Slot resources; link to scheduling view filtered by that practitioner
- **ResourceLink:** Add Location to the set of resource types that produce clickable links

**Acceptance criteria:**
- All FHIR extensions documented in `docs/FHIR.md`
- Seed data includes Schedule/Slot, Encounter, and Location.operationalStatus
- Simulation effects update room status and case phases in FHIR
- Scheduling page shows care team with roles and on-duty/off-duty status
- OR board shows rooms with color-coded status and current/next cases
- OR timeline (Gantt) shows room utilization over time with zoomable time axis
- Clicking cases/practitioners navigates to detail pages
- Data updates as simulation progresses
- Phase B detail pages updated: Location links work, practitioner schedule shows real shift data
- `make ci` green

---

## Phase D: Error Handling & Robustness

**Effort:** Medium — ~1-2 sessions
**Goal:** Ensure the system never fails silently. Errors propagate from backend to UI.

### D-1. Backend error events

**Dual approach:** Errors on events go as payload; standalone errors get their own event type.

**a) New `error.occurred` event type**
- **File:** `shared/wardsim_contracts/events.py` — add `ERROR_OCCURRED = "error.occurred"` to
  EventType enum
- Payload: `{ source: string, message: string, detail?: string }`
- Engine emits this when: FHIR operations fail, NATS errors, scenario validation errors, DB errors

**b) Error payload on existing events**
- Add optional `error` field to event payload when an effect partially fails
- E.g., a `flag.raised` event that succeeded but the FHIR write failed includes
  `{ ..., error: { message: "FHIR 422: ...", source: "fhir" } }`

**c) Backend error audit**
- Review all backend code for silent error paths:
  - `services/sim-engine/wardsim_sim/effects.py` — FHIR create/update calls
  - `services/sim-engine/wardsim_sim/scenario_runner.py` — timeline/command processing
  - `services/sim-engine/wardsim_sim/nats_adapter.py` — NATS publish failures
  - `services/api/wardsim_api/routers/` — API endpoint error responses
- Ensure all caught exceptions emit error events, not just log them

### D-2. UI error event display
- **File:** `ui/src/components/eventSummary.ts` — add `error.occurred` to summary/color map
- **File:** `ui/src/hooks/useEventStream.ts` — listen for `error.occurred` SSE events
- Show error events prominently in the timeline (red badge, clear message)
- Auto-show notification toast for `error.occurred` events

### D-3. Connection health indicator (Report §4.4)
- **File (new):** `ui/src/components/ConnectionStatus.tsx`
- Track consecutive polling failures in `usePolling`
- Show warning banner when API is unreachable (3+ consecutive failures)
- Show reconnecting state when SSE drops

### D-4. UI error boundary
- **File (new):** `ui/src/components/ErrorBoundary.tsx`
- Wrap the app in a React error boundary
- Show a friendly error page instead of white screen on uncaught errors
- Include "Reload" button and error details (collapsed)

### D-5. Loading states (Report §5.1)
- Add skeleton loaders to detail pages during data fetch
- Show loading spinners on page transitions

### D-6. Responsive design check (Report §5.3)
- Test at common breakpoints (mobile, tablet, desktop)
- Fix any layout issues at smaller screen sizes

**Acceptance criteria:**
- FHIR errors during simulation produce `error.occurred` events visible in the timeline
- API call failures show notification toasts to the user
- API disconnection shows a visible warning banner
- Uncaught errors show error boundary, not white screen
- No backend code silently swallows errors
- Detail pages show loading skeletons during fetch
- `make ci` green; contracts schema regenerated

---

## Phase E: Visualization & Event Log Enhancements

**Effort:** Small-Medium — ~1 session
**Goal:** Use ECharts for event log visualization and KPI charts.

### E-1. Event log timeline visualization
- **File (new):** `ui/src/components/EventTimeline.tsx`
- ECharts scatter/event plot showing events along a time axis
- Color-coded by category (lifecycle=blue, clinical=orange, metrics=green, command=violet)
- Clickable points scroll the text log to that event
- Toggleable above/below the existing text-based event log

### E-2. KPI dashboard charts
- **File (new):** `ui/src/components/MetricsCharts.tsx`
- Time-series charts for utilization, turnover time, etc. using ECharts
- Update as metrics events arrive via SSE
- Shown below the metrics cards on the Dashboard

### E-3. OR utilization heatmap
- Calendar/time heatmap showing OR utilization by hour/day
- Uses ECharts calendar or heatmap chart type
- Displayed on the Scheduling page

**Acceptance criteria:**
- Event log has an optional visual timeline view above the text log
- Dashboard shows time-series KPI charts that update during simulation
- Charts use ECharts, tree-shaken to only needed modules

---

## Phase Summary

| Phase | Scope | Effort | Depends On |
|-------|-------|--------|------------|
| **A** | Design system, bug fixes, labels, notifications | Small (~1 session) | Nothing |
| **B** | Patient chart, appointment detail, navigation | Medium (~2 sessions) | Phase A |
| **C** | Scheduling / OR board with backend enrichment | High (~3-4 sessions) | Phase B |
| **D** | Error handling and robustness | Medium (~1-2 sessions) | Phase A (notifications) |
| **E** | Visualization and event log charts | Small-Medium (~1 session) | Phase A, C (ECharts) |

Note: Phase D can run in parallel with Phase C since it primarily depends on Phase A (notifications).

---

## New Dependencies to Install

| Package | Version | License | Purpose |
|---------|---------|---------|---------|
| `@mantine/notifications` | ^7.15.0 | MIT | Toast notifications for errors |
| `react-calendar-timeline` | ^0.30.0 | MIT | OR scheduling Gantt/timeline |
| `echarts` | ^5.x | Apache-2.0 | KPI charts, event timeline, heatmaps |
| `inter-font` (or Google Fonts) | — | OFL | Typography for clinical theme |

All dependencies are OSI-licensed per ARCHITECTURE §13.

---

## FHIR Extensions Summary

| Extension URL | On Resource | Type | Purpose |
|---------------|-------------|------|---------|
| `.../StructureDefinition/or-status-since` | Location | valueInstant | When OR status last changed |
| `.../StructureDefinition/shift-type` | Slot | valueCoding | Primary, on-call, etc. |
| `.../StructureDefinition/surgical-phase` | Encounter | valueCoding | Pre-op, in-OR, surgery, recovery |

Base URL: `http://wardsim.dev/fhir/StructureDefinition/`

Custom CodeSystems:
- `http://wardsim.dev/fhir/CodeSystem/or-room-status` — available, in-use, turnover, blocked
- `http://wardsim.dev/fhir/CodeSystem/shift-type` — primary, on-call
- `http://wardsim.dev/fhir/CodeSystem/surgical-phase` — pre-op, in-or, surgery, recovery,
  pacu-discharge

All extensions documented in `docs/FHIR.md`.
