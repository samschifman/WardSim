# SPDX-License-Identifier: Apache-2.0
"""Programmatic timeline generator for the short perioperative scenario.

Generates timeline entries for ~164 surgical cases (June 8-26), covering the
perioperative journey: pre-op, surgery, and PACU recovery.  The TKA case
(index 23, Leonard Young) gets a 2-day compressed pre-op followed by nurse-sick-call
cancellation.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from knee_replacement.seed.schedule import (
    FIRST_NAMES_F,
    FIRST_NAMES_M,
    LAST_NAMES,
    PROCEDURES,
    CaseDef,
    ProcedureType,
)
from perioperative.seed.preop import (
    ANESTHESIA_EVAL,
    CARDIAC_CLEARANCE,
    LOINC,
    OBS_CATEGORY_SYSTEM,
    UCUM,
    ClearanceSpec,
    LabSpec,
    PreopProfile,
    get_preop_profile,
)
from wardsim_fhir.tz import local_offset_str

from .schedule_short import _generate_short_schedule

CANCELLED_TKA_INDEX = 23
TKA_PATIENT_NAME = "Leonard Young"
SIM_START_DATE = "2026-06-08"
TKA_PREOP_LEAD_DAYS = 2

_PACU_VITALS: list[tuple[str, str, str, str, float, float]] = [
    ("8867-4", "Heart rate", "/min", "/min", 78.0, 8.0),
    ("59408-5", "Oxygen saturation", "%", "%", 96.0, 2.0),
    ("8310-5", "Body temperature", "Cel", "Cel", 36.9, 0.4),
]


def generate_timeline() -> list[dict[str, Any]]:
    """Generate all perioperative timeline entries for the short schedule."""
    tz = local_offset_str()
    cases = _generate_short_schedule()
    patient_names = _compute_patient_names(cases)
    entries: list[dict[str, Any]] = []

    for i, case in enumerate(cases):
        proc = PROCEDURES[case.procedure_key]
        profile = get_preop_profile(case.procedure_key)
        name = patient_names[i]
        or_name = f"OR Suite {case.or_key[-1]}"

        start_str = f"{case.date}T{case.start_time}:00{tz}"
        start_dt = datetime.fromisoformat(start_str)
        duration_min = int(proc.duration_h * 60)
        end_dt = start_dt + timedelta(minutes=duration_min)
        birth_year = 2026 - 30 - (i * 7 % 50)

        lead_override = TKA_PREOP_LEAD_DAYS if i == CANCELLED_TKA_INDEX else None

        entries.extend(
            _case_events(
                i, proc, profile, name, or_name, start_dt, end_dt, birth_year,
                lead_override=lead_override,
            )
        )

    cancelled_case = cases[CANCELLED_TKA_INDEX]
    cancelled_name = patient_names[CANCELLED_TKA_INDEX]
    cancelled_start = datetime.fromisoformat(
        f"{cancelled_case.date}T{cancelled_case.start_time}:00{tz}"
    )
    entries.extend(_nurse_sick_events(cancelled_name, cancelled_start))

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


def _compute_patient_names(cases: list[CaseDef]) -> list[str]:
    """Reconstruct patient display names, with override for the TKA case."""
    names: list[str] = []
    idx_f = idx_m = idx_last = 0
    for i in range(len(cases)):
        if i % 2 == 0:
            first = FIRST_NAMES_F[idx_f % len(FIRST_NAMES_F)]
            idx_f += 1
        else:
            first = FIRST_NAMES_M[idx_m % len(FIRST_NAMES_M)]
            idx_m += 1
        last = LAST_NAMES[idx_last % len(LAST_NAMES)]
        idx_last += 1
        names.append(f"{first} {last}")
    if CANCELLED_TKA_INDEX < len(names):
        assert names[CANCELLED_TKA_INDEX] == TKA_PATIENT_NAME
    return names


def _nurse_sick_events(
    patient_name: str,
    surgery_dt: datetime,
) -> list[dict[str, Any]]:
    """Generate nurse-sick-call and conditional cancellation for the TKA case."""
    ci = CANCELLED_TKA_INDEX
    p = f"@patient_case_{ci}"
    a = f"@appointment_case_{ci}"
    sick_call_dt = (surgery_dt - timedelta(days=1)).replace(hour=19, minute=0)

    return [
        {
            "at": sick_call_dt.isoformat(),
            "event": f"case_{ci}_nurse_sick",
            "effects": [
                _comm(
                    f"ALERT: Circulating nurse Marcus Brown has called in sick "
                    f"and will not be available for tomorrow's cases in OR "
                    f"Suite 2. A replacement circulating nurse is needed for "
                    f"{patient_name}'s TKA scheduled at 07:30.",
                    p,
                ),
                {
                    "verb": "raise_flag",
                    "params": {
                        "code": "nurse-unavailable",
                        "subject": p,
                        "text": (
                            f"TKA at risk for {patient_name}: circulating "
                            f"nurse Marcus Brown called in sick. A qualified "
                            f"replacement nurse must be assigned before "
                            f"surgery can proceed."
                        ),
                    },
                },
                {
                    "verb": "cancel_slot",
                    "params": {
                        "schedule": "@brown_schedule",
                        "date": surgery_dt.strftime("%Y-%m-%d"),
                    },
                },
            ],
        },
        {
            "at": surgery_dt.isoformat(),
            "event": f"case_{ci}_cancelled",
            "condition": "flag_active:nurse-unavailable",
            "effects": [
                {"verb": "set_appointment_status", "params": {"ref": a, "status": "cancelled"}},
                _comm(
                    f"CANCELLED: Total knee arthroplasty for {patient_name} "
                    f"cancelled — no circulating nurse available. Marcus Brown "
                    f"called in sick and no replacement was assigned. Patient "
                    f"notified and rescheduling initiated.",
                    p,
                ),
            ],
        },
    ]


def _preop_dt(surgery_dt: datetime, days_before: int) -> datetime:
    """Pre-op event time: 09:00 on N days before surgery."""
    d = surgery_dt - timedelta(days=days_before)
    return d.replace(hour=9, minute=0, second=0, microsecond=0)


def _preop_offsets(lead: int) -> dict[str, int]:
    """Days-before-surgery offsets scaled to the pre-op lead time."""
    if lead >= 14:
        return {
            "labs_ordered": lead, "lab_results": lead - 2,
            "clearance": 7, "specialist": 5, "team": 2,
        }
    if lead >= 7:
        return {
            "labs_ordered": lead, "lab_results": lead - 2,
            "clearance": 3, "specialist": 3, "team": 1,
        }
    return {
        "labs_ordered": lead, "lab_results": max(lead - 1, 1),
        "clearance": 1, "specialist": 1, "team": 1,
    }


def _comm(message: str, patient_ref: str) -> dict[str, Any]:
    return {"verb": "emit_communication", "params": {"message": message, "patient": patient_ref}}


def _create_obs(
    loinc_code: str,
    display: str,
    category: str,
    patient_ref: str,
    *,
    value_string: str | None = None,
    value_quantity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {
        "resourceType": "Observation",
        "status": "final",
        "category": [{"coding": [{"system": OBS_CATEGORY_SYSTEM, "code": category}]}],
        "code": {"coding": [{"system": LOINC, "code": loinc_code, "display": display}]},
        "subject": {"reference": patient_ref},
    }
    if value_string is not None:
        params["valueString"] = value_string
    if value_quantity is not None:
        params["valueQuantity"] = value_quantity
    return {"verb": "create_resource", "params": params}


def _det_lab_value(lab: LabSpec, idx: int) -> float:
    span = lab.normal_high - lab.normal_low
    frac = ((idx * 7 + 3) % 100) / 100.0
    return round(lab.normal_low + span * frac, 2)


def _lab_obs_effect(lab: LabSpec, case_idx: int, lab_idx: int, patient_ref: str) -> dict[str, Any]:
    vq = None
    if lab.unit and lab.normal_high > 0:
        vq = {
            "value": _det_lab_value(lab, case_idx + lab_idx),
            "unit": lab.unit,
            "system": UCUM,
            "code": lab.ucum_code,
        }
    return _create_obs(lab.loinc_code, lab.display, "laboratory", patient_ref, value_quantity=vq)


def _clearance_obs_effect(
    cl: ClearanceSpec, patient_name: str, proc_name: str, patient_ref: str,
) -> dict[str, Any]:
    summary = cl.summary_template.format(patient=patient_name, procedure=proc_name)
    return _create_obs(cl.loinc_code, cl.display, "exam", patient_ref, value_string=summary)


def _pacu_vital_effects(case_idx: int, patient_ref: str) -> list[dict[str, Any]]:
    effects: list[dict[str, Any]] = []
    for loinc, display, unit, ucum, base, var in _PACU_VITALS:
        delta = ((case_idx * 13 + 5) % 20 - 10) * 0.1
        value = round(base + delta * var, 1)
        effects.append(_create_obs(
            loinc, display, "vital-signs", patient_ref,
            value_quantity={"value": value, "unit": unit, "system": UCUM, "code": ucum},
        ))
    sys_val = 122 + ((case_idx * 11 + 7) % 20)
    dia_val = 72 + ((case_idx * 7 + 3) % 15)
    bp_code = {"coding": [
        {"system": LOINC, "code": "85354-9", "display": "Blood pressure panel"},
    ]}
    sys_code = {"coding": [
        {"system": LOINC, "code": "8480-6", "display": "Systolic BP"},
    ]}
    dia_code = {"coding": [
        {"system": LOINC, "code": "8462-4", "display": "Diastolic BP"},
    ]}
    mmhg = {"unit": "mmHg", "system": UCUM, "code": "mm[Hg]"}
    effects.append({"verb": "create_resource", "params": {
        "resourceType": "Observation",
        "status": "final",
        "category": [{"coding": [
            {"system": OBS_CATEGORY_SYSTEM, "code": "vital-signs"},
        ]}],
        "code": bp_code,
        "subject": {"reference": patient_ref},
        "component": [
            {"code": sys_code, "valueQuantity": {"value": sys_val, **mmhg}},
            {"code": dia_code, "valueQuantity": {"value": dia_val, **mmhg}},
        ],
    }})
    return effects


def _case_events(
    i: int,
    proc: ProcedureType,
    profile: PreopProfile,
    patient_name: str,
    or_name: str,
    start_dt: datetime,
    end_dt: datetime,
    birth_year: int,
    *,
    lead_override: int | None = None,
) -> list[dict[str, Any]]:
    """Generate all timeline entries for a single surgical case."""
    p = f"@patient_case_{i}"
    a = f"@appointment_case_{i}"
    e = f"@encounter_case_{i}"
    pr = f"@procedure_case_{i}"
    events: list[dict[str, Any]] = []

    is_emergency = profile.lead_time_days == 0
    lead = lead_override if lead_override is not None else profile.lead_time_days
    sim_start = datetime.fromisoformat(f"{SIM_START_DATE}T00:00:00{local_offset_str()}")

    if not is_emergency and lead > 0:
        offsets = _preop_offsets(lead)

        dt = _preop_dt(start_dt, offsets["labs_ordered"])
        if dt >= sim_start:
            events.append({
                "at": dt.isoformat(),
                "event": f"case_{i}_preop_labs_ordered",
                "effects": [_comm(
                    f"Pre-op labs ordered for {patient_name} — {proc.name} in {or_name}", p,
                )],
            })

        if profile.labs:
            dt = _preop_dt(start_dt, offsets["lab_results"])
            if dt >= sim_start:
                lab_effects: list[dict[str, Any]] = [
                    _lab_obs_effect(lab, i, j, p) for j, lab in enumerate(profile.labs)
                ]
                lab_names = ", ".join(lab.display for lab in profile.labs)
                lab_effects.append(_comm(f"Lab results for {patient_name}: {lab_names}", p))
                events.append({
                    "at": dt.isoformat(),
                    "event": f"case_{i}_lab_results",
                    "effects": lab_effects,
                })

        if profile.clearances:
            dt = _preop_dt(start_dt, offsets["clearance"])
            if dt >= sim_start:
                cl_effects: list[dict[str, Any]] = [
                    _clearance_obs_effect(cl, patient_name, proc.name, p)
                    for cl in profile.clearances
                ]
                cl_effects.append(_comm(
                    profile.clearances[0].summary_template.format(
                        patient=patient_name, procedure=proc.name,
                    ), p,
                ))
                events.append({
                    "at": dt.isoformat(),
                    "event": f"case_{i}_medical_clearance",
                    "effects": cl_effects,
                })

        spec_effects: list[dict[str, Any]] = []
        if profile.mrsa_screen:
            spec_effects.append(_create_obs(
                "67862-3", "MRSA screening result", "laboratory", p,
                value_string=f"MRSA nasal screen negative — {patient_name} cleared",
            ))
        if profile.dental_clearance:
            spec_effects.append(_create_obs(
                "67862-3", "Dental clearance note", "exam", p,
                value_string=(
                    f"Dental clearance obtained for {patient_name}"
                    " — no active oral infections"
                ),
            ))
        age = 2026 - birth_year
        if profile.cardiac_clearance_age is not None and age >= profile.cardiac_clearance_age:
            spec_effects.append(_create_obs(
                CARDIAC_CLEARANCE.loinc_code, CARDIAC_CLEARANCE.display, "exam", p,
                value_string=CARDIAC_CLEARANCE.summary_template.format(
                    patient=patient_name, procedure=proc.name,
                ),
            ))
        if spec_effects:
            dt = _preop_dt(start_dt, offsets["specialist"])
            if dt >= sim_start:
                spec_effects.append(_comm(f"Specialist clearances complete for {patient_name}", p))
                events.append({
                    "at": dt.isoformat(),
                    "event": f"case_{i}_specialist_clearances",
                    "effects": spec_effects,
                })

        dt = _preop_dt(start_dt, offsets["team"])
        if dt >= sim_start:
            events.append({
                "at": dt.isoformat(),
                "event": f"case_{i}_team_confirmed",
                "effects": [_comm(
                    f"Surgical team confirmed for {patient_name} — {proc.name} in {or_name}", p,
                )],
            })

    condition = (
        f"flag_inactive:nurse-unavailable && appointment_active:appointment_case_{i}"
        if i == CANCELLED_TKA_INDEX else None
    )

    events.append({
        "at": (start_dt - timedelta(minutes=90)).isoformat(),
        "event": f"case_{i}_checkin",
        **({"condition": condition} if condition else {}),
        "effects": [
            {"verb": "set_appointment_status", "params": {"ref": a, "status": "arrived"}},
            _comm(f"{patient_name} checked in for {proc.name}", p),
        ],
    })

    def _evt(at: str, event: str, effects: list[dict[str, Any]]) -> dict[str, Any]:
        entry: dict[str, Any] = {"at": at, "event": event, "effects": effects}
        if condition:
            entry["condition"] = condition
        return entry

    events.append(_evt(
        (start_dt - timedelta(minutes=60)).isoformat(),
        f"case_{i}_preop_holding",
        [
            {"verb": "update_resource", "params": {"ref": e, "status": "arrived"}},
            _comm(f"{patient_name} in pre-op holding — vitals and consent verified", p),
        ],
    ))

    events.append(_evt(
        (start_dt - timedelta(minutes=30)).isoformat(),
        f"case_{i}_anesthesia_eval",
        [
            _create_obs(
                ANESTHESIA_EVAL.loinc_code, ANESTHESIA_EVAL.display, "exam", p,
                value_string=ANESTHESIA_EVAL.summary_template.format(
                    patient=patient_name, procedure=proc.name,
                ),
            ),
            _comm(f"Pre-anesthesia evaluation complete for {patient_name}", p),
        ],
    ))

    events.append(_evt(
        start_dt.isoformat(),
        f"case_{i}_wheels_in",
        [
            {"verb": "update_resource", "params": {"ref": e, "status": "in-progress"}},
            _comm(f"{patient_name} wheels in to {or_name} for {proc.name}", p),
        ],
    ))

    events.append(_evt(
        (start_dt + timedelta(minutes=5)).isoformat(),
        f"case_{i}_who_signin",
        [_comm(
            f"WHO Surgical Safety Checklist Sign-In complete — {patient_name}, {proc.name}", p,
        )],
    ))

    incision_dt = start_dt + timedelta(minutes=15)
    events.append(_evt(
        incision_dt.isoformat(),
        f"case_{i}_incision",
        [
            {"verb": "update_resource", "params": {"ref": pr, "status": "in-progress"}},
            _comm(f"Incision — {proc.name} underway for {patient_name}", p),
        ],
    ))

    closure_dt = max(end_dt - timedelta(minutes=10), incision_dt + timedelta(minutes=5))
    events.append(_evt(
        closure_dt.isoformat(),
        f"case_{i}_closure",
        [
            {"verb": "update_resource", "params": {"ref": pr, "status": "completed"}},
            _comm(f"Closure complete — {proc.name} finished for {patient_name}", p),
        ],
    ))

    events.append(_evt(
        (end_dt + timedelta(minutes=5)).isoformat(),
        f"case_{i}_wheels_out",
        [_comm(f"{patient_name} wheels out from {or_name} to PACU", p)],
    ))

    vitals = _pacu_vital_effects(i, p)
    vitals.append(_comm(f"Initial PACU vitals recorded for {patient_name}", p))
    events.append(_evt(
        (end_dt + timedelta(minutes=15)).isoformat(),
        f"case_{i}_pacu_vitals",
        vitals,
    ))

    events.append(_evt(
        (end_dt + timedelta(minutes=60)).isoformat(),
        f"case_{i}_pacu_discharge",
        [
            {"verb": "update_resource", "params": {"ref": e, "status": "finished"}},
            {"verb": "set_appointment_status", "params": {"ref": a, "status": "fulfilled"}},
            _comm(f"{patient_name} discharged from PACU — {proc.name} complete", p),
        ],
    ))

    return events
