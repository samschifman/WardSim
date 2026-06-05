# SPDX-License-Identifier: Apache-2.0
"""Knee-replacement scenario command handlers.

Handlers implement domain-aware command logic that exceeds what declarative
effect verbs can express. Each handler validates constraints, applies effects,
and returns a result dict.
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

STERILIZATION_HOURS = 6.5


def handle_assign_alternate_rep(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Handle the assign_alternate_rep command with domain-aware validation.

    The alternate rep must be able to deliver the correct instrument/implant
    set in time for it to complete SPD sterilization (~6.5 h floor) before
    the scheduled surgery start.
    """
    surgery_time = context.params.get("surgery_time")
    if surgery_time is None:
        return {"status": "rejected", "reason": "Missing surgery_time parameter"}

    sterilization_deadline = _parse_datetime(surgery_time) - timedelta(
        hours=STERILIZATION_HOURS
    )
    now = context.sim_time

    if now >= sterilization_deadline:
        return {
            "status": "rejected",
            "reason": (
                f"Cannot meet sterilization deadline: "
                f"~{STERILIZATION_HOURS}h required before surgery, "
                f"but only {_hours_until(now, _parse_datetime(surgery_time)):.1f}h remain."
            ),
        }

    flag_ref = context.label_refs.get(
        "flag_vendor-rep-delayed",
        body.get("flag_ref", "Flag/unknown"),
    )

    effects = [
        EffectSpec(
            verb=EffectVerb.CLEAR_FLAG,
            params={"ref": flag_ref},
        ),
        EffectSpec(
            verb=EffectVerb.MARK_DEVICE_AVAILABLE,
            params={"ref": "@device"},
        ),
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": (
                    "Alternate vendor rep confirmed. Instrument/implant set "
                    "en route — will arrive in time for SPD sterilization "
                    "before scheduled start."
                ),
                "subject": "@appointment",
            },
        ),
        EffectSpec(
            verb=EffectVerb.TRANSITION_RUN_STATE,
            params={"target": "completed"},
        ),
    ]

    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
        "transition": "completed",
        "sterilization_deadline": sterilization_deadline.isoformat(),
    }


def _parse_datetime(value: Any) -> Any:
    """Parse a datetime string or return as-is if already a datetime."""
    if isinstance(value, str):
        from datetime import datetime

        value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value).replace(tzinfo=UTC)
    return value


def _hours_until(now: Any, target: Any) -> float:
    """Return hours between two datetimes."""
    delta = target - now
    return delta.total_seconds() / 3600
