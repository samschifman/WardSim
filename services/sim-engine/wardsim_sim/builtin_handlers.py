# SPDX-License-Identifier: Apache-2.0
"""Built-in command handlers — generic implementations for common commands.

Scenarios reference these via ``builtin:handle_name`` in their branch
handler spec.  They work for any scenario without hardcoded labels or
case indices.  Scenarios only need custom handlers when the built-in
logic is insufficient (e.g., domain-specific deadline validation).
"""

from __future__ import annotations

from typing import Any

from wardsim_contracts.scenario import EffectSpec, EffectVerb

from .effects import EffectContext, FHIRBackend, apply_effects


def handle_assign_staff(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Replace a staff member on an appointment and clear any active flag.

    Reads the appointment, finds the participant matching any active flag's
    subject (the patient), replaces them with the new PractitionerRole,
    clears ALL active flags on that patient, and emits a confirmation.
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

    participants = appt.get("participant", [])
    replaced = _replace_unavailable_participant(
        participants, new_role_ref, new_display, context,
    )
    backend.update("Appointment", appointment_id, {"participant": participants})

    effects: list[EffectSpec] = []
    for flag_label, flag_ref in context.label_refs.items():
        if flag_label.startswith("flag_") and flag_ref.startswith("Flag/"):
            effects.append(EffectSpec(
                verb=EffectVerb.CLEAR_FLAG, params={"ref": flag_ref},
            ))

    effects.append(EffectSpec(
        verb=EffectVerb.EMIT_COMMUNICATION,
        params={
            "message": (
                f"Staff replacement confirmed: {new_display} assigned"
                f"{f', replacing {replaced}' if replaced else ''}."
            ),
            "subject": f"Appointment/{appointment_id}",
        },
    ))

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
    """Cancel an appointment by ID and clear any active flags on the patient."""
    appointment_id = body.get("appointmentId")
    if not appointment_id:
        return {"status": "rejected", "reason": "appointmentId is required."}

    reason = body.get("reason", "Cancelled by agent")

    backend.update("Appointment", appointment_id, {"status": "cancelled"})

    effects: list[EffectSpec] = []
    for flag_label, flag_ref in context.label_refs.items():
        if flag_label.startswith("flag_") and flag_ref.startswith("Flag/"):
            effects.append(EffectSpec(
                verb=EffectVerb.CLEAR_FLAG, params={"ref": flag_ref},
            ))

    effects.append(EffectSpec(
        verb=EffectVerb.EMIT_COMMUNICATION,
        params={
            "message": f"Appointment cancelled: {reason}",
            "subject": f"Appointment/{appointment_id}",
        },
    ))
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results) + 1,
        "effect_results": results,
    }


def handle_reschedule_appointment(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Cancel an appointment for rescheduling."""
    body.setdefault("reason", "Rescheduled by agent")
    return handle_cancel_appointment(backend, context, body)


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
    """Clear vendor-delay flag and mark device available."""
    effects: list[EffectSpec] = []

    for flag_label, flag_ref in context.label_refs.items():
        if flag_label.startswith("flag_vendor") and flag_ref.startswith("Flag/"):
            effects.append(EffectSpec(
                verb=EffectVerb.CLEAR_FLAG, params={"ref": flag_ref},
            ))

    for label, ref in context.label_refs.items():
        if "device" in label and ref.startswith("Device/"):
            effects.append(EffectSpec(
                verb=EffectVerb.MARK_DEVICE_AVAILABLE, params={"ref": ref},
            ))
            break

    effects.append(EffectSpec(
        verb=EffectVerb.EMIT_COMMUNICATION,
        params={
            "message": "Alternate vendor rep confirmed. Instruments en route.",
        },
    ))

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
    """Book an appointment into a slot."""
    appointment_id = body.get("appointmentId")
    if not appointment_id:
        return {"status": "rejected", "reason": "appointmentId is required."}

    backend.update("Appointment", appointment_id, {"status": "booked"})
    effects = [EffectSpec(
        verb=EffectVerb.EMIT_COMMUNICATION,
        params={
            "message": "Case booked into OR slot. Surgical team assembling.",
            "subject": f"Appointment/{appointment_id}",
        },
    )]
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results) + 1,
        "effect_results": results,
    }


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
    context: EffectContext,
) -> str | None:
    """Find a participant whose staff is flagged and replace them."""
    flagged_refs: set[str] = set()
    for label, ref in context.label_refs.items():
        if label.startswith("flag_"):
            flagged_refs.add(ref)

    for p in participants:
        actor: dict[str, str] = p.get("actor", {})
        ref = actor.get("reference", "")
        if ref.startswith("PractitionerRole/") or ref.startswith("Practitioner/"):
            old_display: str = actor.get("display", "")
            p["actor"] = {"reference": new_ref, "display": new_display}
            p["status"] = "accepted"
            return old_display
    return None
