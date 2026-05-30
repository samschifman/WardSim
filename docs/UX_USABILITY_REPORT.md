# WardSim UI/UX Usability Report

**Date:** 2026-05-30
**Scope:** Full UX audit of the WardSim React UI (`ui/src/`)
**Method:** Code review, live UI inspection, comparison with EHR industry patterns

---

## Executive Summary

The current WardSim UI is functional but minimal. It was built as a Phase 9 deliverable to prove
the stack works end-to-end. The two-page layout (Dashboard + FHIR) covers basic simulation control
and raw FHIR resource listing, but falls short of what a hospital simulation operator needs:
clinical data is flat and unlinked, there is no scheduling/resource view, error feedback is
non-existent, and naming/labeling uses internal identifiers rather than human-readable text.

This report organizes findings into six categories, each with specific issues and recommendations.

---

## 1. Clinical Data Viewer (currently "FHIR Resources")

### 1.1 Terminology: "FHIR" is exposed to the user

**Issue:** The navigation label says "FHIR" and the page title says "FHIR Resources." FHIR is an
interoperability standard — operators think in terms of patient charts, appointments, and
schedules, not data exchange formats.

**Recommendation:** Rename to "Electronic Health Record" / "EHR" throughout. Navigation label:
"EHR". Page title: "Electronic Health Record".

### 1.2 No patient chart / detail view

**Issue:** The Patient tab shows a flat table (Name, Gender, Birth Date, Identifier). Clicking a
row does nothing. In any real EHR (Epic, Cerner, OpenMRS), clicking a patient opens a chart with
tabbed sections: Demographics, Allergies, Conditions, Medications, Vitals, Labs, Procedures,
Appointments, Devices.

**Recommendation:** Add a patient detail page (`/ehr/patient/:id`) with sections for each clinical
domain. The seed data already creates: Condition (knee osteoarthritis), Observations (vitals: HR,
BP, SpO2, temp), Device (prosthesis), and Appointment. These should be displayed under the
patient. Use FHIR `_include` and search parameters (e.g., `Observation?patient=Patient/123`) to
fetch related resources.

**Pattern reference:** Standard EHR chart layout:
- Header: Patient banner (name, MRN, DOB, age, gender, allergies summary)
- Sections (tabs or accordion): Problems/Conditions, Allergies, Medications, Vitals, Labs,
  Procedures, Appointments, Devices, Documents

### 1.3 No appointment detail view

**Issue:** The Appointment tab shows a flat table (Status, Start, End, Participants as a
comma-separated string). No drill-down. Real surgical scheduling systems show: patient, procedure,
location/room, care team with roles, devices/implants, status timeline.

**Recommendation:** Add an appointment detail page (`/ehr/appointment/:id`) showing:
- Patient (linked to patient chart)
- Procedure type
- Location (OR number, facility)
- Care team members with roles (surgeon, anesthesiologist, scrub tech, vendor rep, etc.)
- Devices/implants
- Status and timing

### 1.4 Device tab should be removed as top-level view

**Issue:** Devices are rarely a standalone view in EHR systems. They are contextual to a patient
or a procedure. The current Device tab adds clutter without providing useful navigation.

**Recommendation:** Remove the Device top-level tab. Show devices within patient charts and
appointment details where they have context.

### 1.5 No inter-resource navigation

**Issue:** All FHIR views are isolated tables with no linking. You cannot click a patient in an
appointment to see their chart, or click an appointment in a patient chart to see its details.

**Recommendation:** Make all resource references clickable links. When a Patient reference appears
in an Appointment, clicking it navigates to `/ehr/patient/:id`. When an Appointment appears in a
Patient chart, clicking it navigates to `/ehr/appointment/:id`. This cross-linking is fundamental
to usable clinical software.

### 1.6 Consider MedPlum React components

**Issue:** The current FHIR rendering is hand-built with simple tables and manual field extraction.
MedPlum (`@medplum/react`) provides pre-built, FHIR-aware components for resource display,
reference resolution, and clinical data rendering.

**Recommendation:** Evaluate `@medplum/react` for resource display components. Key components:
`ResourceTable`, `ResourceForm`, `PatientTimeline`, `DiagnosticReportDisplay`, reference
resolution. This could significantly reduce the amount of custom FHIR rendering code needed.
However, MedPlum's component library is tightly coupled to the MedPlum client/server — it may
require adaptation to work with the existing HAPI FHIR proxy. A pragmatic approach may be to use
MedPlum as design inspiration while building custom components that work with the existing API.

---

## 2. Scheduling Viewer (new)

### 2.1 No scheduling or resource management view exists

**Issue:** There is no view for understanding hospital resource utilization — who is on duty, which
ORs are available, what is scheduled when. This is the central concern for a hospital operations
simulator.

**Recommendation:** Add a new "Scheduling" page (`/scheduling`) with the following sections:

**a) Care Team Overview**
- List of all Practitioners with their roles (from PractitionerRole)
- On-duty / off-duty status
- Current assignment (which OR, which case)
- Schedule availability (from Schedule + Slot resources)

**b) Facility / OR Board**
- List of Locations (ORs) with their current status
- Visual board showing: Room → Current case → Next case → Status
- Color-coded by status: Available, In Use, Scheduled, Blocked, Turnover
- This mirrors the real-world "OR board" that is the centerpiece of any surgical suite

**c) Timeline / Gantt View**
- Time-based view showing room utilization across the day
- Cases shown as blocks on a timeline per room
- Staff assignments overlaid

**Backend implications:** The seed data already creates Location, Schedule, Slot, and Appointment
resources with proper references. The FHIR proxy already supports searching these. Additional
scenario data may be needed:
- Slot status updates as cases progress (e.g., slot transitions from "busy" to "free")
- PractitionerRole.availableTime for shift schedules
- Effects that update Location status during simulation (if not already present)

---

## 3. Simulation Dashboard

### 3.1 Scenario names use internal identifiers

**Issue:** Scenario names display as `knee_replacement` and `emergency_addon` — raw pack IDs with
underscores.

**Recommendation:** Convert underscores to spaces and title-case for display. E.g.,
`knee_replacement` → "Knee Replacement". Better: read a human-readable `title` from the scenario
manifest and display that. The ScenarioManifest model should be checked/extended to include a
`title` field.

### 3.2 Loaded scenario name not shown prominently

**Issue:** After loading a scenario, the Dashboard title just says "Dashboard". There is no
indication of which scenario is active.

**Recommendation:** When a scenario is loaded, display its name prominently in the page header,
e.g., "Dashboard — Knee Replacement" or as a subtitle under "Dashboard".

### 3.3 Event log is not sortable

**Issue:** Events are prepended newest-first with no sort control. Users cannot switch to
chronological (oldest-first) order.

**Recommendation:** Add a sort toggle (ascending/descending by sim time) to the event log header.
Default to newest-first but allow switching.

### 3.4 Event descriptions are not human-readable enough

**Issue:** Event summaries use internal identifiers and technical language:
- "Flag raised: rep_delayed" — what flag? What does "rep_delayed" mean to an operator?
- "Device unavailable: " — often shows a FHIR reference string or empty
- "Appointment cancelled: " — shows a FHIR reference, not a patient name
- Raw ISO timestamps are hard to scan

**Recommendation:**
- Map flag codes to human-readable descriptions (e.g., "rep_delayed" → "Vendor Representative
  Delayed")
- Resolve FHIR references to display names where possible
- Format sim timestamps as relative time or human-readable format (e.g., "Day 1, 08:00" or
  "Jan 15, 8:00 AM")
- Add contextual detail in the expandable section (already exists, but payload is raw JSON)

### 3.5 BUG: Flag events show "[object Object]"

**Issue:** Flag raised/cleared events sometimes display as "Flag raised: [object Object]" because
the payload's `code` or `flag` field is an object, not a string, and is being coerced via template
literal interpolation.

**Root cause:** The `summarize()` function does `${p.code ?? p.flag ?? ""}`. When `p.code` is an
object (e.g., a FHIR CodeableConcept `{coding: [...], text: "..."}`), JavaScript coerces it to
"[object Object]".

**Recommendation:** Handle the case where `p.code` or `p.flag` is an object. Extract
`.text` or `.coding[0].display` from CodeableConcept-shaped objects. Example fix:
```ts
function extractCode(val: unknown): string {
  if (typeof val === "string") return val;
  if (val && typeof val === "object") {
    const obj = val as Record<string, unknown>;
    if (typeof obj.text === "string") return obj.text;
    // CodeableConcept
    const coding = obj.coding;
    if (Array.isArray(coding) && coding[0]?.display) return coding[0].display;
  }
  return "";
}
```

---

## 4. Error Handling

### 4.1 Control actions fail silently

**Issue:** Every control button (Start, Pause, Resume, Step, Stop, Reset) has `.catch(() => {})` —
errors are silently swallowed. If a scenario fails to load, fails to start, or encounters a FHIR
error, the user sees nothing.

**Recommendation:** Add a notification system (Mantine `notifications` addon or a simple toast
component). Show error notifications when API calls fail. Include the error message from the
backend.

### 4.2 Scenario load failures are silent

**Issue:** `ScenarioPicker.handleLoad` catches errors silently (`.catch(() => {})`). If FHIR
seeding fails or NATS is unreachable, the button returns to normal state with no feedback.

**Recommendation:** Show an error notification with the failure reason. Consider showing a
persistent error banner on the dashboard when the scenario is in a failed state.

### 4.3 No backend error propagation

**Issue:** When the sim-engine encounters errors (FHIR 422, connection failures, scenario
validation errors), these are logged server-side but not surfaced to the UI. The SSE stream
carries sim events but not error events.

**Recommendation:** Add an error event type to the event taxonomy (or use the existing
`sim.completed` with an error payload). The API should return meaningful error responses (it
already does in many cases — the UI just ignores them). Consider adding a NATS subject for error
events that the API can relay via SSE.

### 4.4 Polling errors are invisible

**Issue:** `usePolling` catches fetch errors and stores them in state, but no component reads or
displays the error. If the API goes down, the UI shows stale data with no indication.

**Recommendation:** Add a connection health indicator to the dashboard header. When polling fails
consistently (e.g., 3 consecutive failures), show a warning banner.

---

## 5. UI/UX Quality & Polish

### 5.1 No loading states for page transitions

**Issue:** When switching between Dashboard and EHR, there is no loading indicator. FHIR resource
fetches can take 1–3 seconds.

**Recommendation:** Add skeleton loaders or Mantine `Loader` components during data fetches.

### 5.2 Metrics bar is flat and hard to scan

**Issue:** The MetricsBar renders all KPIs as inline text in a single row. At a glance, it is hard
to distinguish values.

**Recommendation:** Use stat cards or a grid layout with labels above values. Mantine `Paper` or
`Card` components with `Text` labels and larger value text would improve scannability.

### 5.3 No responsive design considerations

**Issue:** The layout uses fixed widths (navbar: 180px, simTime: 180px) that may not work well on
smaller screens.

**Recommendation:** Test at common breakpoints. Mantine AppShell supports responsive breakpoints
already (`breakpoint: "sm"` is set), but inner components need responsive consideration.

### 5.4 Timeline timestamp format is raw ISO

**Issue:** Event timestamps display as raw ISO 8601 strings (e.g.,
"2026-01-15T08:00:00.000+00:00"), which are hard to scan and take up too much horizontal space.

**Recommendation:** Format as short relative or absolute time. Options:
- Relative to sim start: "T+00:30", "T+01:15"
- Short datetime: "Jan 15, 08:00"
- Wall-clock relative: "2m ago"

### 5.5 No keyboard accessibility

**Issue:** No keyboard shortcuts for common actions (Start, Pause, Step). No visible focus
indicators beyond browser defaults.

**Recommendation:** Low priority, but consider adding keyboard shortcuts for power users
(Space = Pause/Resume, Right Arrow = Step).

---

## 6. Architecture & Patterns

### 6.1 No React Router structure for detail pages

**Issue:** The app has only two routes (`/` and `/fhir`). Adding detail pages for patients,
appointments, practitioners, etc. requires proper nested routing.

**Recommendation:** Restructure routes:
```
/                        → Dashboard
/ehr                     → EHR overview (patient list)
/ehr/patient/:id         → Patient chart
/ehr/appointment/:id     → Appointment detail
/ehr/practitioner/:id    → Practitioner detail
/scheduling              → Scheduling / OR board
```

### 6.2 FHIR data fetching is simplistic

**Issue:** `useFhirSearch` does basic `GET /fhir/{type}` searches. Detail views will need:
- Single resource fetch: `GET /fhir/Patient/123`
- Related resource fetch: `GET /fhir/Observation?patient=Patient/123`
- Include searches: `GET /fhir/Appointment?_include=Appointment:patient`

**Recommendation:** Extend `useFhirSearch` or add `useFhirRead` and `useFhirSearchParams` hooks
to support the richer query patterns needed for detail views.

### 6.3 No state management for navigation context

**Issue:** There is no way to pass context between pages (e.g., navigating from an appointment to
a patient while remembering which appointment you came from).

**Recommendation:** React Router's built-in state (`useLocation().state`) is sufficient for
simple breadcrumb-like navigation. No external state library is needed.

---

## Summary of Findings by Priority

| Priority | ID | Finding |
|----------|-----|---------|
| **Critical** | 1.1 | Rename "FHIR" to "EHR" throughout |
| **Critical** | 3.5 | Fix "[object Object]" bug in flag events |
| **High** | 1.2 | Add patient chart/detail page |
| **High** | 1.3 | Add appointment detail page |
| **High** | 2.1 | Add scheduling/OR board view |
| **High** | 3.1 | Human-readable scenario names |
| **High** | 3.2 | Show active scenario name in dashboard title |
| **High** | 4.1 | Add error notifications for control actions |
| **High** | 4.2 | Surface scenario load failures |
| **Medium** | 1.4 | Remove Device top-level tab |
| **Medium** | 1.5 | Cross-resource navigation links |
| **Medium** | 3.3 | Event log sort toggle |
| **Medium** | 3.4 | Better event descriptions |
| **Medium** | 4.3 | Backend error propagation |
| **Medium** | 4.4 | Connection health indicator |
| **Medium** | 5.2 | Metrics bar visual improvement |
| **Medium** | 5.4 | Human-readable timestamps |
| **Low** | 1.6 | Evaluate MedPlum components |
| **Low** | 5.1 | Loading state improvements |
| **Low** | 5.3 | Responsive design check |
| **Low** | 5.5 | Keyboard accessibility |
| **Low** | 6.2 | Extended FHIR data hooks |
