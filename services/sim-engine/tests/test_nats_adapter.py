# SPDX-License-Identifier: Apache-2.0
"""Tests for the NATS adapter — event publishing and command subscription.

Uses mocked bridge and runner so no NATS server is needed.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock

from wardsim_contracts.events import CausedBy, CausedByKind, Event, EventType
from wardsim_sim.nats_adapter import (
    SUBJECT_CMD_PREFIX,
    SUBJECT_EVENT_PREFIX,
    make_event_publisher,
    start_command_subscriber,
)


def _make_event(
    event_type: EventType = EventType.FLAG_RAISED, **kwargs: Any
) -> Event:
    return Event(
        id="evt_test123",
        type=event_type,
        sim_time=datetime(2026, 6, 1, 12, 0, tzinfo=UTC),
        wall_time=datetime(2026, 5, 29, 14, 0, tzinfo=UTC),
        payload=kwargs.get("payload", {"flag": "Flag/1"}),
        caused_by=CausedBy(kind=CausedByKind.TIMELINE, event="test_event"),
    )


class TestEventPublisher:
    def test_formats_subject_from_event_type(self) -> None:
        bridge = MagicMock()
        publisher = make_event_publisher(bridge)

        event = _make_event(EventType.FLAG_RAISED)
        publisher(event)

        bridge.publish.assert_called_once()
        subject = bridge.publish.call_args[0][0]
        assert subject == f"{SUBJECT_EVENT_PREFIX}flag.raised"

    def test_payload_is_camel_case_json(self) -> None:
        bridge = MagicMock()
        publisher = make_event_publisher(bridge)

        event = _make_event(EventType.COMMAND_APPLIED)
        publisher(event)

        data = bridge.publish.call_args[0][1]
        parsed = json.loads(data)
        assert "simTime" in parsed
        assert "wallTime" in parsed
        assert "causedBy" in parsed

    def test_multiple_events_publish_independently(self) -> None:
        bridge = MagicMock()
        publisher = make_event_publisher(bridge)

        publisher(_make_event(EventType.FLAG_RAISED))
        publisher(_make_event(EventType.FLAG_CLEARED))

        assert bridge.publish.call_count == 2
        subjects = [call[0][0] for call in bridge.publish.call_args_list]
        assert f"{SUBJECT_EVENT_PREFIX}flag.raised" in subjects
        assert f"{SUBJECT_EVENT_PREFIX}flag.cleared" in subjects


class TestCommandSubscriber:
    def test_subscribes_to_cmd_wildcard(self) -> None:
        bridge = MagicMock()
        runner = MagicMock()

        start_command_subscriber(bridge, runner)

        bridge.subscribe.assert_called_once()
        subject = bridge.subscribe.call_args[0][0]
        assert subject == f"{SUBJECT_CMD_PREFIX}*"

    def test_injects_parsed_command(self) -> None:
        bridge = MagicMock()
        runner = MagicMock()
        runner.inject_command.return_value = "cmd_test_123"

        start_command_subscriber(bridge, runner)
        handler = bridge.subscribe.call_args[0][1]

        body = {"appointmentId": "Appointment/1", "practitionerId": "Practitioner/2"}
        result = handler(
            f"{SUBJECT_CMD_PREFIX}assign_alternate_rep",
            json.dumps(body).encode(),
            "reply.subject",
        )

        runner.inject_command.assert_called_once_with("assign_alternate_rep", body)
        assert result is not None
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_test_123"
        assert parsed["status"] == "accepted"

    def test_reply_contains_command_accepted(self) -> None:
        bridge = MagicMock()
        runner = MagicMock()
        runner.inject_command.return_value = "cmd_abc"

        start_command_subscriber(bridge, runner)
        handler = bridge.subscribe.call_args[0][1]

        result = handler(
            f"{SUBJECT_CMD_PREFIX}cancel_appointment",
            json.dumps({"appointmentId": "A/1", "reason": "test"}).encode(),
            "reply.sub",
        )

        assert result is not None
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_abc"
        assert parsed["status"] == "accepted"

    def test_invalid_json_returns_rejection(self) -> None:
        bridge = MagicMock()
        runner = MagicMock()

        start_command_subscriber(bridge, runner)
        handler = bridge.subscribe.call_args[0][1]

        result = handler(
            f"{SUBJECT_CMD_PREFIX}assign_alternate_rep",
            b"not-json{{{",
            "reply.sub",
        )

        runner.inject_command.assert_not_called()
        assert result is not None
        parsed = json.loads(result)
        assert parsed["status"] == "rejected"
        assert "Invalid JSON" in parsed["reason"]

    def test_invalid_subject_returns_rejection(self) -> None:
        bridge = MagicMock()
        runner = MagicMock()

        start_command_subscriber(bridge, runner)
        handler = bridge.subscribe.call_args[0][1]

        result = handler("bad.subject", b"{}", "reply.sub")

        runner.inject_command.assert_not_called()
        assert result is not None
        parsed = json.loads(result)
        assert parsed["status"] == "rejected"


class TestOnEventCallback:
    def test_engine_calls_on_event(self) -> None:
        from wardsim_sim.engine import SimEngine

        events: list[Event] = []
        engine = SimEngine(
            db_url="sqlite:///:memory:",
            on_event=events.append,
        )
        engine.start()

        engine.emit_event(EventType.FLAG_RAISED, {"flag": "Flag/1"})

        non_lifecycle = [e for e in events if e.type == EventType.FLAG_RAISED]
        assert len(non_lifecycle) == 1
        assert non_lifecycle[0].payload == {"flag": "Flag/1"}
        engine.close()

    def test_engine_without_callback_still_works(self) -> None:
        from wardsim_sim.engine import SimEngine

        engine = SimEngine(db_url="sqlite:///:memory:")
        engine.start()

        event = engine.emit_event(EventType.FLAG_RAISED, {"flag": "Flag/1"})
        assert event.type == EventType.FLAG_RAISED
        engine.close()
