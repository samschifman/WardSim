# SPDX-License-Identifier: Apache-2.0
"""Command handler template for WardSim scenario packs.

Handlers implement domain-aware command logic that exceeds what declarative
effect verbs can express. Each handler validates constraints, applies effects,
and returns a result dict.

See scenarios/knee_replacement/handlers/__init__.py for the worked example.
"""

from __future__ import annotations

from datetime import UTC, timedelta
from typing import Any

from wardsim_contracts.scenario import EffectSpec, EffectVerb
from wardsim_sim.effects import EffectContext, FHIRBackend, apply_effects


def handle_<command_name>(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Handle the <command_name> command with domain-aware validation.

    Args:
        backend: FHIRBackend protocol (live or dry-run). Use for FHIR ops.
        context: EffectContext with:
            - context.label_refs: dict mapping @label names to "Type/id" strings
            - context.params: dict of scenario parameters (from scenario.yaml)
            - context.sim_time: current simulation datetime
            - context.run_id: current run ID
        body: command body from the agent (per ARCHITECTURE §8)

    Returns:
        dict with:
            - "status": "applied" | "rejected"
            - "reason": str (if rejected)
            - "effects_applied": int (if applied)
            - "effect_results": list (if applied)
    """
    # --- 1. Extract parameters and validate constraints ---
    # Example: check a domain-specific deadline
    #
    # param_value = context.params.get("<param_key>")
    # if param_value is None:
    #     return {"status": "rejected", "reason": "Missing <param_key> parameter"}
    #
    # deadline = _parse_datetime(param_value) - timedelta(hours=<constraint>)
    # if context.sim_time >= deadline:
    #     return {
    #         "status": "rejected",
    #         "reason": f"Past deadline: {deadline.isoformat()}",
    #     }

    # --- 2. Build effects to apply ---
    effects = [
        EffectSpec(
            verb=EffectVerb.CLEAR_FLAG,
            params={"ref": body.get("flag_ref", "Flag/unknown")},
        ),
        EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": "Resolution confirmed.",
                "subject": "@appointment",
            },
        ),
        EffectSpec(
            verb=EffectVerb.TRANSITION_RUN_STATE,
            params={"target": "completed"},
        ),
    ]

    # --- 3. Apply effects and return result ---
    results = apply_effects(backend, effects, context)
    return {
        "status": "applied",
        "effects_applied": len(results),
        "effect_results": results,
        "transition": "completed",
    }


def _parse_datetime(value: Any) -> Any:
    """Parse a datetime string or return as-is if already a datetime."""
    if isinstance(value, str):
        from datetime import datetime

        value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value).replace(tzinfo=UTC)
    return value
