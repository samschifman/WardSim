<!-- SPDX-License-Identifier: Apache-2.0 -->
# Riverside Medical Center — Facility Model

This document describes the hospital modeled in the knee-replacement scenario. It provides
enough detail for scenario authors and reviewers to understand the OR environment, staffing
model, and operational rhythm.

## Hospital overview

- **Name:** Riverside Medical Center
- **Type:** 150-bed community hospital, **Level III trauma center**
- **Location:** Suburban; serves a mixed catchment area
- **Organization:** Single `Organization` resource (`hospital_org`)

Level III designation means the hospital can provide initial evaluation, stabilization, and
surgical care for most trauma patients. It maintains 24/7 OR availability for emergency
surgery and has on-call coverage for general surgery and orthopedics.

## Operating rooms

| Room | Name | Primary service | Block owner | Notes |
|------|------|----------------|-------------|-------|
| OR 1 | OR Suite 1 | General Surgery | Dr. Ravi Patel | Mon/Tue/Thu blocks |
| OR 2 | OR Suite 2 | Orthopedics | Dr. Elena Vasquez | Mon/Wed/Fri blocks — **the TKA room** |
| OR 3 | OR Suite 3 | Mixed / overflow | Open scheduling | No fixed block; absorbs overflow and add-on cases |
| OR 4 | OR Suite 4 | OB/GYN & minor procedures | Dr. Yuki Nakamura | Mon/Wed/Thu blocks |
| OR 5 | OR Suite 5 | Trauma reserve | Dr. Adam Kowalski (trauma) | Kept open for emergencies; elective cases scheduled opportunistically when no trauma is pending |

All rooms are modeled as `Location` resources with `type.coding.code = "OR"`.

### Operating hours

- **Elective cases:** 07:00–17:00 weekdays. First case rolls back at 07:00–07:30.
- **OR 5 (trauma):** Staffed 24/7 with on-call team.
- **Weekends:** No elective cases. OR 5 available for emergencies (on-call team).
- **Last elective case start:** ~15:00–15:30 (to finish by 17:00).

## Support areas

| Location | Name | Type | Capacity | Notes |
|----------|------|------|----------|-------|
| Pre-Op Holding | Pre-Op Holding | Room | 6 bays | Patient prep area before OR |
| PACU | PACU | Room | 8 bays | Post-anesthesia recovery |
| Recovery Ward | Recovery Ward | Ward | ~20 beds | Post-surgical inpatient recovery |
| SPD | Sterile Processing | Room | — | Decontamination and sterilization of instrument trays |

## Departments (OR-adjacent)

These departments are not fully modeled as FHIR resources but are referenced in the scenario
narrative and affect operational constraints:

- **Surgical Scheduling Office** — books cases into OR time; manages the block schedule
- **Pre-Admission Testing (PAT)** — labs, anesthesia assessment, clearances (1–4 weeks pre-op)
- **Sterile Processing (SPD)** — decontaminates/sterilizes instrument trays; loaner tray
  processing requires ~6.5h (see DOMAIN.md §5)
- **Materials Management** — stock, consignment implants, vendor deliveries
- **Anesthesiology Department** — staffs anesthesia for every case
- **Pharmacy** — pre-op meds, antibiotics

## Healthcare services

| Service | Type | Primary surgeon(s) | OR(s) |
|---------|------|-------------------|-------|
| Orthopedic Surgery | SNOMED 394801008 | Dr. Vasquez | OR 2 |
| General Surgery | Service code 221 | Dr. Patel, Dr. Kowalski | OR 1, OR 3 |
| OB/GYN | SNOMED 394586005 | Dr. Nakamura | OR 4 |
| Trauma Surgery | Service code 221 | Dr. Kowalski | OR 5, OR 3 |

## Staff model

See the seed data (`seed/staff.py`) for the full practitioner roster. Summary:

| Role | Count | Coverage |
|------|-------|---------|
| Surgeons | 4 | 1–3 block days/week each |
| Anesthesiologists | 2 | Alternate daily; cover OR 1–3 and OR 4–5 respectively |
| CRNA | 1 | Floats to supplement anesthesia coverage |
| Charge nurses | 2 | Alternate days; one covers all 5 rooms |
| Circulating nurses (RN) | 6 | 1 per active room + 1 float |
| Scrub techs | 4 | 1 per active room |
| SPD technicians | 2 | Day/evening shifts |
| Pre-Op / PACU nurses | 2 | 1 pre-op, 1 PACU |
| Surgical PA | 1 | Assists in general/trauma cases |
| Vendor reps (external) | 2 | OrthoTech — primary and alternate |

### Shift patterns

- **Surgeons:** 07:00–15:00 (or –17:00 if cases run long); block days only
- **Anesthesiologists:** 06:30–16:00
- **Nursing day shift:** 06:00–18:00 (12-hour shifts)
- **Nursing night/call:** 18:00–06:00
- **SPD day:** 06:00–14:30; evening: 14:00–22:30
- **Charge nurse:** Same as nursing day shift; one on duty per day

### Block schedule (weekly)

| Day | OR 1 (Gen Surg) | OR 2 (Ortho) | OR 3 (Mixed) | OR 4 (OB/GYN) | OR 5 (Trauma) |
|-----|-----------------|--------------|--------------|----------------|---------------|
| Mon | Dr. Patel | Dr. Vasquez | Open | Dr. Nakamura | Open (trauma reserve) |
| Tue | Dr. Patel | Open | Open | Open | Open (trauma reserve) |
| Wed | Open | Dr. Vasquez | Open | Dr. Nakamura | Open (trauma reserve) |
| Thu | Dr. Patel | Open | Open | Dr. Nakamura | Open (trauma reserve) |
| Fri | Open | Dr. Vasquez | Open | Open | Open (trauma reserve) |

"Open" means the room is available for add-on/overflow cases, other surgeons, or remains idle.
Dr. Kowalski (trauma/general surgery) operates in OR 3 or OR 5 as cases arise; he does not
hold a recurring block.

## Operational characteristics

- **Daily case volume:** 8–12 cases on a typical weekday (across all 5 ORs)
- **Turnover time:** 30–45 min between cases (see DOMAIN.md §7a)
- **First-case on-time start rate:** ~60% (realistic for a community hospital)
- **OR utilization:** ~65% of available block time (national average)
- **Weekend/holiday:** Emergency-only in OR 5 with on-call team
