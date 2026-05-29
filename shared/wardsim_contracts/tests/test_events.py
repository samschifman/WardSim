# SPDX-License-Identifier: Apache-2.0
"""Tests for the event envelope (ARCHITECTURE §8/§17)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from wardsim_contracts import CausedBy, CausedByKind, Event, EventType


def test_flag_cleared_example_round_trips() -> None:
    # The exact example from ARCHITECTURE §17.
    raw = {
        "id": "evt_01HQ",
        "type": "flag.cleared",
        "simTime": "2026-06-01T18:00:00Z",
        "wallTime": "2026-05-29T14:32:10Z",
        "payload": {"flag": "Flag/77", "subject": "Appointment/123"},
        "causedBy": {"kind": "command", "commandId": "cmd_01HQ"},
    }
    event = Event.model_validate(raw)
    assert event.type is EventType.FLAG_CLEARED
    assert event.caused_by is not None
    assert event.caused_by.kind is CausedByKind.COMMAND
    assert event.caused_by.command_id == "cmd_01HQ"

    dumped = event.model_dump(by_alias=True, mode="json", exclude_none=True)
    assert dumped["type"] == "flag.cleared"
    assert dumped["causedBy"]["commandId"] == "cmd_01HQ"
    assert dumped["payload"]["subject"] == "Appointment/123"


def test_timeline_caused_by_requires_event_name() -> None:
    ok = CausedBy(kind=CausedByKind.TIMELINE, event="vendor_rep_delayed")
    assert ok.event == "vendor_rep_delayed"
    with pytest.raises(ValidationError):
        CausedBy(kind=CausedByKind.TIMELINE)


def test_command_caused_by_requires_command_id() -> None:
    with pytest.raises(ValidationError):
        CausedBy(kind=CausedByKind.COMMAND)


def test_caused_by_is_optional_for_lifecycle() -> None:
    event = Event.model_validate(
        {
            "id": "evt_1",
            "type": "sim.started",
            "simTime": "2026-06-01T00:00:00Z",
            "wallTime": "2026-05-29T00:00:00Z",
        }
    )
    assert event.type is EventType.SIM_STARTED
    assert event.caused_by is None


def test_unknown_event_type_rejected() -> None:
    with pytest.raises(ValidationError):
        Event.model_validate(
            {
                "id": "x",
                "type": "not.a.real.event",
                "simTime": "2026-06-01T00:00:00Z",
                "wallTime": "2026-05-29T00:00:00Z",
            }
        )


def test_expected_event_types_exist() -> None:
    values = {e.value for e in EventType}
    for expected in (
        "sim.started",
        "sim.reset",
        "appointment.cancelled",
        "instruments.unsterilized",
        "metrics.updated",
        "command.rejected",
        "flag.cleared",
    ):
        assert expected in values
