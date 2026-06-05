# SPDX-License-Identifier: Apache-2.0
"""Perioperative-short scenario command handlers.

Handles the nurse-sick-call disruption: when the circulating nurse calls
in sick, an agent can assign a replacement via the assign_staff command.
"""

from __future__ import annotations

import functools
import logging
import traceback
from datetime import UTC
from typing import Any

from wardsim_contracts.scenario import EffectSpec, EffectVerb
from wardsim_sim.effects import EffectContext, FHIRBackend, apply_effects

logger = logging.getLogger(__name__)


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

SICK_NURSE_KEY = "brown"


def handle_assign_staff(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Handle the assign_staff command for the TKA case.

    Validates timing, reads the appointment to replace the sick nurse
    in the participant list, clears the nurse-unavailable flag, and
    emits a confirmation.
    """
    surgery_dt = _parse_datetime("2026-06-10T07:30:00+00:00")
    now = context.sim_time

    if now >= surgery_dt:
        return {
            "status": "rejected",
            "reason": "Surgery time has already passed.",
        }

    practitioner_role_id = body.get("practitionerRoleId")
    if not practitioner_role_id:
        return {
            "status": "rejected",
            "reason": "practitionerRoleId is required.",
        }

    appt_ref = context.label_refs.get("appointment_case_23")
    if not appt_ref:
        return {
            "status": "rejected",
            "reason": "Cannot resolve appointment for case 23.",
        }

    _, appt_id = appt_ref.split("/", 1)
    appt = backend.read("Appointment", appt_id)

    new_role_ref = f"PractitionerRole/{practitioner_role_id}"
    try:
        new_role = backend.read("PractitionerRole", practitioner_role_id)
    except Exception:
        return {
            "status": "rejected",
            "reason": (
                f"PractitionerRole/{practitioner_role_id} not found. "
                f"Pass the numeric FHIR ID, not the practitioner name. "
                f"Use list_available_staff or GET /fhir/Practitioner?name=Kim "
                f"to find the correct ID."
            ),
        }
    new_display = new_role.get("practitioner", {}).get("display", new_role_ref)

    participants = appt.get("participant", [])
    updated = False
    for p in participants:
        actor = p.get("actor", {})
        ref = actor.get("reference", "")
        display = actor.get("display", "")
        if SICK_NURSE_KEY in display.lower() or SICK_NURSE_KEY in ref.lower():
            p["actor"] = {"reference": new_role_ref, "display": new_display}
            p["status"] = "accepted"
            updated = True
            break

    if not updated:
        participants.append({
            "actor": {"reference": new_role_ref, "display": new_display},
            "required": "required",
            "status": "accepted",
        })

    backend.update("Appointment", appt_id, {"participant": participants})

    flag_ref = context.label_refs.get(
        "flag_nurse-unavailable",
        body.get("flag_ref", "Flag/unknown"),
    )

    effects = [
        EffectSpec(
            verb=EffectVerb.CLEAR_FLAG,
            params={"ref": flag_ref},
        ),
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": (
                    f"Replacement nurse {new_display} assigned for Leonard "
                    f"Young's TKA in OR Suite 2, replacing Marcus Brown."
                ),
                "subject": appt_ref,
            },
        ),
    ]

    results = apply_effects(backend, effects, context)
    hours_remaining = (surgery_dt - now).total_seconds() / 3600
    return {
        "status": "applied",
        "effects_applied": len(results) + 1,
        "effect_results": results,
        "replacement_nurse": new_display,
        "hours_before_surgery": round(hours_remaining, 1),
    }


def handle_send_communication(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Handle send_communication using the body's payload and recipient."""
    message = body.get("payload", "")
    if not message:
        return {"status": "rejected", "reason": "payload is required."}

    recipient_ref = body.get("recipientRef")

    params: dict[str, Any] = {"message": message}
    if recipient_ref:
        params["recipient"] = recipient_ref

    effects = [
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params=params,
        ),
    ]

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
