# WardSim UI Improvements — Development Plan

**Date:** 2026-05-30
**Based on:** [UX Usability Report](UX_USABILITY_REPORT.md)

---

## Overview

This plan implements the findings from the usability report in four phases, ordered by dependency
and impact. Each phase produces a testable, committable increment.

---

## Phase A: Quick Wins & Bug Fixes

**Effort:** Small — ~1 session
**Goal:** Fix bugs, rename labels, improve text. No new pages or architecture.

### A-1. Fix "[object Object]" bug in flag events (Report §3.5)
- **File:** `ui/src/components/eventSummary.ts`
- Add `extractCode()` helper that handles string, CodeableConcept objects, and other object shapes
- Update `flag.raised` and `flag.cleared` cases in `summarize()` to use it

### A-2. Rename "FHIR" to "EHR" throughout (Report §1.1)
- **Files:** `ui/src/layout/AppShell.tsx`, `ui/src/pages/FhirPage.tsx`
- Nav label: "FHIR" → "EHR"
- Page title: "FHIR Resources" → "Electronic Health Record"
- Route path: `/fhir` → `/ehr` (update `AppShell.tsx` and `App.tsx`)
- Rename page file: `FhirPage.tsx` → `EhrPage.tsx`
- Keep internal module names (`fhir/`, `useFhirSearch`) — these refer to the FHIR standard, not user-facing labels

### A-3. Human-readable scenario names (Report §3.1)
- **File:** `ui/src/components/ScenarioPicker.tsx`
- Transform scenario IDs for display: replace underscores with spaces, title-case
- Store the raw ID for API calls, show the formatted name to the user
- Use Mantine Select's `data` format with `{ value, label }` objects

### A-4. Show active scenario name in dashboard title (Report §3.2)
- **File:** `ui/src/pages/DashboardPage.tsx`
- When `picker.selected` is set and scenario is loaded, show the formatted name as subtitle
- E.g., "Dashboard — Knee Replacement"

### A-5. Add error notifications (Report §4.1, §4.2)
- Install `@mantine/notifications`
- **File:** `ui/src/App.tsx` — wrap with `<Notifications />`
- **File:** `ui/src/components/ControlButtons.tsx` — replace `.catch(() => {})` with
  `notifications.show({ title: 'Error', message: err.message, color: 'red' })`
- **File:** `ui/src/components/ScenarioPicker.tsx` — same pattern for load failures

### A-6. Event log sort toggle (Report §3.3)
- **File:** `ui/src/components/Timeline.tsx`
- Add a sort direction toggle button (↑/↓) in the header
- Default: newest-first (current behavior). Toggle reverses the event array.

### A-7. Improve event descriptions (Report §3.4)
- **File:** `ui/src/components/eventSummary.ts`
- Add a `FLAG_LABELS` map to convert flag codes to human-readable names
  (e.g., `rep_delayed` → "Vendor Representative Delayed")
- Improve device/appointment summaries to prefer display names over raw references

### A-8. Format timestamps (Report §5.4)
- **File:** `ui/src/components/TimelineEntry.tsx`
- Format ISO timestamps as short datetime (e.g., "Jan 15, 08:00")
- Show full ISO in a tooltip on hover

### A-9. Improve metrics bar layout (Report §5.2)
- **File:** `ui/src/components/MetricsBar.tsx`
- Replace inline text row with stat cards using Mantine `Paper` components
- Label above, value below, badge for case status

**Acceptance criteria:**
- No "[object Object]" in event log
- Navigation says "EHR", page title says "Electronic Health Record"
- Scenario names display as "Knee Replacement" not "knee_replacement"
- Dashboard shows active scenario name
- Failed API calls show red notification toast
- Event log can be sorted ascending/descending
- Event descriptions use human-readable text
- Timestamps are formatted as short datetimes
- Metrics show as distinct cards, not a flat text row
- All existing tests pass; `make ci` green

---

## Phase B: Clinical Detail Pages

**Effort:** Medium — ~2 sessions
**Goal:** Add patient chart and appointment detail pages with cross-resource navigation.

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
- Layout modeled on standard EHR chart:
  - **Patient banner** (top): Name, MRN, DOB, Age, Gender, allergy summary
  - **Tabs or sections:**
    - **Conditions/Problems:** `GET /fhir/Condition?patient=Patient/:id`
    - **Vitals:** `GET /fhir/Observation?patient=Patient/:id&category=vital-signs`
    - **Lab Results:** `GET /fhir/Observation?patient=Patient/:id&category=laboratory`
    - **Appointments:** `GET /fhir/Appointment?patient=Patient/:id`
    - **Devices:** `GET /fhir/Device?patient=Patient/:id`
    - **Procedures:** (if present in seed data)
    - **Medications/Allergies:** (if present in seed data — may show "No data" initially)
  - All appointments/devices clickable to their detail pages

### B-4. Appointment detail page (Report §1.3)
- **File (new):** `ui/src/pages/AppointmentDetailPage.tsx`
- Display:
  - Status badge, start/end times, procedure type
  - Patient (linked to patient chart)
  - Location (OR room name)
  - Care team table: practitioner name + role (from participant references → PractitionerRole)
  - Devices (linked from the appointment's references)

### B-5. Practitioner detail page
- **File (new):** `ui/src/pages/PractitionerDetailPage.tsx`
- Display: Name, role(s), specialties, current schedule/availability
- Links to appointments they participate in

### B-6. Remove Device top-level tab (Report §1.4)
- **File:** `ui/src/pages/EhrPage.tsx` (formerly FhirPage)
- Remove the Device tab
- Device data is now accessible through patient charts and appointment details

### B-7. Cross-resource navigation (Report §1.5)
- **File (new):** `ui/src/fhir/ResourceLink.tsx`
- A component that renders a FHIR reference as a clickable React Router link
- Resolves `Patient/123` → link to `/ehr/patient/123` with display name
- Used throughout detail pages

### B-8. Make patient and appointment tables clickable
- **File:** `ui/src/fhir/PatientView.tsx`, `AppointmentView.tsx`
- Table rows become clickable, navigating to the detail page

**Acceptance criteria:**
- Clicking a patient in the list opens a chart with conditions, vitals, appointments, devices
- Clicking an appointment shows patient, location, care team, devices
- All references are clickable links between pages
- Back navigation works (browser back button)
- Device tab removed from EHR overview; devices accessible in context
- No broken links when resources don't exist

---

## Phase C: Scheduling & Resource View

**Effort:** High — ~3-4 sessions
**Goal:** Add the scheduling / OR board / command center view. May require backend changes.

### C-1. Investigate backend data availability
- Check what Schedule, Slot, Location, and PractitionerRole data is available from HAPI FHIR
- Determine if the FHIR proxy already supports the queries needed
- Identify gaps: do scenarios need to create additional resources? Do effects need to update
  Location/Slot status during simulation?

### C-2. Scheduling page — Care Team panel
- **File (new):** `ui/src/pages/SchedulingPage.tsx`
- **File (new):** `ui/src/scheduling/CareTeamPanel.tsx`
- List all Practitioners with roles (from PractitionerRole)
- Show on-duty / off-duty status (from Schedule + Slot or PractitionerRole.availableTime)
- Show current assignment if in an active appointment
- Each practitioner clickable to detail page

### C-3. Scheduling page — OR Board
- **File (new):** `ui/src/scheduling/OrBoard.tsx`
- Visual board showing each Location (OR) as a lane
- Current status: Available / In Use / Scheduled / Turnover / Blocked
- Current and next case shown in each lane
- Color-coded by status
- Auto-refreshes as sim advances (poll or SSE-driven)

### C-4. Scheduling page — Timeline / Gantt view
- **File (new):** `ui/src/scheduling/TimelineView.tsx`
- Time-axis horizontal view showing room utilization across the simulated day
- Cases as blocks on a per-room timeline
- May use a lightweight charting library or CSS grid
- Zoom/scroll for different time ranges

### C-5. Backend: Scenario data enrichment (if needed)
- **Files:** `scenarios/*/scenario.yaml`, `scenarios/*/seed/baseline.py`
- Add PractitionerRole.availableTime for shift schedules
- Add effects that update Location status / Slot status as cases progress
- Add NATS events for room status changes if not already emitted

### C-6. Navigation
- Add "Scheduling" nav link in AppShell
- Route: `/scheduling`

**Acceptance criteria:**
- Scheduling page shows care team with roles and availability
- OR board shows rooms with current status and cases
- Timeline shows room utilization over time
- Data updates as simulation progresses
- Everything navigable and cross-linked to detail pages

---

## Phase D: Error Handling & Polish

**Effort:** Medium — ~1-2 sessions
**Goal:** Robust error propagation and remaining polish items.

### D-1. Backend error events (Report §4.3)
- **Files:** `shared/wardsim_contracts/events.py`, `services/sim-engine/wardsim_sim/`
- Add an `error.occurred` event type (or use payload on existing types)
- Engine emits error events when FHIR operations fail or scenario errors occur
- API relays error events via SSE

### D-2. Connection health indicator (Report §4.4)
- **File:** `ui/src/components/ConnectionStatus.tsx` (new)
- Track consecutive polling failures
- Show warning banner when API is unreachable
- Show reconnecting state when SSE drops

### D-3. UI error boundary
- **File (new):** `ui/src/components/ErrorBoundary.tsx`
- Wrap the app in a React error boundary
- Show a friendly error page instead of white screen on uncaught errors

### D-4. Loading states (Report §5.1)
- Add skeleton loaders to detail pages during data fetch
- Show loading spinners on page transitions

### D-5. Responsive design check (Report §5.3)
- Test at common breakpoints (mobile, tablet, desktop)
- Fix any layout issues at smaller screen sizes

**Acceptance criteria:**
- FHIR errors during simulation show as notification toasts
- API disconnection shows a visible warning
- Uncaught errors show error boundary, not white screen
- Detail pages show loading skeletons during fetch
- Layout works at 768px and 1024px widths

---

## Phase Summary

| Phase | Scope | Effort | Depends On |
|-------|-------|--------|------------|
| **A** | Bug fixes, labels, notifications, event log | Small (~1 session) | Nothing |
| **B** | Patient chart, appointment detail, navigation | Medium (~2 sessions) | Phase A (routing) |
| **C** | Scheduling / OR board / command center | High (~3-4 sessions) | Phase B (navigation), possibly backend |
| **D** | Error handling, polish | Medium (~1-2 sessions) | Phases A-C |

---

## Open Questions for Discussion

1. **MedPlum:** Should we invest in integrating `@medplum/react` for FHIR rendering, or build
   custom components? MedPlum is feature-rich but tightly coupled to its own client. Custom
   components are simpler but require more FHIR knowledge.

2. **Scheduling backend scope:** How much backend work is acceptable for the scheduling view? The
   FHIR data model supports it, but scenarios may need enrichment to supply realistic scheduling
   data (shift times, room assignments, etc.).

3. **Timeline/Gantt library:** Should we use a charting library (e.g., `react-chartjs-2`,
   `recharts`, or `vis-timeline`) for the OR timeline view, or build with CSS Grid?

4. **Error event taxonomy:** Should errors be a new event type in `wardsim_contracts`, or carried
   as payload on existing types?

5. **Design system:** Should we define a custom Mantine theme (colors, fonts, spacing) for
   WardSim, or continue with defaults?
