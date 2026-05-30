<!-- SPDX-License-Identifier: Apache-2.0 -->
# Scenario: Total Knee Replacement — Vendor Rep Delay

## Hospital Model

This scenario models **Riverside Medical Center**, a 150-bed community
hospital and Level III trauma center with 5 operating rooms. See
[`hospital.md`](./hospital.md) for the full facility description including OR
assignments, block schedule, staffing model, and operating hours.

The scenario populates a **4-week OR schedule** (June 1–29, 2026) with
~150 surgical cases across all 5 ORs, ~26 staff members with shift schedules,
and ~150 patients. The TKA drama plays out against this realistic backdrop of
a busy hospital.

## Narrative

Margaret Thompson, 68, is scheduled for an elective total knee arthroplasty
(TKA) for severe osteoarthritis of her right knee. Surgery is booked in
Dr. Elena Vasquez's OR block (OR Suite 2) at 07:30 on a Monday morning.
Pre-operative clearance was completed two weeks ago; the surgical team is
confirmed.

The evening before surgery, the prosthetics vendor representative from
OrthoTech Implants — who is bringing the loaner instrument trays and implant
sizing set — is delayed by weather. The critical issue is not the rep's
absence per se, but that **the loaner instrument/implant set will miss the
Sterile Processing Department (SPD) sterilization window**. Even if the set
arrives early the next morning, the ~6.5-hour sterilization cycle means
instruments cannot be sterile and ready by the 07:30 start.

Without sterile, correct instruments **and** the implant size range, the case
cannot proceed safely — it is a hard stop.

## The Real Blocker: Supply-Chain, Not Just a Missing Person

This scenario is grounded in the operational reality documented in
[DOMAIN.md §5](../../docs/DOMAIN.md): the true bottleneck in orthopedic cases
is the **instrument/implant supply chain**, not merely the vendor rep as a
person. Key facts:

- **Loaner trays** must arrive 48+ hours before the case for decontamination
  and sterilization (AAMI ST79 guidelines).
- SPD sterilization (gravity-displacement steam cycle for complex trays) takes
  approximately **6.5 hours** including wrap, load, cycle, cool, and transport
  back to OR.
- The rep provides sizing expertise, but the instruments are the hard
  constraint — no instruments, no surgery, regardless of who is present.

## Timeline (Default Parameters)

| Offset | Event | What Happens |
|--------|-------|-------------|
| T-14d | `pre_op_clearance_completed` | Pre-op labs, cardiac clearance, anesthesia assessment complete |
| T-2d | `surgical_team_confirmed` | All team members acknowledged — surgeon, anesthesia, charge nurse, scrub tech |
| T-{rep_delay_hours}h | `vendor_rep_delayed` | **Inciting incident**: Communication (alert), Flag (instruments-unavailable), Task (resolve availability), Device marked unavailable |
| T-0 | `scheduled_surgery_start` | If unresolved: appointment cancelled, run completed |

Default `rep_delay_hours = 14` (delay reported ~5:30 PM the evening before a 07:30 start).

## Agent Resolution Space

Agents may issue these commands to resolve the disruption. Each has realistic
constraints:

| Command | What It Does | Constraints |
|---------|-------------|-------------|
| `assign_alternate_rep` | Arrange an alternate vendor rep who can deliver a compatible instrument/implant set | Must arrive in time for ~6.5h SPD sterilization before surgery start. Validated in handler. |
| `reschedule_appointment` | Move the TKA to a later slot | Requires patient clearance to remain valid (typically 30 days); NPO fasting restarted; downstream schedule impact |
| `cancel_appointment` | Cancel the case | Patient impact; OR utilization loss |
| `swap_procedure_into_slot` | Backfill the freed block with another ready case | Requires a case that is fully cleared, team-available, instruments-ready |
| `assign_staff` | Reassign team members | May be relevant for rescheduled slot |
| `send_communication` | Send a message to a participant | Coordination tool |

## FHIR Resource Mapping

| Domain Concept | FHIR Resource(s) | Labels |
|---------------|-------------------|--------|
| Patient (Margaret Thompson) | `Patient` | `patient` |
| Knee osteoarthritis | `Condition` (SNOMED 239873007) | `condition` |
| OR Suite 3 | `Location` | `or_location` |
| Orthopedic surgery service | `HealthcareService` | `ortho_service` |
| Surgeon (Dr. Vasquez) | `Practitioner` + `PractitionerRole` | `surgeon`, `surgeon_role` |
| Charge nurse (Okafor) | `Practitioner` + `PractitionerRole` | `charge_nurse`, `charge_nurse_role` |
| Anesthesiologist (Dr. Park) | `Practitioner` + `PractitionerRole` | `anesthesiologist`, `anesthesiologist_role` |
| Scrub tech (Chen) | `Practitioner` + `PractitionerRole` | `scrub_tech`, `scrub_tech_role` |
| SPD tech (Rivera) | `Practitioner` + `PractitionerRole` | `spd_tech`, `spd_tech_role` |
| Vendor rep (Mitchell) | `Practitioner` + `PractitionerRole` | `vendor_rep`, `vendor_rep_role` |
| OrthoTech Implants Inc. | `Organization` | `vendor_org` |
| Knee prosthesis (catalog) | `DeviceDefinition` (SNOMED 109228008) | `device_def` |
| Knee prosthesis (instance) | `Device` (SNOMED 109228008) | `device` |
| OR schedule | `Schedule` + `Slot` | `schedule`, `slot` |
| TKA order | `ServiceRequest` (SNOMED 609588000) | `service_request` |
| Booked operation | `Appointment` | `appointment` |
| Pre-op vitals | `Observation` (LOINC codes) | `obs_hr`, `obs_bp`, `obs_spo2`, `obs_temp` |

## Effect Verb Mapping

| Timeline Event | Verbs Used |
|---------------|-----------|
| `vendor_rep_delayed` | `emit_communication`, `raise_flag`, `open_task`, `mark_device_unavailable` |
| `scheduled_surgery_start` (unresolved) | `set_appointment_status`, `emit_communication`, `transition_run_state` |

## Parameters

| Key | Type | Default | Range | Description |
|-----|------|---------|-------|-------------|
| `rep_delay_hours` | int | 14 | 1–48 | Hours before surgery that the delay is reported |
| `surgery_time` | datetime | 2026-06-15T07:30:00Z | — | Scheduled surgery start (T-0 anchor) |

## Outcomes

- **Best case**: Agent arranges alternate rep in time for SPD sterilization →
  surgery proceeds on schedule.
- **Rescheduled**: Agent moves the case to a later slot → patient impact but
  case eventually happens.
- **Cancelled**: No resolution by T-0 → case cancelled, OR utilization lost.
- **Backfilled**: Agent cancels/reschedules the TKA but fills the freed block
  with another ready case → partial recovery of OR utilization.

## OR Schedule

The scenario seeds a 4-week OR schedule (June 1–29) across 5 ORs:

- **Weekdays:** 3–4 ORs run elective block cases; OR 5 handles trauma/emergency
  and opportunistic elective cases
- **Daily volume:** 8–12 cases per weekday
- **Procedure mix:** General surgery (~40%), Orthopedics (~25%), OB/GYN (~15%),
  Minor/ambulatory (~10%), Trauma/emergency (~10%)
- **Turnover:** 30–45 min between cases
- **Weekend:** Emergency-only (OR 5)

Cases before June 15 are seeded as `fulfilled`; cases on/after June 15 as
`booked`. All non-TKA operations complete without complications.

## Staff Roster

~26 named practitioners cover all OR roles. See [`hospital.md`](./hospital.md)
for the complete roster and shift patterns. Key staff for the TKA case:

| Role | Name | Key |
|------|------|-----|
| Surgeon | Dr. Elena Vasquez | `vasquez` |
| Anesthesiologist | Dr. Soo-Jin Park | `park` |
| Charge Nurse | James Okafor | `okafor` |
| Scrub Tech | Wei Chen | `chen` |
| Circ. Nurse | Marcus Brown | `brown` |
| Vendor Rep | David Mitchell | `mitchell` |
| Alternate Rep | Sarah Cooper | `cooper` |

## Sources

- AAMI ST79: Comprehensive guide to steam sterilization and sterility assurance
  in health care facilities (sterilization cycle times)
- DOMAIN.md §5: Device/implant vendor rep and instrument supply chain
- DOMAIN.md §8: The knee-replacement scenario, grounded
- DOMAIN.md §10: Assessment of WardSim modeling sufficiency
- FHIR.md §4–§10: Code systems, terminology verification, seeding conventions
