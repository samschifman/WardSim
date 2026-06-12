# SPDX-License-Identifier: Apache-2.0
"""Tests for ScenarioRunner — orchestration, timeline, and command dispatch."""

from __future__ import annotations

import textwrap
import time
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.events import EventType
from wardsim_sim.effects import DryRunFHIRBackend
from wardsim_sim.engine import SimEngine
from wardsim_sim.scenario_runner import ScenarioRunner

from wardsim_contracts import RunState

_FAST_FACTOR = 100_000.0
_PUMP = 3600.0
_HEARTBEAT = 7200.0


@pytest.fixture()
def tmp_scenario(tmp_path: Path) -> Path:
    """Create a minimal synthetic scenario pack with short offsets."""
    pack_dir = tmp_path / "test_pack"
    pack_dir.mkdir()

    seed_dir = pack_dir / "seed"
    seed_dir.mkdir()

    handlers_dir = pack_dir / "handlers"
    handlers_dir.mkdir()

    manifest: dict[str, Any] = {
        "id": "test_pack",
        "name": "Test Pack",
        "description": "Synthetic test scenario",
        "parameters": [
            {
                "key": "anchor_time",
                "type": "datetime",
                "default": "2026-06-15T07:30:00Z",
                "description": "T-0 anchor",
            },
        ],
        "seed": {"loader": "test_pack.seed:build_seed"},
        "anchor": "anchor_time",
        "timeline": [
            {
                "at": "T-30m",
                "event": "event_a",
                "effects": [
                    {
                        "verb": "raise_flag",
                        "params": {
                            "subject": "@patient",
                            "code": "test-alert",
                            "text": "Test alert",
                        },
                    },
                ],
            },
            {
                "at": "T-0",
                "event": "event_b",
                "effects": [
                    {
                        "verb": "transition_run_state",
                        "params": {"target": "completed"},
                    },
                ],
            },
        ],
        "branches": [
            {
                "onCommand": "test_command",
                "effects": [
                    {
                        "verb": "clear_flag",
                        "params": {"ref": "Flag/1"},
                    },
                ],
            },
            {
                "onCommand": "reschedule_appointment",
                "handler": "builtin:handle_reschedule_appointment",
            },
        ],
    }

    (pack_dir / "scenario.yaml").write_text(
        "# SPDX-License-Identifier: Apache-2.0\n" + yaml.dump(manifest),
        encoding="utf-8",
    )

    seed_py = textwrap.dedent("""\
        # SPDX-License-Identifier: Apache-2.0
        from fhir.resources.R4B.bundle import Bundle
        def build_seed():
            labels = {"patient": "urn:uuid:fake-patient"}
            bundle = Bundle(type="transaction", entry=None)
            return bundle, labels
    """)
    (seed_dir / "__init__.py").write_text(seed_py, encoding="utf-8")

    (handlers_dir / "__init__.py").write_text(
        "# SPDX-License-Identifier: Apache-2.0\n", encoding="utf-8"
    )

    return tmp_path


def _make_runner(
    tmp_path: Path, scenarios_dir: Path
) -> tuple[ScenarioRunner, SimEngine, DryRunFHIRBackend]:
    db_url = f"sqlite:///{tmp_path / 'test.db'}"
    engine = SimEngine(db_url=db_url, factor=_FAST_FACTOR)
    backend = DryRunFHIRBackend()
    runner = ScenarioRunner(engine=engine, backend=backend, scenarios_dir=scenarios_dir)
    return runner, engine, backend


def _wait_for_state(
    engine: SimEngine, state: RunState, timeout: float = 5.0
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if engine.state is state:
            return
        time.sleep(0.01)
    raise TimeoutError(f"Engine did not reach {state} within {timeout}s (current: {engine.state})")


def _collect_events(engine: SimEngine) -> list[dict[str, object]]:
    # Read through the engine's thread-safe API rather than touching the shared
    # Session directly: the clock thread may still be persisting the final
    # events when the run reaches a terminal state, and concurrent raw Session
    # access races it (SQLAlchemy "session is in 'prepared' state").
    return engine.get_events(engine.run_id or "")


class TestTimelineExecution:
    def test_timeline_fires_in_order(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        assert "event_a" in runner.events_fired
        assert "event_b" in runner.events_fired
        assert runner.events_fired.index("event_a") < runner.events_fired.index("event_b")
        engine.close()

    def test_domain_events_emitted(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        events = _collect_events(engine)
        event_types = [e["type"] for e in events]
        assert EventType.FLAG_RAISED.value in event_types
        engine.close()

    def test_transition_signal_completes_run(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)
        assert engine.state is RunState.COMPLETED
        engine.close()

    def test_effects_applied_to_backend(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        create_ops = [op for op in backend.operations if op.method == "CREATE"]
        flag_ops = [op for op in create_ops if op.resource_type == "Flag"]
        assert len(flag_ops) >= 1
        engine.close()


class TestCommandDispatch:
    def test_command_via_branch_effects(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=0.5,
            heartbeat_interval=_HEARTBEAT,
        )

        time.sleep(0.01)
        runner.inject_command("test_command", {})

        _wait_for_state(engine, RunState.COMPLETED)

        events = _collect_events(engine)
        event_types = [e["type"] for e in events]
        assert EventType.COMMAND_ACCEPTED.value in event_types
        assert EventType.COMMAND_APPLIED.value in event_types
        assert EventType.FLAG_CLEARED.value in event_types
        engine.close()

    def test_unknown_command_rejected(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=0.5,
            heartbeat_interval=_HEARTBEAT,
        )

        time.sleep(0.01)
        runner.inject_command("nonexistent_command", {})

        _wait_for_state(engine, RunState.COMPLETED)

        events = _collect_events(engine)
        event_types = [e["type"] for e in events]
        assert EventType.COMMAND_REJECTED.value in event_types
        engine.close()


class TestLabelRefs:
    def test_dry_run_creates_synthetic_refs(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        assert runner.label_refs == {"patient": "Resource/patient"}
        _wait_for_state(engine, RunState.COMPLETED)
        engine.close()


class TestTerminalSkip:
    def test_terminal_state_skips_effects(self, tmp_scenario: Path) -> None:
        """Once the run is COMPLETED, later timeline callbacks are no-ops."""
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        event_a_count = runner.events_fired.count("event_a")
        event_b_count = runner.events_fired.count("event_b")
        assert event_a_count == 1
        assert event_b_count == 1
        engine.close()


class TestParseDatetime:
    def test_preserves_explicit_offset(self) -> None:
        from datetime import UTC, timedelta

        from wardsim_sim.scenario_runner import _parse_datetime

        dt = _parse_datetime("2026-06-12T07:30:00-04:00")
        assert dt.utcoffset() == timedelta(hours=-4)
        assert dt.astimezone(UTC).hour == 11

    def test_naive_assumed_utc(self) -> None:
        from datetime import UTC

        from wardsim_sim.scenario_runner import _parse_datetime

        dt = _parse_datetime("2026-06-12T07:30:00")
        assert dt.tzinfo is UTC

    def test_z_suffix_is_utc(self) -> None:
        from datetime import timedelta

        from wardsim_sim.scenario_runner import _parse_datetime

        dt = _parse_datetime("2026-06-12T07:30:00Z")
        assert dt.utcoffset() == timedelta(0)


class TestStartGuard:
    def test_start_while_active_rejected_before_seeding(
        self, tmp_scenario: Path
    ) -> None:
        """A second start must fail before wiping FHIR for the live run."""
        from unittest.mock import MagicMock

        from wardsim_sim.state_machine import IllegalTransitionError

        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        # Slow factor so the run stays RUNNING for the duration of the test.
        first_run_id = runner.load_and_start(
            "test_pack",
            factor=1.0,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )
        assert engine.state is RunState.RUNNING

        fhir_client = MagicMock()
        with pytest.raises(IllegalTransitionError):
            runner.load_and_start(
                "test_pack",
                fhir_client=fhir_client,
                factor=1.0,
                pump_interval=_PUMP,
                heartbeat_interval=_HEARTBEAT,
            )

        # No FHIR access (wipe/seed) happened, and the live run is untouched.
        assert fhir_client.mock_calls == []
        assert engine.run_id == first_run_id
        assert engine.state is RunState.RUNNING
        engine.close()


class TestRescheduleEventEcho:
    """End-to-end: a reschedule command must not emit appointment.cancelled."""

    def test_reschedule_emits_rescheduled_not_cancelled(
        self, tmp_scenario: Path
    ) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=0.5,
            heartbeat_interval=_HEARTBEAT,
        )

        time.sleep(0.01)
        runner.inject_command(
            "reschedule_appointment",
            {"appointmentId": "1", "newStart": "2026-06-16T09:00:00Z"},
        )

        _wait_for_state(engine, RunState.COMPLETED)

        events = _collect_events(engine)
        event_types = [e["type"] for e in events]
        assert EventType.COMMAND_APPLIED.value in event_types
        assert EventType.APPOINTMENT_RESCHEDULED.value in event_types
        assert EventType.APPOINTMENT_CANCELLED.value not in event_types

        rescheduled = next(
            e for e in events
            if e["type"] == EventType.APPOINTMENT_RESCHEDULED.value
        )
        payload = rescheduled["payload"]
        assert isinstance(payload, dict)
        assert payload["original"] == "Appointment/1"
        assert payload["reason"] == "rescheduled"
        assert str(payload["newAppointment"]).startswith("Appointment/")
        engine.close()


class TestWaitForResult:
    """Synchronous apply-time command outcomes for NATS request/reply."""

    def test_applied_command_returns_result(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=0.5,
            heartbeat_interval=_HEARTBEAT,
        )

        time.sleep(0.01)
        cmd_id = runner.inject_command("test_command", {})
        result = runner.wait_for_result(cmd_id, timeout=5.0)

        assert result is not None
        assert result["status"] == "applied"

        _wait_for_state(engine, RunState.COMPLETED)
        engine.close()

    def test_unknown_command_returns_rejection(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        runner.load_and_start(
            "test_pack",
            factor=_FAST_FACTOR,
            pump_interval=0.5,
            heartbeat_interval=_HEARTBEAT,
        )

        time.sleep(0.01)
        cmd_id = runner.inject_command("nonexistent_command", {})
        result = runner.wait_for_result(cmd_id, timeout=5.0)

        assert result is not None
        assert result["status"] == "rejected"
        assert "Unknown command" in result["reason"]

        _wait_for_state(engine, RunState.COMPLETED)
        engine.close()

    def test_unknown_command_id_returns_none(self, tmp_scenario: Path) -> None:
        runner, engine, backend = _make_runner(tmp_scenario, tmp_scenario)
        assert runner.wait_for_result("cmd_never_injected", timeout=0.1) is None
        engine.close()
