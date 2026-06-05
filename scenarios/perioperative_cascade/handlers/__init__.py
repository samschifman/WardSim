# SPDX-License-Identifier: Apache-2.0
"""Cascade scenario command handlers.

Flexible handlers that work for any case in the scenario — not hardcoded
to a single appointment. Determine the affected case from the appointment
ID and clear the correct flag.
"""

from __future__ import annotations

import functools
import logging
import traceback
from datetime import UTC, timedelta
from typing import Any

from wardsim_contracts.scenario import EffectSpec, EffectVerb
from wardsim_sim.effects import EffectContext, FHIRBackend, apply_effects

logger = logging.getLogger(__name__)

STERILIZATION_HOURS = 6.5


def _safe_handler(fn: Any) -> Any:
    """Wrap a handler so exceptions become rejection responses."""

    @functools.wraps(fn)
    def wrapper(
        backend: FHIRBackend, context: EffectContext, body: dict[str, Any]
    ) -> dict[str, Any]:
        try:
            return fn(backend, context, body)
        except Exception as exc:
            logger.exception("Handler %s failed", fn.__name__)
            return {
                "status": "rejected",
                "reason": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(),
            }

    return wrapper

FLAG_MAP: dict[str, str] = {
    "or_2": "nurse-unavailable-or2",
    "or_3": "nurse-unavailable-or3",
    "or_4": "vendor-rep-delayed-or4",
}

SICK_NURSES = {"brown", "garcia"}


def _find_or_from_appointment(
    backend: FHIRBackend, appt_id: str
) -> str | None:
    """Determine which OR an appointment is in by checking participants."""
    appt = backend.read("Appointment", appt_id)
    for p in appt.get("participant", []):
        ref = p.get("actor", {}).get("reference", "")
        display = p.get("actor", {}).get("display", "")
        if ref.startswith("Location/") and "OR Suite" in display:
            suite_num = display[-1]
            return f"or_{suite_num}"
    return None


def handle_assign_staff(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Assign a replacement staff member to any case in the scenario."""
    practitioner_role_id = body.get("practitionerRoleId")
    if not practitioner_role_id:
        return {"status": "rejected", "reason": "practitionerRoleId is required."}

    appointment_id = body.get("appointmentId")
    if not appointment_id:
        return {"status": "rejected", "reason": "appointmentId is required."}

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
    for p in participants:
        actor = p.get("actor", {})
        display = actor.get("display", "").lower()
        if any(nurse in display for nurse in SICK_NURSES):
            p["actor"] = {"reference": new_role_ref, "display": new_display}
            p["status"] = "accepted"
            break

    backend.update("Appointment", appointment_id, {"participant": participants})

    or_key = _find_or_from_appointment(backend, appointment_id)
    flag_code = FLAG_MAP.get(or_key or "", "")
    flag_ref = context.label_refs.get(f"flag_{flag_code}", "Flag/unknown")

    effects = [
        EffectSpec(verb=EffectVerb.CLEAR_FLAG, params={"ref": flag_ref}),
        EffectSpec(verb=EffectVerb.EMIT_COMMUNICATION, params={
            "message": f"Replacement nurse {new_display} assigned, replacing sick nurse.",
            "subject": f"Appointment/{appointment_id}",
        }),
    ]
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results) + 1,
        "effect_results": results,
        "replacement": new_display,
        "or_suite": or_key,
    }


def handle_assign_alternate_rep(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Assign an alternate vendor rep for OR 4."""
    surgery_dt = _parse_datetime("2026-06-10T07:30:00+00:00")
    sterilization_deadline = surgery_dt - timedelta(hours=STERILIZATION_HOURS)
    now = context.sim_time

    if now >= sterilization_deadline:
        return {
            "status": "rejected",
            "reason": (
                f"Cannot meet sterilization deadline: "
                f"~{STERILIZATION_HOURS}h required, "
                f"but only {(surgery_dt - now).total_seconds() / 3600:.1f}h remain."
            ),
        }

    flag_ref = context.label_refs.get("flag_vendor-rep-delayed-or4", "Flag/unknown")

    effects = [
        EffectSpec(verb=EffectVerb.CLEAR_FLAG, params={"ref": flag_ref}),
        EffectSpec(verb=EffectVerb.MARK_DEVICE_AVAILABLE, params={"ref": "@hip_device"}),
        EffectSpec(verb=EffectVerb.EMIT_COMMUNICATION, params={
            "message": "Alternate vendor rep confirmed. Hip implant set en route.",
            "subject": "@appointment_case_6",
        }),
    ]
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
    """Book the emergency case into a freed OR slot."""
    effects = [
        EffectSpec(verb=EffectVerb.SET_APPOINTMENT_STATUS, params={
            "ref": "@appointment_case_13", "status": "booked",
        }),
        EffectSpec(verb=EffectVerb.EMIT_COMMUNICATION, params={
            "message": (
                "Emergency appendectomy for Carlos Rivera booked. "
                "Surgical team assembling."
            ),
            "subject": "@appointment_case_13",
        }),
    ]
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
    }


def handle_cancel_appointment(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Cancel any appointment by ID."""
    appointment_id = body.get("appointmentId", "")
    reason = body.get("reason", "Cancelled by agent")

    for i in range(14):
        label = f"appointment_case_{i}"
        ref = context.label_refs.get(label, "")
        if ref == f"Appointment/{appointment_id}":
            effects = [
                EffectSpec(verb=EffectVerb.SET_APPOINTMENT_STATUS, params={
                    "ref": f"@{label}", "status": "cancelled",
                }),
                EffectSpec(verb=EffectVerb.EMIT_COMMUNICATION, params={
                    "message": f"Appointment cancelled: {reason}",
                    "subject": f"@{label}",
                }),
            ]
            results = apply_effects(backend, effects, context)
            return {
                "status": "applied",
                "effects_applied": len(results),
                "effect_results": results,
            }

    return {"status": "rejected", "reason": f"Appointment/{appointment_id} not found in scenario"}


def handle_reschedule_appointment(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Cancel an appointment for rescheduling."""
    body["reason"] = body.get("reason", "Rescheduled by agent")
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


def _parse_datetime(value: Any) -> Any:
    if isinstance(value, str):
        from datetime import datetime

        value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value).replace(tzinfo=UTC)
    return value
