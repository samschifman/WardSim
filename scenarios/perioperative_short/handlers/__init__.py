# SPDX-License-Identifier: Apache-2.0
"""Perioperative-short scenario command handlers.

Handles the nurse-sick-call disruption: when the circulating nurse calls
in sick, an agent can assign a replacement via the assign_staff command.
"""

from __future__ import annotations

from datetime import UTC
from typing import Any

from wardsim_contracts.scenario import EffectSpec, EffectVerb
from wardsim_sim.effects import EffectContext, FHIRBackend, apply_effects


def handle_assign_staff(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Handle the assign_staff command for the TKA case.

    Validates that sim time is before surgery, clears the
    nurse-unavailable flag, and emits a confirmation communication.
    """
    surgery_dt = _parse_datetime("2026-06-10T07:30:00+00:00")
    now = context.sim_time

    if now >= surgery_dt:
        return {
            "status": "rejected",
            "reason": "Surgery time has already passed.",
        }

    flag_ref = context.label_refs.get(
        "flag_nurse-unavailable",
        body.get("flag_ref", "Flag/unknown"),
    )

    practitioner_role_id = body.get("practitionerRoleId", "unknown")

    effects = [
        EffectSpec(
            verb=EffectVerb.CLEAR_FLAG,
            params={"ref": flag_ref},
        ),
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": (
                    f"Replacement nurse assigned for Paula Green's TKA. "
                    f"PractitionerRole/{practitioner_role_id} will cover as "
                    f"circulating nurse in OR Suite 2 for Marcus Brown."
                ),
                "subject": "@appointment_case_23",
            },
        ),
    ]

    results = apply_effects(backend, effects, context)
    hours_remaining = (surgery_dt - now).total_seconds() / 3600
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
        "hours_before_surgery": round(hours_remaining, 1),
    }


def _parse_datetime(value: Any) -> Any:
    if isinstance(value, str):
        from datetime import datetime

        value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value).replace(tzinfo=UTC)
    return value
