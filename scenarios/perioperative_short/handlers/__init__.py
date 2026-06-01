# SPDX-License-Identifier: Apache-2.0
"""Perioperative-short scenario command handlers.

Adapted from the knee_replacement handler — uses @tka_device instead of
@device, and does not transition to completed (the timeline continues
with the surgical lifecycle events gated by flag_inactive condition).
"""

from __future__ import annotations

from datetime import UTC, timedelta
from typing import Any

from wardsim_contracts.scenario import EffectSpec, EffectVerb
from wardsim_sim.effects import EffectContext, FHIRBackend, apply_effects

STERILIZATION_HOURS = 6.5


def handle_assign_alternate_rep(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Handle the assign_alternate_rep command for the TKA case.

    Validates sterilization deadline, clears the instruments-unavailable
    flag, and marks the TKA device available.  Does NOT transition run
    state — the timeline continues with surgical lifecycle events gated
    on ``flag_inactive:instruments-unavailable``.
    """
    surgery_start = context.params.get("sim_anchor")
    if surgery_start is None:
        return {"status": "rejected", "reason": "Missing sim_anchor parameter"}

    surgery_dt = _parse_datetime("2026-06-10T07:30:00+00:00")
    sterilization_deadline = surgery_dt - timedelta(hours=STERILIZATION_HOURS)
    now = context.sim_time

    if now >= sterilization_deadline:
        return {
            "status": "rejected",
            "reason": (
                f"Cannot meet sterilization deadline: "
                f"~{STERILIZATION_HOURS}h required before surgery, "
                f"but only {_hours_until(now, surgery_dt):.1f}h remain."
            ),
        }

    flag_ref = context.label_refs.get(
        "flag_instruments-unavailable",
        body.get("flag_ref", "Flag/unknown"),
    )

    effects = [
        EffectSpec(
            verb=EffectVerb.CLEAR_FLAG,
            params={"ref": flag_ref},
        ),
        EffectSpec(
            verb=EffectVerb.MARK_DEVICE_AVAILABLE,
            params={"ref": "@tka_device"},
        ),
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": (
                    "Alternate vendor rep confirmed. Instrument/implant set "
                    "en route — will arrive in time for SPD sterilization "
                    "before Paula Green's TKA."
                ),
                "subject": "@appointment_case_23",
            },
        ),
    ]

    results = apply_effects(backend, effects, context)
    hours_remaining = _hours_until(now, surgery_dt)
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
        "hours_before_deadline": round(hours_remaining, 1),
    }


def _parse_datetime(value: Any) -> Any:
    if isinstance(value, str):
        from datetime import datetime

        value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value).replace(tzinfo=UTC)
    return value


def _hours_until(now: Any, target: Any) -> float:
    delta = target - now
    return delta.total_seconds() / 3600
