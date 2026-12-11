# Hospital package: `community-200`

A general acute-care community hospital of about 200 beds, in the United States. **Every service
is modelled** (H40–H43): the emergency department with its devices; four 32-bed medical wards and a
44-bed surgical ward; a 12-bed intensive care unit; patient placement; environmental services;
imaging; the laboratory; transport; an operating suite of four staffed rooms; and an outpatient
clinic. Nothing is a stand-in. Two variants are built from this package's `hospital.yaml` with only
what differs changed (R1): `community-200-fast-track` (a fast-track unit beside a smaller main
emergency department) and `community-200-stand-ins` (imaging, the laboratory and transport as
stand-ins, as before H42; the parameters marked *(stand-in)* below are used only there).

The section on the emergency department below was written when it was the only unit modelled;
`docs/full-hospital/PROGRESS.md` (H40–H43, R1) describes the rest, and where each number comes from.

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

Every size and every number of staff names its register row (R1, C3). Sizes are the reference
hospital's **design choices** (`hospital_unit_sizes`), each beside the nearest published
proportion; staffing is derived from published ratios where there are any.

| | Value | Register row |
|---|---|---|
| ED treatment bays and triage rooms | 24 and 2 | `ed_treatment_spaces`, `hospital_unit_sizes` |
| ED nurses and physicians | 8 and 3 by day, 5 and 2 by night | `ed_staffing` (from `nurse_patient_ratio_ed`, `physician_patients_per_hour`) |
| Wards | 4 medical of 32 beds, 1 surgical of 44 | `ward_size_beds`, `hospital_unit_sizes` (decision 180) |
| Intensive care | 12 beds | `ward_size_beds` |
| Ward and ICU nurses | 7 a 32-bed ward, 9 the 44-bed ward, 6 in ICU, day and night | `inpatient_nurse_staffing` (from `nurse_patient_ratio_icu`) |
| Imaging | 3 X-ray rooms, 2 CT rooms; 5 radiographers by day, 2 by night; 1 radiologist | `xray_rooms_per_hospital`, `radiographer_staffing`, `support_staffing` |
| Operating suite | 4 staffed rooms, 8 pre-operative and 8 recovery bays | `or_rooms_per_hospital`, `hospital_unit_sizes` |
| Theatre staff | 4 surgeons, 4 anaesthetists, 6 theatre nurses, 2 assistants, 4 recovery nurses | `theatre_staffing` |
| Clinic | 3 consulting rooms, 20 seats; 3 clinicians, 1 receptionist | `hospital_unit_sizes`, `support_staffing` |
| Porters, cleaners, laboratory scientists, bed managers | 2/1, 3/2, 2/1, 1/1 (day/night) | `support_staffing` |
| Devices | ED 24 monitors, 9 pumps, 2 ECG carts; each medical ward 6 monitors and 12 pumps, the surgical ward 9 and 16; ICU 12 monitors, 8 ventilators, 2 transport ventilators; 2 portable X-ray units | `monitors_per_bed_by_unit`, `pumps_per_bed`, `ventilators_per_icu_bed`, `xray_rooms_per_hospital` |
| Shifts | 07:00–19:00 and 19:00–07:00; the theatre day 06:00–18:00 | **an assumption** |

Device kinds come from the shared device library, `content/vocabulary/devices.yaml`, each with a
verified SNOMED CT code; the record writes one `DeviceDefinition` for each kind.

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

Every standard code this package uses is verified on a terminology server (tx.fhir.org, R4) with
`wardsim content verify-codes`, which lists them: encounter class, admission, the conditions
patients come with, procedures, and (R1) the SNOMED CT codes of the device kinds. Our own code
systems are under `http://wardsim.dev/fhir/CodeSystem/`.

## How it behaves, with no agents

`docs/full-hospital/findings/H44-soak.md` reports four weeks of the whole hospital, and
`findings/H27-baseline.md` the emergency department's baseline, rebased after R1. They are
**neutral facts about this configuration**, recorded so a reader knows what to expect, and set
beside the register's figures without judgement.
