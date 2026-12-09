# Hospital package: `community-200-fast-track`

The same hospital as [`community-200`](../community-200/README.md), with its emergency work
**divided differently**. It **extends** that package and states only what differs:

| | `community-200` | `community-200-fast-track` |
|---|---|---|
| Units | one emergency department | a smaller emergency department **and a fast-track unit** |
| Who each takes | everyone | the department takes triage levels 1–3; fast track takes 4 and 5 |
| Treatment spaces | 24 bays | 20 bays and 6 fast-track chairs |
| Nurses | 8 by day, 5 by night | the same eight and five, divided 6+2 and 4+1 |
| Clinicians | 3 physicians by day, 2 by night | the same, plus 2 advanced-practice providers by day and 1 by night in fast track |
| First contact | triage by a nurse in a triage room | in fast track, a brief look on arrival and no separate triage |

Fast track is a common arrangement: lower-acuity patients are seen and treated quickly in a chair
by a nurse practitioner or physician assistant, so that they do not wait behind sicker patients
and do not occupy a bay. Its staffing and size here are **assumptions** (`ed_staffing`,
`ed_treatment_spaces`).

## Why it exists

It is the behavioural test of the rule that the engine knows no particular hospital. The
population package `community-adults` runs against both hospitals **unchanged**: the same patients
arrive at the same times with the same needs. Only where they are seen, and by whom, differs —
and that is decided here, in content.

## What the files are

- `package.yaml` — `extends: community-200`.
- `hospital.yaml` — the two units and how they are staffed.
- `units/fast-track.yaml` — the fast-track unit definition.
- `units/emergency-department.yaml` — the base package's emergency department with **one
  difference**: it takes triage levels 1 to 3 only. An extension replaces a whole unit definition,
  so the rest of the file repeats the base's.
- `parameters.yaml` — one parameter of its own, `quick-look-duration` (2 minutes, assumed, register
  row `ed_step_durations`). Every other parameter is inherited.
