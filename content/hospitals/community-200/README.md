# Hospital package: `community-200`

A general acute-care community hospital of about 200 beds, in the United States. **Since part 2
of the plan every service is modelled** (H40–H42): the emergency department with its devices,
five 32-bed wards (four medical, one surgical), a 12-bed intensive care unit, patient placement,
environmental services, imaging, the laboratory, transport (H40–H42), an operating suite and an outpatient clinic (H43). Nothing is a stand-in. The
extension `community-200-stand-ins` keeps imaging, the laboratory and transport as stand-ins, as
they were; the parameters marked *(stand-in)* below are used only there.

Until part 2 only the emergency department was modelled, and the sections below describe it as it
was then; `docs/full-hospital/PROGRESS.md` (H40–H42) describes what was added, and where each
number comes from.

This is content. Nothing here is engine code, and the engine names nothing found here.

## The emergency department (`units/emergency-department.yaml`)

One chain, `emergency-visit`, for every patient who arrives:

```
arrival → triage → rooming → first assessment ─┬→ nursing care ─────────────┐
                                               ├→ observation ──────────────┤
                                               ├→ laboratory test → result ─┼→ decision ─┬→ departure
                                               ├→ radiograph → result ──────┤            │
                                               └→ CT → result ──────────────┘            └→ ask for a bed → wait for it
                                                                                            → ask for transport → wait → departure
```

- **Arrivals are unscheduled**, and patients are **triaged** by a nurse in a triage room.
- **The sickest go first** (`ordering: urgency_first`): triage level 1 is seen before level 4.
- A patient is then **roomed** in a treatment bay, which they hold until they leave — including
  while they wait for a bed upstairs. That is how a full hospital fills an emergency department.
- **Which steps a visit includes is read from the patient, never drawn here.** Laboratory tests, a
  radiograph or a CT are done only for patients whose needs say so; a bed is asked for only for
  patients whose disposition is admission.
- **A patient who waits too long to be roomed leaves** by the alternative path
  `left-without-being-seen`. The chance of that, hour by hour, is the patient's own
  (`need:leaving-hazard`, from the population); this chain only says which wait it applies to.
- **Triage and the first assessment are marked time-critical**: the run log carries when each
  was ready, started and finished, and compares it with nothing.
- A nurse is at the bedside for part of a stay, not all of it: `nursing-care` needs a nurse;
  `observation` — the time treatment and observation take — needs nobody.

What is written to the record is in the unit's `templates`: an `Encounter` that moves through
*arrived*, *triaged*, *in-progress* and *finished*, with its location, its clinician and its
disposition, and a `ServiceRequest` for an admission.

## Size and staffing (`hospital.yaml`)

| | Value | Where it comes from |
|---|---|---|
| Treatment bays | 24 | Register row `ed_treatment_spaces` — **an assumption** |
| Triage rooms | 2 | Register row `ed_treatment_spaces` — **an assumption** |
| Nurses | 8 by day, 5 by night | `ed_staffing` — **an assumption**, derived from `nurse_patient_ratio_ed` (4 patients per nurse; one US emergency department, Low confidence) |
| Physicians | 3 by day, 2 by night | `ed_staffing` — **an assumption**, derived from `physician_patients_per_hour` (1.94 new patients per physician-hour; Low confidence) |
| Shifts | 07:00–19:00 and 19:00–07:00 | **An assumption** |

## Parameters (`parameters.yaml`)

Every parameter traces to a row of `docs/full-hospital/research/parameter-register.csv`.

| Parameter | Value (median) | Register row | Confidence |
|---|---|---|---|
| `triage-duration`, `rooming-duration`, `decision-duration` | 5 minutes each | `ed_step_durations` | Assumed |
| `nursing-care-duration`, `departure-duration` | 15 minutes each | `ed_step_durations` | Assumed |
| `lab-turnaround` (stand-in) | 60 minutes | `lab_turnaround_time` | Medium |
| `xray-turnaround`, `ct-turnaround` (stand-ins) | 60 and 120 minutes | `imaging_turnaround_ed` | Assumed |
| *(removed in H41–H42: the transport, bed-wait and stay stand-ins — the units behind them are modelled, and those rows are now comparison figures or population inputs)* | | | |

**Stand-in inputs change role.** `lab_turnaround_time`, `imaging_turnaround_ed`,
`transport_response_time` and `boarding_time` are whole turnarounds. They are loaded here only
because the service behind each is a stand-in. When a laboratory, an imaging department, porters or
a ward is modelled, the row stops being an input and becomes a figure the judge compares against
(`research/register-roles.csv`).

## What is deliberately not here

The register's emergency-department **outcomes** — length of stay by disposition
(`ed_los_discharged`, `ed_los_admitted`), the share leaving without being seen (`lwbs_rate`) — are
loaded nowhere. A run produces them. Comparing a run with them is the judge's work.

## Codes

Two standard codes are used, both verified on a terminology server (tx.fhir.org, R4) on
9 December 2026 with `wardsim content verify-codes`: `v3-ActCode` `EMER` (emergency) and SNOMED CT
`32485007` (Hospital admission). The triage level and the disposition use our own code systems
under `http://wardsim.dev/fhir/CodeSystem/`.

## How it behaves, with no agents

Two simulated weeks with the `community-adults` population and the `plain` behaviour (seed 7):
about 110 arrivals a day; a median of about half an hour from arrival to being seen by a
physician; about two and a half hours in the department for patients sent home and about four
hours for those admitted; a handful leaving without being seen. These are **neutral facts about
this configuration**, recorded so a reader knows what to expect. They are somewhat quicker than
the national figures in the register. Two things are known to be missing that would slow it: staff
here notice work the moment it is ready (human limits arrive in phase H23), and the wards behind
the emergency department are stand-ins that never fill.
