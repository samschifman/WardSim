<!-- SPDX-License-Identifier: Apache-2.0 -->
# Scenario: Emergency Add-On — Trauma Hip Fracture Bumps Elective

## Narrative

Carlos Mendez, 74, arrives at the emergency department at 06:00 AM after a fall
at home. X-rays reveal a displaced fracture of the right femoral neck. The
orthopedic trauma surgeon on call, Dr. Sarah Kim, assesses him and classifies
the case as NCEPOD Urgent — surgery (open reduction internal fixation, ORIF)
should proceed within hours to minimize mortality and complication risk. Clinical
guidelines recommend hip fracture surgery within 36 hours of admission, with
evidence showing significantly reduced 30-day and 1-year mortality when surgery
occurs within this window (Pincus et al., 2017).

The OR scheduling coordinator, Lisa Patel, checks availability. The only OR
that can be readied for orthopedic trauma in time is OR Suite 5, but it is
booked at 11:00 AM for an elective laparoscopic cholecystectomy for Amy Chen,
52 — a long-scheduled case with general surgeon Dr. Michael Torres. Per hospital
policy and standard NCEPOD classification, urgent/emergency cases take priority
over elective cases. The emergency must bump the elective.

## The Real Blocker: Coordination Cascade, Not Just a Schedule Conflict

The challenge is not simply "cancel the elective and insert the emergency."
It is a **coordination cascade** that touches multiple teams, equipment, and
patients (DOMAIN.md §6: disruption propagation):

- **The bumped elective patient** must be notified and rescheduled within her
  pre-operative clearance validity window (typically 30 days from PAT). A
  cancelled elective case has real patient impact — NPO fasting, time off work,
  anxiety — and affects the hospital's cancellation rate metrics.
- **The OR must be reconfigured**: the laparoscopic tower (insufflator, camera,
  monitors) must be cleared, and orthopedic trauma equipment brought in — C-arm
  fluoroscopy unit, fracture table or traction setup, and the fixation
  instrument sets (plates, screws, reduction clamps).
- **A new surgical team must be assembled**: the general surgery team (surgeon,
  anesthesiologist, scrub tech trained on laparoscopic instruments) must be
  stood down, and the orthopedic trauma team assembled — different surgeon,
  different anesthesia considerations (elderly trauma patient with possible
  anticoagulation vs. healthy elective patient), scrub tech trained on
  orthopedic trauma sets.
- **Anesthesia reassignment** is non-trivial: the elderly hip fracture patient
  may need regional anesthesia (spinal/epidural) rather than general, has
  different hemodynamic risks, and may be on anticoagulants requiring reversal.
- **OR utilization impact**: the bumped elective slot becomes a cancellation
  unless the elective can be rescheduled to a later slot the same day. The
  hospital absorbs the scheduling disruption (DOMAIN.md §7: cancellation rate).

## Timeline (Default Parameters)

| Offset | Event | What Happens |
|--------|-------|-------------|
| T-8h | `emergency_arrival` | Patient arrives in ED; initial assessment begins |
| T-6h | `trauma_consult_complete` | Orthopedic trauma surgeon confirms ORIF needed, classifies as NCEPOD Urgent |
| T-{bump_lead_hours}h | `or_conflict_identified` | **Inciting incident**: only suitable OR is booked for elective cholecystectomy. Flag raised, task opened for resolution. |
| T-0 | `surgical_deadline_reached` | If unresolved: emergency case missed optimal surgical window, outcomes degrade. Run completed. |

Default `bump_lead_hours = 4` (conflict identified at 10:00 AM for a 2:00 PM
surgical deadline). Default `surgical_deadline = 2026-06-16T14:00:00Z`.

## Agent Resolution Space

Agents must coordinate a multi-step resolution. The typical sequence is:
(1) bump the elective, (2) place the emergency into the freed slot.

| Command | What It Does | Constraints |
|---------|-------------|-------------|
| `reschedule_appointment` | Bump the elective cholecystectomy to a later slot | Must respect the elective patient's pre-op clearance window (typically valid 30 days from PAT). Downstream schedule impact. |
| `cancel_appointment` | Cancel the elective case entirely | Patient impact; increases hospital cancellation rate; the patient must go through re-booking. |
| `swap_procedure_into_slot` | Place the emergency hip fixation into the freed OR slot | **Requires the elective to have been bumped first.** Validated in handler: must be before surgical deadline. |
| `send_communication` | Send coordination messages | Notify bumped patient, assemble trauma team, coordinate anesthesia reassignment, alert SPD for orthopedic instruments. |

## FHIR Resource Mapping

| Domain Concept | FHIR Resource(s) | Labels |
|---------------|-------------------|--------|
| Emergency patient (Carlos Mendez) | `Patient` | `emergency_patient` |
| Elective patient (Amy Chen) | `Patient` | `elective_patient` |
| Hip fracture | `Condition` (SNOMED 5913000) | `hip_fracture` |
| Gallstones | `Condition` (SNOMED 235919008) | `gallstones` |
| OR Suite 5 | `Location` | `or_location` |
| Surgical services | `HealthcareService` | `surgery_service` |
| Trauma surgeon (Dr. Kim) | `Practitioner` + `PractitionerRole` | `trauma_surgeon`, `trauma_surgeon_role` |
| General surgeon (Dr. Torres) | `Practitioner` + `PractitionerRole` | `general_surgeon`, `general_surgeon_role` |
| Charge nurse (Lisa Patel) | `Practitioner` + `PractitionerRole` | `charge_nurse`, `charge_nurse_role` |
| Anesthesiologist (Dr. Gupta) | `Practitioner` + `PractitionerRole` | `anesthesiologist`, `anesthesiologist_role` |
| Scrub tech (Alex Novak) | `Practitioner` + `PractitionerRole` | `scrub_tech`, `scrub_tech_role` |
| Hip fixation hardware | `Device` (SNOMED 271003) | `device` |
| OR schedule | `Schedule` + `Slot` | `schedule`, `slot` |
| ORIF order (emergency) | `ServiceRequest` (SNOMED 57470004) | `emergency_service_request` |
| Cholecystectomy order (elective) | `ServiceRequest` (SNOMED 45595009) | `elective_service_request` |
| Elective appointment (booked) | `Appointment` | `elective_appointment` |
| Emergency appointment (waitlist) | `Appointment` | `emergency_appointment` |

## Effect Verb Mapping

| Timeline Event | Verbs Used |
|---------------|-----------|
| `emergency_arrival` | `emit_communication` |
| `trauma_consult_complete` | `emit_communication`, `create_resource` |
| `or_conflict_identified` | `emit_communication`, `raise_flag`, `open_task` |
| `surgical_deadline_reached` (unresolved) | `emit_communication`, `set_appointment_status`, `transition_run_state` |

## Parameters

| Key | Type | Default | Range | Description |
|-----|------|---------|-------|-------------|
| `bump_lead_hours` | int | 4 | 1–12 | Hours before surgical deadline that the OR conflict is identified |
| `surgical_deadline` | datetime | 2026-06-16T14:00:00Z | — | Latest safe time for hip fracture surgery (T-0 anchor) |

## Outcomes

- **Best case**: Agent bumps the elective and swaps the emergency in before
  the surgical deadline — hip fracture surgery proceeds, elective is
  rescheduled to a later date within the clearance window.
- **Partial recovery**: Agent bumps the elective and resolves the emergency
  but close to the deadline — increased risk from delay, but surgery proceeds.
- **Worst case**: No resolution by T-0 — emergency patient misses the optimal
  surgical window, significantly increased mortality and complication risk.
  The elective also remains in limbo.

## Sources

- Pincus et al. (2017): "Hip fracture surgery within 36 hours reduces both
  30-day and 1-year mortality rates" — Journal of Orthopaedic Surgery
- NICE Clinical Guideline CG124: Hip fracture management — recommends surgery
  on the day of, or day after, admission
- NCEPOD classification: Urgent = operation within hours of decision to
  operate (used by UK, widely referenced internationally)
- PMC 6438689: Protocol for Urgent and Emergent Cases at a Large Academic
  Level 1 Trauma Center — bump protocols and emergency OR access
- OR Manager: "When an elective case must be bumped by an emergency" — practical
  guidance on bump policies and communication protocols
- DOMAIN.md §3: OR scheduling, block release rules
- DOMAIN.md §4: Surgical team coordination, charge nurse as hub
- DOMAIN.md §6: Disruption taxonomy, cascade propagation
- DOMAIN.md §7: OR performance metrics (cancellation rate, utilization)
- DOMAIN.md §11: Future scenarios — "Emergency add-on bumps an elective case"
