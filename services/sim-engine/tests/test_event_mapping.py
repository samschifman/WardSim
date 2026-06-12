# SPDX-License-Identifier: Apache-2.0
"""Tests for effect-verb to domain-event mapping."""

from __future__ import annotations

import pytest
from wardsim_contracts.events import EventType
from wardsim_contracts.scenario import EffectVerb
from wardsim_sim.event_mapping import effect_to_event_type


@pytest.mark.parametrize(
    ("verb", "params", "expected"),
    [
        (EffectVerb.EMIT_COMMUNICATION, {}, EventType.COMMUNICATION_RECEIVED),
        (EffectVerb.RAISE_FLAG, {}, EventType.FLAG_RAISED),
        (EffectVerb.CLEAR_FLAG, {}, EventType.FLAG_CLEARED),
        (EffectVerb.OPEN_TASK, {}, EventType.TASK_CREATED),
        (EffectVerb.CLOSE_TASK, {}, EventType.TASK_CLOSED),
        (EffectVerb.MARK_DEVICE_UNAVAILABLE, {}, EventType.DEVICE_UNAVAILABLE),
        (EffectVerb.MARK_DEVICE_AVAILABLE, {}, EventType.DEVICE_AVAILABLE),
        (
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"status": "cancelled"},
            EventType.APPOINTMENT_CANCELLED,
        ),
        (
            # The cancel half of a reschedule is semantically a reschedule,
            # not a disruption.
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"status": "cancelled", "reason": "rescheduled"},
            EventType.APPOINTMENT_RESCHEDULED,
        ),
        (
            # A non-reschedule reason keeps the plain cancelled event.
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"status": "cancelled", "reason": "patient request"},
            EventType.APPOINTMENT_CANCELLED,
        ),
        (
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"status": "booked"},
            EventType.APPOINTMENT_UPDATED,
        ),
        (
            EffectVerb.CREATE_RESOURCE,
            {"resourceType": "Appointment"},
            EventType.APPOINTMENT_CREATED,
        ),
    ],
)
def test_verb_to_event_type(
    verb: str, params: dict[str, object], expected: EventType
) -> None:
    assert effect_to_event_type(verb, params) == expected


@pytest.mark.parametrize(
    "verb",
    [
        EffectVerb.TRANSITION_RUN_STATE,
        EffectVerb.CREATE_RESOURCE,
        EffectVerb.UPDATE_RESOURCE,
    ],
)
def test_control_and_generic_verbs_return_none(verb: str) -> None:
    assert effect_to_event_type(verb, {}) is None
