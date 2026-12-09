# SPDX-License-Identifier: Apache-2.0
"""Tests for the NATS adapter — event publishing, command subscription,
control dispatching, and query handling.

Uses mocked bridge, runner, and engine so no NATS server is needed.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, PropertyMock, patch

from wardsim_contracts.events import CausedBy, CausedByKind, Event, EventType
from wardsim_contracts.metrics import CaseStatus, MetricsSnapshot
from wardsim_sim.nats_adapter import (
    SUBJECT_CMD_PREFIX,
    SUBJECT_CTRL_PREFIX,
    SUBJECT_EVENT_PREFIX,
    SUBJECT_QUERY_PREFIX,
    make_event_publisher,
    start_command_subscriber,
    start_control_subscriber,
    start_query_responder,
)

from wardsim_contracts import RunState


def _make_event(event_type: EventType = EventType.FLAG_RAISED, **kwargs: Any) -> Event:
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


def _make_mock_engine(state: RunState = RunState.IDLE) -> MagicMock:
    engine = MagicMock()
    type(engine).state = PropertyMock(return_value=state)
    type(engine).run_id = PropertyMock(return_value="run_123")
    type(engine).sim_time = PropertyMock(return_value=0.0)
    engine._factor = 60.0
    return engine


def _make_mock_runner() -> MagicMock:
    runner = MagicMock()
    runner.load_and_start.return_value = "run_new_123"
    runner.manifest = None
    runner.metrics.snapshot = MetricsSnapshot(
        case_status=CaseStatus.ON_TRACK,
        cancellations=0,
    )
    return runner


class TestControlSubscriber:
    def test_subscribes_to_ctrl_wildcard(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp/scenarios"))
        bridge.subscribe.assert_called_once()
        assert bridge.subscribe.call_args[0][0] == f"{SUBJECT_CTRL_PREFIX}*"

    def test_select_scenario(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        selection = start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        body = {"scenario": "my_scenario", "factor": 100.0, "rngSeed": 42}
        subj = f"{SUBJECT_CTRL_PREFIX}select_scenario"
        result = handler(subj, json.dumps(body).encode(), "reply")

        assert result is not None
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        assert selection.pack_id == "my_scenario"
        assert selection.factor == 100.0
        assert selection.rng_seed == 42

    def test_start_calls_load_and_start(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        selection = start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        selection.pack_id = "test_pack"
        selection.factor = 500.0
        result = handler(f"{SUBJECT_CTRL_PREFIX}start", b"{}", "reply")

        assert result is not None
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        assert parsed["runId"] == "run_new_123"
        runner.load_and_start.assert_called_once_with(
            "test_pack",
            overrides=None,
            factor=500.0,
            rng_seed=None,
        )

    def test_pause(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.RUNNING)
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}pause", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        engine.pause.assert_called_once()

    def test_resume(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.PAUSED)
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}resume", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        engine.resume.assert_called_once()

    def test_stop(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.RUNNING)
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}stop", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        engine.stop.assert_called_once()

    def test_step(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.PAUSED)
        engine.step.return_value = True
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}step", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        assert parsed["advanced"] is True

    def test_reset(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.COMPLETED)
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}reset", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        engine.reset.assert_called_once()

    def test_set_factor(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.RUNNING)
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        subj = f"{SUBJECT_CTRL_PREFIX}set_factor"
        result = handler(subj, json.dumps({"factor": 200.0}).encode(), "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        engine.set_factor.assert_called_once_with(200.0)

    def test_set_factor_missing_value(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}set_factor", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "error"

    def test_unknown_action_returns_error(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}unknown_action", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "error"

    def test_exception_returns_error(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        engine.pause.side_effect = RuntimeError("boom")
        runner = _make_mock_runner()
        start_control_subscriber(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_CTRL_PREFIX}pause", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "error"
        assert "boom" in parsed["reason"]


class TestQueryResponder:
    def test_subscribes_to_query_wildcard(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        bridge.subscribe.assert_called_once()
        assert bridge.subscribe.call_args[0][0] == f"{SUBJECT_QUERY_PREFIX}*"

    def test_query_state(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.RUNNING)
        runner = _make_mock_runner()
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_QUERY_PREFIX}state", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["state"] == "RUNNING"
        assert parsed["runId"] == "run_123"

    def test_query_clock(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine(RunState.RUNNING)
        type(engine).sim_time = PropertyMock(return_value=1000.0)
        engine._factor = 120.0
        runner = _make_mock_runner()
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_QUERY_PREFIX}clock", b"{}", "reply")
        parsed = json.loads(result)
        assert "simTime" in parsed
        assert parsed["factor"] == 120.0
        assert parsed["running"] is True

    def test_query_metrics(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        snapshot = MetricsSnapshot(case_status=CaseStatus.ON_TRACK, cancellations=0)
        runner.metrics.snapshot = snapshot
        result = handler(f"{SUBJECT_QUERY_PREFIX}metrics", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["caseStatus"] == "on_track"
        assert parsed["cancellations"] == 0

    def test_query_scenarios(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        packs = ["knee_replacement", "hip"]
        with patch("wardsim_sim.nats_adapter.discover_packs", return_value=packs):
            subj = f"{SUBJECT_QUERY_PREFIX}scenarios"
            result = handler(subj, b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["scenarios"] == ["knee_replacement", "hip"]

    def test_query_events_no_run(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        type(engine).run_id = PropertyMock(return_value=None)
        runner = _make_mock_runner()
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_QUERY_PREFIX}events", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["events"] == []

    def test_query_events_with_run(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        mock_events = [{"id": "evt_1", "type": "flag.raised", "seq": 0}]
        engine.get_events.return_value = mock_events
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        subj = f"{SUBJECT_QUERY_PREFIX}events"
        result = handler(subj, json.dumps({"since": 0}).encode(), "reply")
        parsed = json.loads(result)
        assert len(parsed["events"]) == 1
        assert parsed["events"][0]["id"] == "evt_1"

    def test_unknown_query_returns_error(self) -> None:
        bridge = MagicMock()
        engine = _make_mock_engine()
        runner = _make_mock_runner()
        start_query_responder(bridge, runner, engine, Path("/tmp"))
        handler = bridge.subscribe.call_args[0][1]

        result = handler(f"{SUBJECT_QUERY_PREFIX}unknown", b"{}", "reply")
        parsed = json.loads(result)
        assert parsed["status"] == "error"


class TestSyncCommandResults:
    """The command reply carries the apply-time outcome when available."""

    def _handler(self, runner: MagicMock) -> Any:
        bridge = MagicMock()
        start_command_subscriber(bridge, runner)
        return bridge.subscribe.call_args[0][1]

    def test_reply_carries_applied_result(self) -> None:
        from wardsim_contracts import RunState

        runner = MagicMock()
        runner.inject_command.return_value = "cmd_sync_1"
        runner.engine.state = RunState.RUNNING
        runner.wait_for_result.return_value = {
            "status": "applied",
            "new_appointment_id": "123",
        }

        handler = self._handler(runner)
        result = handler(
            f"{SUBJECT_CMD_PREFIX}reschedule_appointment",
            json.dumps({"appointmentId": "1"}).encode(),
            "reply.sub",
        )

        assert result is not None
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_sync_1"
        assert parsed["status"] == "applied"
        assert parsed["new_appointment_id"] == "123"

    def test_reply_carries_apply_time_rejection(self) -> None:
        from wardsim_contracts import RunState

        runner = MagicMock()
        runner.inject_command.return_value = "cmd_sync_2"
        runner.engine.state = RunState.RUNNING
        runner.wait_for_result.return_value = {
            "status": "rejected",
            "reason": "OR Suite 1 occupied 13:00-15:30",
        }

        handler = self._handler(runner)
        result = handler(
            f"{SUBJECT_CMD_PREFIX}reschedule_appointment",
            json.dumps({"appointmentId": "2"}).encode(),
            "reply.sub",
        )

        assert result is not None
        parsed = json.loads(result)
        assert parsed["status"] == "rejected"
        assert "occupied" in parsed["reason"]

    def test_timeout_falls_back_to_accepted(self) -> None:
        from wardsim_contracts import RunState

        runner = MagicMock()
        runner.inject_command.return_value = "cmd_sync_3"
        runner.engine.state = RunState.RUNNING
        runner.wait_for_result.return_value = None

        handler = self._handler(runner)
        result = handler(
            f"{SUBJECT_CMD_PREFIX}cancel_appointment",
            json.dumps({"appointmentId": "3", "reason": "x"}).encode(),
            "reply.sub",
        )

        assert result is not None
        parsed = json.loads(result)
        assert parsed["status"] == "accepted"

    def test_paused_sim_replies_accepted_without_waiting(self) -> None:
        from wardsim_contracts import RunState

        runner = MagicMock()
        runner.inject_command.return_value = "cmd_sync_4"
        runner.engine.state = RunState.PAUSED

        handler = self._handler(runner)
        result = handler(
            f"{SUBJECT_CMD_PREFIX}cancel_appointment",
            json.dumps({"appointmentId": "4", "reason": "x"}).encode(),
            "reply.sub",
        )

        runner.wait_for_result.assert_not_called()
        assert result is not None
        parsed = json.loads(result)
        assert parsed["status"] == "accepted"
