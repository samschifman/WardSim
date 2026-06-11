# SPDX-License-Identifier: Apache-2.0
"""Timeline generator for the cascade disruption scenario.

Generates events for a single OR day with three cascading disruptions:
nurse sick calls (OR 2 and OR 3), vendor delay (OR 4), and an emergency
add-on. Each disruption has conditional cancellation and lifecycle events.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from knee_replacement.seed.schedule import PROCEDURES, _generate_case_schedule
from wardsim_fhir.tz import local_offset_str

from .baseline import CASES, DATE, DISRUPTION_CASE_COUNT, PADDING_END, PADDING_START

DISRUPTED_CASES = {1, 2, 4, 6}
EMERGENCY_CASE = 13


def generate_timeline() -> list[dict[str, Any]]:
    """Generate all cascade scenario timeline entries."""
    tz = local_offset_str()
    entries: list[dict[str, Any]] = []

    entries.append(_comm_event(
        f"{DATE}T06:00:00{tz}", "morning_briefing",
        "Good morning. All 5 ORs are scheduled today with 13 elective cases. "
        "Full staffing confirmed. Equipment and instruments verified.",
        "@patient_case_0",
    ))

    entries.extend(_nurse_sick_events(
        f"{DATE}T06:45:00{tz}",
        case_index=2,
        nurse_name="Marcus Brown",
        or_name="OR Suite 2",
        patient_name="Leonard Young",
        procedure_name="Total knee arthroplasty",
        flag_code="nurse-unavailable-or2",
        schedule_label="@brown_schedule",
    ))

    entries.extend(_nurse_sick_events(
        f"{DATE}T07:15:00{tz}",
        case_index=4,
        nurse_name="Sofia Garcia",
        or_name="OR Suite 3",
        patient_name="James Wilson",
        procedure_name="Laparoscopic cholecystectomy",
        flag_code="nurse-unavailable-or3",
        schedule_label="@garcia_schedule",
    ))

    entries.extend(_vendor_delay_events(
        f"{DATE}T07:20:00{tz}",
        case_index=6,
        patient_name="Diana Martinez",
        procedure_name="Hysterectomy",
    ))

    entries.extend(_surgeon_unavailable_events(
        f"{DATE}T09:30:00{tz}",
        case_index=1,
        surgeon_name="Dr. Adam Kowalski",
        patient_name="Patricia Adams",
        procedure_name="Inguinal hernia repair",
        schedule_label="@kowalski_schedule",
    ))

    entries.append(_comm_event(
        f"{DATE}T08:00:00{tz}", "emergency_arrival",
        "EMERGENCY: Carlos Rivera, 45M, presenting from ED with acute "
        "appendicitis. Requires urgent appendectomy. Needs an available OR "
        "and surgical team. Current status: waitlist.",
        "@patient_case_13",
    ))

    for case in CASES:
        proc = PROCEDURES[case.procedure_key]
        start_str = f"{DATE}T{case.start_time}:00{tz}"
        start_dt = datetime.fromisoformat(start_str)
        duration_min = int(proc.duration_h * 60)
        end_dt = start_dt + timedelta(minutes=duration_min)

        condition = _condition_for_case(case.index)
        cancel_condition = _cancel_condition_for_case(case.index)

        if cancel_condition:
            entries.append({
                "at": start_str,
                "event": f"case_{case.index}_cancelled",
                "condition": cancel_condition,
                "effects": [
                    {"verb": "set_appointment_status",
                     "params": {"ref": f"@appointment_case_{case.index}", "status": "cancelled"}},
                    _comm(
                        f"CANCELLED: {proc.name} for {case.patient_name} in "
                        f"OR Suite {case.or_key[-1]} — staffing/resource issue unresolved.",
                        f"@patient_case_{case.index}",
                    ),
                ],
            })

        if not case.is_emergency:
            entries.extend(_case_lifecycle(
                case.index, case.patient_name, proc.name,
                f"OR Suite {case.or_key[-1]}", start_dt, end_dt, condition,
            ))

    tz = local_offset_str()
    padding_cases = _generate_case_schedule()
    padding_filtered = [
        c for c in padding_cases
        if (PADDING_START <= c.date <= PADDING_END) and c.date != DATE
    ]
    for i, case in enumerate(padding_filtered):
        li = i + DISRUPTION_CASE_COUNT
        proc = PROCEDURES[case.procedure_key]
        start_str = f"{case.date}T{case.start_time}:00{tz}"
        start_dt = datetime.fromisoformat(start_str)
        duration_min = int(proc.duration_h * 60)
        end_dt = start_dt + timedelta(minutes=duration_min)
        or_name = f"OR Suite {case.or_key[-1]}"

        idx_f = idx_m = idx_last = 0
        for j in range(i + 1):
            if j % 2 == 0:
                idx_f += 1
            else:
                idx_m += 1
            idx_last += 1
        from knee_replacement.seed.schedule import (
            FIRST_NAMES_F,
            FIRST_NAMES_M,
            LAST_NAMES,
        )

        if i % 2 == 0:
            first = FIRST_NAMES_F[(idx_f - 1) % len(FIRST_NAMES_F)]
        else:
            first = FIRST_NAMES_M[(idx_m - 1) % len(FIRST_NAMES_M)]
        last = LAST_NAMES[(idx_last - 1) % len(LAST_NAMES)]
        name = f"{first} {last}"

        entries.extend(_case_lifecycle(
            li, name, proc.name, or_name, start_dt, end_dt, condition=None,
        ))

    entries.sort(key=lambda e: e["at"])

    if entries:
        last_dt = datetime.fromisoformat(entries[-1]["at"])
        complete_dt = last_dt + timedelta(minutes=5)
        entries.append({
            "at": complete_dt.isoformat(),
            "event": "sim_complete",
            "effects": [{"verb": "transition_run_state", "params": {"target": "completed"}}],
        })

    return entries


def _condition_for_case(index: int) -> str | None:
    flag_conds = {
        1: "flag_inactive:surgeon-unavailable-or1",
        2: "flag_inactive:nurse-unavailable-or2",
        4: "flag_inactive:nurse-unavailable-or3",
        6: "flag_inactive:vendor-rep-delayed-or4",
    }
    flag = flag_conds.get(index)
    if flag is None:
        return None
    return f"{flag} && appointment_active:appointment_case_{index}"


def _cancel_condition_for_case(index: int) -> str | None:
    if index == 1:
        return "flag_active:surgeon-unavailable-or1"
    if index == 2:
        return "flag_active:nurse-unavailable-or2"
    if index == 4:
        return "flag_active:nurse-unavailable-or3"
    if index == 6:
        return "flag_active:vendor-rep-delayed-or4"
    return None


def _comm(message: str, patient_ref: str) -> dict[str, Any]:
    return {"verb": "emit_communication", "params": {"message": message, "patient": patient_ref}}


def _comm_event(at: str, event: str, message: str, patient_ref: str) -> dict[str, Any]:
    return {"at": at, "event": event, "effects": [_comm(message, patient_ref)]}


def _nurse_sick_events(
    at: str,
    case_index: int,
    nurse_name: str,
    or_name: str,
    patient_name: str,
    procedure_name: str,
    flag_code: str,
    schedule_label: str,
) -> list[dict[str, Any]]:
    p = f"@patient_case_{case_index}"
    return [{
        "at": at,
        "event": f"case_{case_index}_nurse_sick",
        "effects": [
            _comm(
                f"ALERT: Circulating nurse {nurse_name} has called in sick "
                f"and will not be available for today's cases in {or_name}. "
                f"A replacement is needed for {patient_name}'s "
                f"{procedure_name} scheduled at {CASES[case_index].start_time}.",
                p,
            ),
            {
                "verb": "raise_flag",
                "params": {
                    "code": flag_code,
                    "subject": p,
                    "text": (
                        f"{procedure_name} at risk for {patient_name}: "
                        f"circulating nurse {nurse_name} called in sick. "
                        f"A qualified replacement must be assigned."
                    ),
                },
            },
            {
                "verb": "cancel_slot",
                "params": {
                    "schedule": schedule_label,
                    "date": DATE,
                },
            },
        ],
    }]


def _vendor_delay_events(
    at: str,
    case_index: int,
    patient_name: str,
    procedure_name: str,
) -> list[dict[str, Any]]:
    p = f"@patient_case_{case_index}"
    return [{
        "at": at,
        "event": f"case_{case_index}_vendor_delay",
        "effects": [
            _comm(
                f"ALERT: OrthoTech vendor rep David Mitchell reports delay. "
                f"Morcellation instrument set for {patient_name}'s "
                f"{procedure_name} in OR Suite 4 will not arrive in time "
                f"for SPD sterilization. Surgery at risk — 6.5h "
                f"sterilization lead time required. "
                f"Alternate rep Sarah Cooper may be available.",
                p,
            ),
            {
                "verb": "raise_flag",
                "params": {
                    "code": "vendor-rep-delayed-or4",
                    "subject": p,
                    "text": (
                        f"{procedure_name} at risk for {patient_name}: vendor "
                        f"rep delayed, morcellation instrument set will "
                        f"miss SPD sterilization window. An alternate rep "
                        f"is needed."
                    ),
                },
            },
            {"verb": "mark_device_unavailable", "params": {
                "ref": "@hip_device",
                "patient": p,
                "appointment": f"@appointment_case_{case_index}",
            }},
        ],
    }]


def _surgeon_unavailable_events(
    at: str,
    case_index: int,
    surgeon_name: str,
    patient_name: str,
    procedure_name: str,
    schedule_label: str,
) -> list[dict[str, Any]]:
    p = f"@patient_case_{case_index}"
    return [{
        "at": at,
        "event": f"case_{case_index}_surgeon_unavailable",
        "effects": [
            _comm(
                f"ALERT: {surgeon_name} has a family emergency and must "
                f"leave the hospital immediately. All remaining cases for "
                f"{surgeon_name} today cannot proceed. {patient_name}'s "
                f"{procedure_name} must be cancelled and rescheduled — "
                f"the patient consented to this specific surgeon and the "
                f"procedure requires privileges only {surgeon_name} holds.",
                p,
            ),
            {
                "verb": "raise_flag",
                "params": {
                    "code": "surgeon-unavailable-or1",
                    "subject": p,
                    "text": (
                        f"{procedure_name} cannot proceed for "
                        f"{patient_name}: {surgeon_name} unavailable "
                        f"(family emergency). This case cannot be "
                        f"resolved by staff substitution — it must be "
                        f"cancelled and rescheduled."
                    ),
                },
            },
            {
                "verb": "cancel_slot",
                "params": {
                    "schedule": schedule_label,
                    "date": DATE,
                },
            },
        ],
    }]


def _case_lifecycle(
    index: int,
    patient_name: str,
    proc_name: str,
    or_name: str,
    start_dt: datetime,
    end_dt: datetime,
    condition: str | None,
) -> list[dict[str, Any]]:
    p = f"@patient_case_{index}"
    a = f"@appointment_case_{index}"
    e = f"@encounter_case_{index}"
    pr = f"@procedure_case_{index}"
    events: list[dict[str, Any]] = []

    def _evt(at: str, event: str, effects: list[dict[str, Any]]) -> dict[str, Any]:
        entry: dict[str, Any] = {"at": at, "event": event, "effects": effects}
        if condition:
            entry["condition"] = condition
        return entry

    events.append(_evt(
        (start_dt - timedelta(minutes=30)).isoformat(),
        f"case_{index}_checkin",
        [
            {"verb": "set_appointment_status", "params": {"ref": a, "status": "arrived"}},
            _comm(f"{patient_name} checked in for {proc_name}", p),
        ],
    ))

    events.append(_evt(
        start_dt.isoformat(),
        f"case_{index}_wheels_in",
        [
            {"verb": "update_resource", "params": {"ref": e, "status": "in-progress"}},
            _comm(f"{patient_name} wheels in to {or_name} for {proc_name}", p),
        ],
    ))

    incision_dt = start_dt + timedelta(minutes=10)
    events.append(_evt(
        incision_dt.isoformat(),
        f"case_{index}_incision",
        [
            {"verb": "update_resource", "params": {"ref": pr, "status": "in-progress"}},
            _comm(f"Incision — {proc_name} underway for {patient_name}", p),
        ],
    ))

    closure_dt = max(end_dt - timedelta(minutes=10), incision_dt + timedelta(minutes=5))
    events.append(_evt(
        closure_dt.isoformat(),
        f"case_{index}_closure",
        [
            {"verb": "update_resource", "params": {"ref": pr, "status": "completed"}},
            _comm(f"Closure complete — {proc_name} finished for {patient_name}", p),
        ],
    ))

    events.append(_evt(
        (end_dt + timedelta(minutes=5)).isoformat(),
        f"case_{index}_wheels_out",
        [_comm(f"{patient_name} wheels out from {or_name} to PACU", p)],
    ))

    events.append(_evt(
        (end_dt + timedelta(minutes=30)).isoformat(),
        f"case_{index}_pacu_discharge",
        [
            {"verb": "update_resource", "params": {"ref": e, "status": "finished"}},
            {"verb": "set_appointment_status", "params": {"ref": a, "status": "fulfilled"}},
            _comm(f"{patient_name} discharged from PACU — {proc_name} complete", p),
        ],
    ))

    return events
