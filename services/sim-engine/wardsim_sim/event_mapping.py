# SPDX-License-Identifier: Apache-2.0
"""Map effect verbs to domain event types.

When the ScenarioRunner applies an effect, it needs to emit a corresponding
domain event. This module provides the mapping from ``EffectVerb`` values to
``EventType`` values, with contextual logic where the mapping depends on
effect parameters (e.g. appointment status → cancelled vs updated).
"""

from __future__ import annotations

from typing import Any

from wardsim_contracts.events import EventType
from wardsim_contracts.scenario import EffectVerb


def effect_to_event_type(
    verb: str, params: dict[str, Any]
) -> EventType | None:
    """Return the ``EventType`` corresponding to an effect verb, or ``None``.

    Returns ``None`` for verbs that are control signals (``transition_run_state``)
    or too generic to map to a single event type (``create_resource``,
    ``update_resource``).
    """
    if verb == EffectVerb.EMIT_COMMUNICATION:
        return EventType.COMMUNICATION_RECEIVED
    if verb == EffectVerb.RAISE_FLAG:
        return EventType.FLAG_RAISED
    if verb == EffectVerb.CLEAR_FLAG:
        return EventType.FLAG_CLEARED
    if verb == EffectVerb.OPEN_TASK:
        return EventType.TASK_CREATED
    if verb == EffectVerb.CLOSE_TASK:
        return EventType.TASK_CLOSED
    if verb == EffectVerb.MARK_DEVICE_UNAVAILABLE:
        return EventType.DEVICE_UNAVAILABLE
    if verb == EffectVerb.MARK_DEVICE_AVAILABLE:
        return EventType.DEVICE_AVAILABLE
    if verb == EffectVerb.SET_APPOINTMENT_STATUS:
        if params.get("status") == "cancelled":
            # A cancel that is one half of a reschedule is semantically a
            # reschedule, not a disruption — emitting appointment.cancelled
            # here makes the system's own resolution echo back to consumers
            # as a new emergency.
            if params.get("reason") == "rescheduled":
                return EventType.APPOINTMENT_RESCHEDULED
            return EventType.APPOINTMENT_CANCELLED
        return EventType.APPOINTMENT_UPDATED
    if verb == EffectVerb.CREATE_RESOURCE:
        rt = params.get("resourceType", "")
        if rt == "Appointment":
            return EventType.APPOINTMENT_CREATED
        return None
    if verb == EffectVerb.UPDATE_RESOURCE:
        ref = params.get("ref", "")
        if isinstance(ref, str):
            if ref.startswith("Encounter/"):
                return EventType.ENCOUNTER_UPDATED
            if ref.startswith("Appointment/"):
                return EventType.APPOINTMENT_UPDATED
        return None
    return None
