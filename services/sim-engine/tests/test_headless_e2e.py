# SPDX-License-Identifier: Apache-2.0
"""End-to-end headless scenario tests — Phase 5 acceptance criteria.

Runs the knee_replacement scenario fully headless with DryRunFHIRBackend.
Verifies both outcomes (cancelled, saved) and reproducibility.
"""

from __future__ import annotations

import time
from pathlib import Path

from wardsim_contracts.events import EventType
from wardsim_contracts.metrics import CaseStatus
from wardsim_sim.effects import DryRunFHIRBackend
from wardsim_sim.engine import SimEngine
from wardsim_sim.persistence import EventRow
from wardsim_sim.scenario_runner import ScenarioRunner

from wardsim_contracts import RunState

SCENARIOS_DIR = Path(__file__).resolve().parents[2] / ".." / "scenarios"

_FACTOR = 10_000_000.0
_CMD_FACTOR = 200_000.0
_PUMP = 86400.0
_HEARTBEAT = 172800.0


def _make_runner() -> tuple[ScenarioRunner, SimEngine, DryRunFHIRBackend]:
    engine = SimEngine(db_url="sqlite:///:memory:", factor=_FACTOR)
    backend = DryRunFHIRBackend()
    runner = ScenarioRunner(
        engine=engine, backend=backend, scenarios_dir=SCENARIOS_DIR
    )
    return runner, engine, backend


def _wait_for_state(
    engine: SimEngine, state: RunState, timeout: float = 10.0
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


def _collect_event_types(engine: SimEngine) -> list[str]:
    from sqlalchemy import select

    stmt = (
        select(EventRow)
        .where(EventRow.run_id == engine.run_id)
        .order_by(EventRow.seq)
    )
    rows = list(engine._session.execute(stmt).scalars())  # noqa: SLF001
    return [r.type for r in rows]


class TestNoCommandCancellation:
    """No commands injected — vendor rep delayed → T-0 cancels the case."""

    def test_timeline_fires_vendor_rep_delayed(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        assert "vendor_rep_delayed" in runner.events_fired
        engine.close()

    def test_effects_recorded(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        create_ops = [op for op in backend.operations if op.method == "CREATE"]
        resource_types = {op.resource_type for op in create_ops}
        assert "Communication" in resource_types
        assert "Flag" in resource_types
        assert "Task" in resource_types

        update_ops = [op for op in backend.operations if op.method == "UPDATE"]
        device_updates = [op for op in update_ops if op.resource_type == "Resource"]
        assert len(device_updates) >= 1
        engine.close()

    def test_domain_events_emitted(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        event_types = _collect_event_types(engine)
        assert EventType.FLAG_RAISED.value in event_types
        assert EventType.TASK_CREATED.value in event_types
        assert EventType.COMMUNICATION_RECEIVED.value in event_types
        assert EventType.DEVICE_UNAVAILABLE.value in event_types
        assert EventType.APPOINTMENT_CANCELLED.value in event_types
        engine.close()

    def test_metrics_show_cancelled(self) -> None:
        runner, engine, backend = _make_runner()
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

    def test_all_timeline_events_fire(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        assert "pre_op_clearance_completed" in runner.events_fired
        assert "surgical_team_confirmed" in runner.events_fired
        assert "vendor_rep_delayed" in runner.events_fired
        assert "scheduled_surgery_start" in runner.events_fired
        engine.close()

    def test_metrics_updated_events_emitted(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        _wait_for_state(engine, RunState.COMPLETED)

        event_types = _collect_event_types(engine)
        assert EventType.METRICS_UPDATED.value in event_types
        engine.close()


class TestAssignAlternateRepSaves:
    """Inject assign_alternate_rep before deadline — case is saved."""

    def test_case_saved(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_CMD_FACTOR,
            pump_interval=1.0,
            heartbeat_interval=_HEARTBEAT,
        )

        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if "vendor_rep_delayed" in runner.events_fired:
                break
            time.sleep(0.005)

        runner.inject_command(
            "assign_alternate_rep",
            {
                "appointmentId": "Resource/appointment",
                "practitionerId": "Resource/vendor_rep",
                "flag_ref": "Flag/dry-2",
            },
        )

        _wait_for_state(engine, RunState.COMPLETED)

        snap = runner.metrics.snapshot
        assert snap.case_status == CaseStatus.SAVED
        assert snap.cancellations == 0
        assert snap.first_case_on_time is True
        engine.close()

    def test_flag_cleared_event_emitted(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_CMD_FACTOR,
            pump_interval=1.0,
            heartbeat_interval=_HEARTBEAT,
        )

        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if "vendor_rep_delayed" in runner.events_fired:
                break
            time.sleep(0.005)

        runner.inject_command(
            "assign_alternate_rep",
            {
                "appointmentId": "Resource/appointment",
                "practitionerId": "Resource/vendor_rep",
                "flag_ref": "Flag/dry-2",
            },
        )

        _wait_for_state(engine, RunState.COMPLETED)

        event_types = _collect_event_types(engine)
        assert EventType.FLAG_CLEARED.value in event_types
        assert EventType.COMMAND_APPLIED.value in event_types
        engine.close()

    def test_t0_not_fired_when_resolved(self) -> None:
        runner, engine, backend = _make_runner()
        runner.load_and_start(
            "knee_replacement",
            factor=_CMD_FACTOR,
            pump_interval=1.0,
            heartbeat_interval=_HEARTBEAT,
        )

        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if "vendor_rep_delayed" in runner.events_fired:
                break
            time.sleep(0.005)

        runner.inject_command(
            "assign_alternate_rep",
            {
                "appointmentId": "Resource/appointment",
                "practitionerId": "Resource/vendor_rep",
                "flag_ref": "Flag/dry-2",
            },
        )

        _wait_for_state(engine, RunState.COMPLETED)

        assert "scheduled_surgery_start" not in runner.events_fired
        engine.close()


class TestReproducibility:
    """Same seed → same event sequence."""

    def test_reproducible_from_seed(self) -> None:
        results: list[list[str]] = []

        for _ in range(2):
            runner, engine, backend = _make_runner()
            runner.load_and_start(
                "knee_replacement",
                factor=_FACTOR,
                rng_seed=42,
                pump_interval=_PUMP,
                heartbeat_interval=_HEARTBEAT,
            )
            _wait_for_state(engine, RunState.COMPLETED)
            results.append(list(runner.events_fired))
            engine.close()

        assert results[0] == results[1]
