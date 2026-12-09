# SPDX-License-Identifier: Apache-2.0
"""Built-in command handlers — generic implementations for common commands.

Scenarios reference these via ``builtin:handle_name`` in their branch
handler spec.  They work for any scenario without hardcoded labels or
case indices.  Scenarios only need custom handlers when the built-in
logic is insufficient (e.g., domain-specific deadline validation).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from wardsim_contracts.scenario import EffectSpec, EffectVerb

from .effects import EffectContext, FHIRBackend, apply_effects

logger = logging.getLogger(__name__)


def handle_assign_staff(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Replace a staff member on an appointment and clear patient flags.

    Reads the appointment, replaces the first nursing/tech participant
    with the new PractitionerRole, clears active flags scoped to that
    patient, and emits a confirmation.
    """
    appointment_id = body.get("appointmentId")
    if not appointment_id:
        return {"status": "rejected", "reason": "appointmentId is required."}

    practitioner_role_id = body.get("practitionerRoleId")
    if not practitioner_role_id:
        return {"status": "rejected", "reason": "practitionerRoleId is required."}

    try:
        new_role = backend.read("PractitionerRole", practitioner_role_id)
    except Exception:
        return {
            "status": "rejected",
            "reason": (
                f"PractitionerRole/{practitioner_role_id} not found. "
                f"Pass the numeric FHIR ID, not the name. "
                f"Use list_available_staff to find the correct ID."
            ),
        }

    fallback = f"PractitionerRole/{practitioner_role_id}"
    new_display = new_role.get("practitioner", {}).get("display", fallback)
    new_role_ref = f"PractitionerRole/{practitioner_role_id}"

    appt = backend.read("Appointment", appointment_id)

    patient_ref = _find_patient_ref(appt)
    participants = appt.get("participant", [])
    replaced = _replace_unavailable_participant(
        participants,
        new_role_ref,
        new_display,
    )
    backend.update("Appointment", appointment_id, {"participant": participants})

    effects: list[EffectSpec] = []
    effects.extend(_find_flags_for_patient(backend, context, patient_ref))

    effects.append(
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": (
                    f"Staff replacement confirmed: {new_display} assigned"
                    f"{f', replacing {replaced}' if replaced else ''}."
                ),
                "subject": f"Appointment/{appointment_id}",
            },
        )
    )

    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results) + 1,
        "effect_results": results,
        "replacement": new_display,
        "replaced": replaced,
    }


def handle_cancel_appointment(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Cancel an appointment by ID and clear active flags on that patient only."""
    appointment_id = body.get("appointmentId")
    if not appointment_id:
        return {"status": "rejected", "reason": "appointmentId is required."}

    reason = body.get("reason", "Cancelled by agent")

    appt = backend.read("Appointment", appointment_id)
    patient_ref = _find_patient_ref(appt)

    effects: list[EffectSpec] = []
    effects.append(
        EffectSpec(
            verb=EffectVerb.SET_APPOINTMENT_STATUS,
            params={"ref": f"Appointment/{appointment_id}", "status": "cancelled"},
        )
    )
    effects.extend(_find_flags_for_patient(backend, context, patient_ref))
    effects.append(
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": f"Appointment cancelled: {reason}",
                "subject": f"Appointment/{appointment_id}",
            },
        )
    )
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
    }


def handle_reschedule_appointment(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Cancel an appointment and create a new one at a different time.

    Reads the original appointment to copy participants and service type,
    cancels it, then creates a new booked appointment at the time specified
    by newSlotId (reads the Slot for start/end) or newStart/newEnd.
    Optionally accepts locationId to place the case in a specific OR room.
    Validates that the target OR has no overlapping appointments.
    """
    appointment_id = body.get("appointmentId")
    if not appointment_id:
        return {"status": "rejected", "reason": "appointmentId is required."}

    new_slot_id = body.get("newSlotId")
    new_start = body.get("newStart")
    new_end = body.get("newEnd")
    location_id = body.get("locationId")

    if not new_slot_id and not new_start:
        return {
            "status": "rejected",
            "reason": (
                "Either newSlotId or newStart/newEnd is required. "
                "Use list_available_slots to find a slot."
            ),
        }

    old_appt = backend.read("Appointment", appointment_id)

    if new_slot_id:
        slot = backend.read("Slot", new_slot_id)
        new_start = slot.get("start")
        new_end = slot.get("end")

    if not new_start:
        return {"status": "rejected", "reason": "Could not determine new start time."}

    new_start_dt = datetime.fromisoformat(str(new_start).replace("Z", "+00:00"))
    if new_end:
        new_end_dt = datetime.fromisoformat(str(new_end).replace("Z", "+00:00"))
    elif old_appt.get("start") and old_appt.get("end"):
        old_start_dt = datetime.fromisoformat(str(old_appt["start"]).replace("Z", "+00:00"))
        old_end_dt = datetime.fromisoformat(str(old_appt["end"]).replace("Z", "+00:00"))
        new_end_dt = new_start_dt + (old_end_dt - old_start_dt)
    else:
        new_end_dt = new_start_dt + timedelta(hours=2)

    patient_ref = _find_patient_ref(old_appt)
    participants = list(old_appt.get("participant", []))

    or_ref = ""
    or_name = ""
    patient_name = ""
    for p in participants:
        ref = p.get("actor", {}).get("reference", "")
        disp = p.get("actor", {}).get("display", "")
        if ref.startswith("Patient/"):
            patient_name = disp
        elif ref.startswith("Location/"):
            or_ref = ref
            or_name = disp

    if location_id:
        new_loc = backend.read("Location", location_id)
        new_or_ref = f"Location/{location_id}"
        new_or_name = new_loc.get("name", new_or_ref)
        for p in participants:
            if p.get("actor", {}).get("reference", "").startswith("Location/"):
                p["actor"] = {"reference": new_or_ref, "display": new_or_name}
                break
        or_ref = new_or_ref
        or_name = new_or_name

    conflict = _check_or_overlap(
        backend,
        or_ref,
        new_start_dt,
        new_end_dt,
        exclude_id=appointment_id,
    )
    if conflict:
        return {"status": "rejected", "reason": conflict}

    proc_name = old_appt.get("serviceType", [{}])[0].get("text", "Procedure")

    # Create the replacement before cancelling the original so the cancel
    # effect can carry both sides — its event maps to appointment.rescheduled
    # (not appointment.cancelled), so consumers don't classify the
    # resolution as a new disruption.
    new_appt_data: dict[str, Any] = {
        "resourceType": "Appointment",
        "status": "booked",
        "start": new_start,
        "end": new_end_dt.isoformat(),
        "serviceType": old_appt.get("serviceType", []),
        "participant": participants,
    }
    new_appt = backend.create("Appointment", new_appt_data)
    appt_ref = f"Appointment/{new_appt['id']}"

    cancel_effects: list[EffectSpec] = [
        EffectSpec(
            verb=EffectVerb.SET_APPOINTMENT_STATUS,
            params={
                "ref": f"Appointment/{appointment_id}",
                "status": "cancelled",
                "reason": "rescheduled",
                "original": f"Appointment/{appointment_id}",
                "newAppointment": appt_ref,
                "newStart": new_start,
                "newEnd": new_end_dt.isoformat(),
            },
        )
    ]
    cancel_effects.extend(_find_flags_for_patient(backend, context, patient_ref))
    cancel_results = apply_effects(backend, cancel_effects, context)

    svc_type = old_appt.get("serviceType", [{}])[0]
    encounter_data: dict[str, Any] = {
        "resourceType": "Encounter",
        "status": "planned",
        "class": {
            "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
            "code": "IMP",
            "display": "inpatient encounter",
        },
        "type": [svc_type] if svc_type else [],
        "subject": {"reference": patient_ref, "display": patient_name},
        "period": {"start": new_start, "end": new_end_dt.isoformat()},
    }
    if or_ref:
        encounter_data["location"] = [
            {"location": {"reference": or_ref, "display": or_name}, "status": "planned"},
        ]
    new_encounter = backend.create("Encounter", encounter_data)
    encounter_ref = f"Encounter/{new_encounter['id']}"

    procedure_data: dict[str, Any] = {
        "resourceType": "Procedure",
        "status": "preparation",
        "code": svc_type if svc_type else {},
        "subject": {"reference": patient_ref, "display": patient_name},
        "performedPeriod": {"start": new_start, "end": new_end_dt.isoformat()},
    }
    new_procedure = backend.create("Procedure", procedure_data)
    procedure_ref = f"Procedure/{new_procedure['id']}"

    lifecycle = _build_lifecycle_events(
        patient_name=patient_name,
        proc_name=proc_name,
        or_name=or_name,
        start_dt=new_start_dt,
        end_dt=new_end_dt,
        appt_ref=appt_ref,
        encounter_ref=encounter_ref,
        procedure_ref=procedure_ref,
        patient_ref=patient_ref or "",
    )

    effects = [
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": (
                    f"Appointment rescheduled: original cancelled, "
                    f"new appointment {appt_ref} "
                    f"booked at {new_start} in {or_name}."
                ),
                "subject": f"Appointment/{appointment_id}",
            },
        )
    ]
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(cancel_results) + len(results) + 3,
        "effect_results": cancel_results + results,
        "cancelled_appointment": appointment_id,
        "new_appointment_id": new_appt.get("id"),
        "new_encounter_id": new_encounter.get("id"),
        "new_procedure_id": new_procedure.get("id"),
        "new_start": new_start,
        "new_end": new_end_dt.isoformat(),
        "location_id": or_ref.split("/")[-1] if or_ref else None,
        "or_name": or_name,
        "schedule_events": lifecycle,
    }


def handle_send_communication(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Send a free-text communication."""
    message = body.get("payload", "")
    if not message:
        return {"status": "rejected", "reason": "payload is required."}

    params: dict[str, Any] = {"message": message}
    recipient = body.get("recipientRef")
    if recipient:
        params["recipient"] = recipient

    effects = [EffectSpec(verb=EffectVerb.EMIT_COMMUNICATION, params=params)]
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
    }


def handle_assign_alternate_rep(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Clear vendor-delay flag on the appointment's patient and mark device available."""
    appointment_id = body.get("appointmentId")
    effects: list[EffectSpec] = []

    if appointment_id:
        appt = backend.read("Appointment", appointment_id)
        patient_ref = _find_patient_ref(appt)
        effects.extend(_find_flags_for_patient(backend, context, patient_ref))

    for label, ref in context.label_refs.items():
        if "device" in label and ref.startswith("Device/"):
            effects.append(
                EffectSpec(
                    verb=EffectVerb.MARK_DEVICE_AVAILABLE,
                    params={"ref": ref},
                )
            )
            break

    effects.append(
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": "Alternate vendor rep confirmed. Instruments en route.",
            },
        )
    )

    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
    }


def handle_swap_into_slot(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Book an appointment into a slot and generate lifecycle events.

    Reads the target Slot, aligns the appointment's start/end to the slot
    times, marks the slot busy, and books the appointment.
    """
    appointment_id = body.get("appointmentId")
    if not appointment_id:
        return {"status": "rejected", "reason": "appointmentId is required."}

    slot_id = body.get("slotId")
    if not slot_id:
        return {"status": "rejected", "reason": "slotId is required."}

    try:
        slot = backend.read("Slot", slot_id)
    except Exception:
        return {
            "status": "rejected",
            "reason": (f"Slot/{slot_id} not found. Use list_available_slots to find a valid slot."),
        }
    if slot.get("status") == "busy-unavailable":
        return {
            "status": "rejected",
            "reason": f"Slot/{slot_id} is blocked (busy-unavailable).",
        }

    appt = backend.read("Appointment", appointment_id)

    appt_update: dict[str, Any] = {"status": "booked"}
    slot_start = slot.get("start")
    slot_end = slot.get("end")
    if slot_start and slot_end:
        appt_update["start"] = slot_start
        appt_update["end"] = slot_end
        appt["start"] = slot_start
        appt["end"] = slot_end
    backend.update("Appointment", appointment_id, appt_update)
    backend.update("Slot", slot_id, {"status": "busy"})

    appt_ref = f"Appointment/{appointment_id}"
    patient_ref = _find_patient_ref(appt)

    patient_name = ""
    or_name = ""
    for p in appt.get("participant", []):
        ref = p.get("actor", {}).get("reference", "")
        disp = p.get("actor", {}).get("display", "")
        if ref.startswith("Patient/"):
            patient_name = disp
        elif ref.startswith("Location/"):
            or_name = disp
    proc_name = appt.get("serviceType", [{}])[0].get("text", "Procedure")

    effects = [
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": "Case booked into OR slot. Surgical team assembling.",
                "subject": appt_ref,
            },
        )
    ]
    results = apply_effects(backend, effects, context)

    result: dict[str, Any] = {
        "status": "applied",
        "effects_applied": len(results) + 1,
        "effect_results": results,
    }

    start_str = appt.get("start", "")
    end_str = appt.get("end", "")
    if start_str and end_str and patient_ref:
        start_dt = datetime.fromisoformat(str(start_str).replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(str(end_str).replace("Z", "+00:00"))

        encounters = backend.search("Encounter", {"subject": patient_ref})
        planned_enc = next(
            (e for e in encounters if e.get("status") == "planned"),
            None,
        )
        procedures = backend.search("Procedure", {"subject": patient_ref})
        prep_proc = next(
            (p for p in procedures if p.get("status") == "preparation"),
            None,
        )

        if planned_enc and prep_proc:
            encounter_ref = f"Encounter/{planned_enc['id']}"
            procedure_ref = f"Procedure/{prep_proc['id']}"
            lifecycle = _build_lifecycle_events(
                patient_name=patient_name,
                proc_name=proc_name,
                or_name=or_name,
                start_dt=start_dt,
                end_dt=end_dt,
                appt_ref=appt_ref,
                encounter_ref=encounter_ref,
                procedure_ref=procedure_ref,
                patient_ref=patient_ref,
                event_prefix="booked",
            )
            result["schedule_events"] = lifecycle

    return result


def _build_lifecycle_events(
    patient_name: str,
    proc_name: str,
    or_name: str,
    start_dt: datetime,
    end_dt: datetime,
    appt_ref: str,
    encounter_ref: str,
    procedure_ref: str,
    patient_ref: str,
    event_prefix: str = "rescheduled",
) -> list[dict[str, Any]]:
    """Build the 6 standard surgical lifecycle events for a case."""
    events: list[dict[str, Any]] = []

    def _comm(message: str) -> dict[str, Any]:
        return {
            "verb": "emit_communication",
            "params": {"message": message, "patient": patient_ref},
        }

    def _evt(at: datetime, event: str, effects: list[dict[str, Any]]) -> dict[str, Any]:
        return {"at": at.isoformat(), "event": event, "effects": effects}

    events.append(
        _evt(
            start_dt - timedelta(minutes=30),
            f"{event_prefix}_checkin_{appt_ref}",
            [
                {
                    "verb": "set_appointment_status",
                    "params": {"ref": appt_ref, "status": "arrived"},
                },
                _comm(f"{patient_name} checked in for {proc_name}"),
            ],
        )
    )
    events.append(
        _evt(
            start_dt,
            f"{event_prefix}_wheels_in_{appt_ref}",
            [
                {
                    "verb": "update_resource",
                    "params": {"ref": encounter_ref, "status": "in-progress"},
                },
                _comm(f"{patient_name} wheels in to {or_name} for {proc_name}"),
            ],
        )
    )
    incision_dt = start_dt + timedelta(minutes=10)
    events.append(
        _evt(
            incision_dt,
            f"{event_prefix}_incision_{appt_ref}",
            [
                {
                    "verb": "update_resource",
                    "params": {"ref": procedure_ref, "status": "in-progress"},
                },
                _comm(f"Incision — {proc_name} underway for {patient_name}"),
            ],
        )
    )
    closure_dt = max(end_dt - timedelta(minutes=10), incision_dt + timedelta(minutes=5))
    events.append(
        _evt(
            closure_dt,
            f"{event_prefix}_closure_{appt_ref}",
            [
                {
                    "verb": "update_resource",
                    "params": {"ref": procedure_ref, "status": "completed"},
                },
                _comm(f"Closure complete — {proc_name} finished for {patient_name}"),
            ],
        )
    )
    events.append(
        _evt(
            end_dt + timedelta(minutes=5),
            f"{event_prefix}_wheels_out_{appt_ref}",
            [_comm(f"{patient_name} wheels out from {or_name} to PACU")],
        )
    )
    events.append(
        _evt(
            end_dt + timedelta(minutes=30),
            f"{event_prefix}_pacu_{appt_ref}",
            [
                {"verb": "update_resource", "params": {"ref": encounter_ref, "status": "finished"}},
                {
                    "verb": "set_appointment_status",
                    "params": {"ref": appt_ref, "status": "fulfilled"},
                },
                _comm(f"{patient_name} discharged from PACU — {proc_name} complete"),
            ],
        )
    )
    return events


def _check_or_overlap(
    backend: FHIRBackend,
    location_ref: str,
    start_dt: datetime,
    end_dt: datetime,
    *,
    exclude_id: str | None = None,
) -> str | None:
    """Return an error message if the OR has a conflicting appointment, else None."""
    if not location_ref:
        return None
    date_str = start_dt.strftime("%Y-%m-%d")
    next_day = (start_dt + timedelta(days=1)).strftime("%Y-%m-%d")
    try:
        appts = backend.search(
            "Appointment",
            [
                ("date", f"ge{date_str}"),
                ("date", f"lt{next_day}"),
                ("_count", "200"),
            ],
        )
    except Exception:
        logger.exception("OR overlap check failed for %s — allowing reschedule", location_ref)
        return None
    for appt in appts:
        if appt.get("status") in ("cancelled", "noshow"):
            continue
        if exclude_id and appt.get("id") == exclude_id:
            continue
        has_location = any(
            p.get("actor", {}).get("reference") == location_ref for p in appt.get("participant", [])
        )
        if not has_location:
            continue
        a_start = appt.get("start", "")
        a_end = appt.get("end", "")
        if not a_start or not a_end:
            continue
        a_start_dt = datetime.fromisoformat(str(a_start).replace("Z", "+00:00"))
        a_end_dt = datetime.fromisoformat(str(a_end).replace("Z", "+00:00"))
        if a_start_dt < end_dt and a_end_dt > start_dt:
            patient = ""
            for p in appt.get("participant", []):
                ref = p.get("actor", {}).get("reference", "")
                if ref.startswith("Patient/"):
                    patient = p.get("actor", {}).get("display", "")
            svc = appt.get("serviceType", [{}])[0].get("text", "")
            loc_name = location_ref
            for p in appt.get("participant", []):
                ref = p.get("actor", {}).get("reference", "")
                if ref.startswith("Location/"):
                    loc_name = p.get("actor", {}).get("display", ref)
            return (
                f"{loc_name} occupied "
                f"{a_start_dt.strftime('%H:%M')}–{a_end_dt.strftime('%H:%M')}"
                f" by {patient}'s {svc} (Appointment/{appt.get('id')})"
            )
    return None


def _find_flags_for_patient(
    backend: FHIRBackend,
    context: EffectContext,
    patient_ref: str | None,
) -> list[EffectSpec]:
    """Find active flags for a patient and return CLEAR_FLAG effects.

    When a patient_ref is available, searches FHIR for flags scoped to
    that patient. When patient_ref is None (no patient on the appointment),
    falls back to clearing all flags in label_refs as a last resort.
    """
    effects: list[EffectSpec] = []
    if patient_ref:
        all_flags = backend.search("Flag", {"subject": patient_ref})
        for flag in all_flags:
            flag_id = flag.get("id")
            if flag_id:
                effects.append(
                    EffectSpec(
                        verb=EffectVerb.CLEAR_FLAG,
                        params={"ref": f"Flag/{flag_id}"},
                    )
                )
        return effects
    for label, ref in context.label_refs.items():
        if label.startswith("flag_") and ref.startswith("Flag/"):
            effects.append(
                EffectSpec(
                    verb=EffectVerb.CLEAR_FLAG,
                    params={"ref": ref},
                )
            )
    return effects


def _find_patient_ref(appt: dict[str, Any]) -> str | None:
    for p in appt.get("participant", []):
        ref: str = p.get("actor", {}).get("reference", "")
        if ref.startswith("Patient/"):
            return ref
    return None


def _replace_unavailable_participant(
    participants: list[dict[str, Any]],
    new_ref: str,
    new_display: str,
) -> str | None:
    """Replace a nursing/tech participant (not surgeon or anesthesia)."""
    for p in participants:
        actor: dict[str, str] = p.get("actor", {})
        ref = actor.get("reference", "")
        if not (ref.startswith("PractitionerRole/") or ref.startswith("Practitioner/")):
            continue
        is_surgeon = any(
            coding.get("code") in ("PPRF", "SPRF")
            for t in p.get("type", [])
            for coding in t.get("coding", [])
        )
        if is_surgeon:
            continue
        old_display: str = actor.get("display", "")
        p["actor"] = {"reference": new_ref, "display": new_display}
        p["status"] = "accepted"
        return old_display
    return None
