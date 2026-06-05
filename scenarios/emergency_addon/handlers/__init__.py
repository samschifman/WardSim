# SPDX-License-Identifier: Apache-2.0
"""Emergency add-on scenario command handlers.

Handles the swap_procedure_into_slot command with domain-aware validation:
the emergency case can only be placed into the OR slot if the surgical
deadline has not yet passed.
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


def handle_swap_into_slot(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Handle swap_procedure_into_slot with deadline validation.

    The emergency hip fixation must be placed into the OR slot before
    the surgical deadline. Per clinical guidelines (NICE CG124, Pincus
    et al.), delayed hip fracture surgery beyond the target window is
    associated with significantly increased mortality.
    """
    surgical_deadline = context.params.get("surgical_deadline")
    if surgical_deadline is None:
        return {"status": "rejected", "reason": "Missing surgical_deadline parameter"}

    deadline_dt = _parse_datetime(surgical_deadline)
    now = context.sim_time

    if now >= deadline_dt:
        hours_past = (now - deadline_dt).total_seconds() / 3600
        return {
            "status": "rejected",
            "reason": (
                f"Surgical deadline has passed: emergency ORIF needed by "
                f"{deadline_dt.isoformat()}, but current time is "
                f"{hours_past:.1f}h past deadline."
            ),
        }

    flag_ref = context.label_refs.get(
        "flag_or-conflict",
        body.get("flag_ref", "Flag/unknown"),
    )

    effects = [
        EffectSpec(
            verb=EffectVerb.SET_APPOINTMENT_STATUS,
            params={"ref": "@emergency_appointment", "status": "booked"},
        ),
        EffectSpec(
            verb=EffectVerb.CLEAR_FLAG,
            params={"ref": flag_ref},
        ),
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": (
                    "Emergency hip fixation for Carlos Mendez confirmed in "
                    "OR Suite 5. Trauma team assembling. OR reconfiguration "
                    "underway — C-arm and fracture table being positioned."
                ),
                "subject": "@emergency_appointment",
            },
        ),
    ]

    results = apply_effects(backend, effects, context)
    hours_remaining = (deadline_dt - now).total_seconds() / 3600
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
        "hours_before_deadline": round(hours_remaining, 1),
    }


def _parse_datetime(value: Any) -> Any:
    """Parse a datetime string or return as-is if already a datetime."""
    if isinstance(value, str):
        from datetime import datetime

        value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value).replace(tzinfo=UTC)
    return value
