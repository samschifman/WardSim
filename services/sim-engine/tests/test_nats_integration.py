# SPDX-License-Identifier: Apache-2.0
"""NATS integration tests — knee scenario driven over the message bus.

Requires a running NATS server. Start one via:
    podman compose -f deploy/compose/compose.yaml up -d nats

Run with:
    NATS_URL=nats://localhost:4222 uv run pytest -m nats -v
"""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.commands import CommandAccepted
from wardsim_contracts.events import EventType
from wardsim_contracts.metrics import CaseStatus
from wardsim_sim.effects import DryRunFHIRBackend
from wardsim_sim.engine import SimEngine
from wardsim_sim.nats_adapter import (
    SUBJECT_CMD_PREFIX,
    SUBJECT_EVENT_PREFIX,
    make_event_publisher,
    start_command_subscriber,
)
from wardsim_sim.nats_bridge import NatsBridge
from wardsim_sim.scenario_runner import ScenarioRunner

from wardsim_contracts import RunState

NATS_URL = os.environ.get("NATS_URL", "nats://localhost:4222")
SCENARIOS_DIR = Path(__file__).resolve().parents[2] / ".." / "scenarios"

_FACTOR = 10_000_000.0
_CMD_FACTOR = 200_000.0
_PUMP = 86400.0
_HEARTBEAT = 172800.0


def _wait_for_state(
    engine: SimEngine, state: RunState, timeout: float = 15.0
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if engine.state is state:
            return
        time.sleep(0.01)
    raise TimeoutError(
        f"Engine did not reach {state} within {timeout}s "
        f"(current: {engine.state})"
    )


class _EventCollector:
    """Collects events received over NATS."""

    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def handler(
        self, subject: str, data: bytes, reply: str | None
    ) -> bytes | None:
        parsed = json.loads(data)
        with self._lock:
            self.events.append(parsed)
        return None

    def event_types(self) -> list[str]:
        with self._lock:
            return [e["type"] for e in self.events]

    def wait_for_type(
        self, event_type: str, timeout: float = 15.0
    ) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                for e in self.events:
                    if e["type"] == event_type:
                        return e
            time.sleep(0.01)
        raise TimeoutError(
            f"Event {event_type!r} not received within {timeout}s"
        )


@pytest.mark.nats
class TestNatsKneeScenarioCancellation:
    """No commands — vendor rep delayed → case cancelled over NATS."""

    def test_events_published_to_nats(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()

        collector = _EventCollector()
        bridge.subscribe(f"{SUBJECT_EVENT_PREFIX}>", collector.handler)
        time.sleep(0.1)

        engine = SimEngine(
            db_url="sqlite:///:memory:",
            factor=_FACTOR,
            on_event=make_event_publisher(bridge),
        )
        backend = DryRunFHIRBackend()
        runner = ScenarioRunner(
            engine=engine, backend=backend, scenarios_dir=SCENARIOS_DIR
        )
        runner.load_and_start(
            "knee_replacement",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)
        time.sleep(0.5)

        types = collector.event_types()
        assert EventType.FLAG_RAISED.value in types
        assert EventType.DEVICE_UNAVAILABLE.value in types
        assert EventType.APPOINTMENT_CANCELLED.value in types
        assert EventType.METRICS_UPDATED.value in types

        engine.close()
        bridge.close()

    def test_metrics_show_cancelled(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()

        engine = SimEngine(
            db_url="sqlite:///:memory:",
            factor=_FACTOR,
            on_event=make_event_publisher(bridge),
        )
        backend = DryRunFHIRBackend()
        runner = ScenarioRunner(
            engine=engine, backend=backend, scenarios_dir=SCENARIOS_DIR
        )
        runner.load_and_start(
            "knee_replacement",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        snap = runner.metrics.snapshot
        assert snap.case_status == CaseStatus.CANCELLED
        assert snap.cancellations == 1
        assert snap.first_case_on_time is False

        engine.close()
        bridge.close()


@pytest.mark.nats
class TestNatsKneeScenarioSaved:
    """Inject assign_alternate_rep via NATS request — case saved."""

    def test_command_via_nats_saves_case(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()

        collector = _EventCollector()
        bridge.subscribe(f"{SUBJECT_EVENT_PREFIX}>", collector.handler)
        time.sleep(0.1)

        engine = SimEngine(
            db_url="sqlite:///:memory:",
            factor=_CMD_FACTOR,
            on_event=make_event_publisher(bridge),
        )
        backend = DryRunFHIRBackend()
        runner = ScenarioRunner(
            engine=engine, backend=backend, scenarios_dir=SCENARIOS_DIR
        )
        start_command_subscriber(bridge, runner)

        runner.load_and_start(
            "knee_replacement",
            factor=_CMD_FACTOR,
            pump_interval=1.0,
            heartbeat_interval=_HEARTBEAT,
        )

        collector.wait_for_type(EventType.FLAG_RAISED.value)

        body = json.dumps({
            "appointmentId": "Resource/appointment",
            "practitionerId": "Resource/vendor_rep",
        }).encode()
        reply_data = bridge.request(
            f"{SUBJECT_CMD_PREFIX}assign_alternate_rep", body
        )
        reply = json.loads(reply_data)

        assert reply["status"] == "accepted"
        assert "commandId" in reply

        _wait_for_state(engine, RunState.COMPLETED)
        time.sleep(0.5)

        types = collector.event_types()
        assert EventType.FLAG_CLEARED.value in types
        assert EventType.COMMAND_APPLIED.value in types

        snap = runner.metrics.snapshot
        assert snap.case_status == CaseStatus.SAVED
        assert snap.cancellations == 0
        assert snap.first_case_on_time is True

        engine.close()
        bridge.close()


@pytest.mark.nats
class TestNatsRequestReply:
    """Verify the request/reply pattern for commands."""

    def test_request_returns_command_id(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()

        engine = SimEngine(
            db_url="sqlite:///:memory:",
            factor=_CMD_FACTOR,
            on_event=make_event_publisher(bridge),
        )
        backend = DryRunFHIRBackend()
        runner = ScenarioRunner(
            engine=engine, backend=backend, scenarios_dir=SCENARIOS_DIR
        )
        start_command_subscriber(bridge, runner)

        runner.load_and_start(
            "knee_replacement",
            factor=_CMD_FACTOR,
            pump_interval=1.0,
            heartbeat_interval=_HEARTBEAT,
        )

        body = json.dumps({
            "appointmentId": "Resource/appointment",
            "practitionerId": "Resource/vendor_rep",
        }).encode()
        reply_data = bridge.request(
            f"{SUBJECT_CMD_PREFIX}assign_alternate_rep", body
        )
        reply = json.loads(reply_data)

        assert reply["status"] == "accepted"
        cmd_id = reply["commandId"]
        assert cmd_id.startswith("cmd_")

        accepted = CommandAccepted.model_validate(reply)
        assert accepted.command_id == cmd_id

        _wait_for_state(engine, RunState.COMPLETED)
        engine.close()
        bridge.close()
