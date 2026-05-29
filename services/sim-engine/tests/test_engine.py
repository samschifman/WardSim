# SPDX-License-Identifier: Apache-2.0
"""Tests for the SimEngine orchestrator using SQLite in-memory."""

from __future__ import annotations

from pathlib import Path

import pytest
from wardsim_contracts.events import EventType
from wardsim_sim.engine import SimEngine
from wardsim_sim.state_machine import IllegalTransitionError

from wardsim_contracts import RunState


def _make_engine(db_path: str | None = None) -> SimEngine:
    if db_path is None:
        db_path = ":memory:"
    return SimEngine(db_url=f"sqlite:///{db_path}", factor=10000.0)


class TestLifecycle:
    def test_initial_state_is_idle(self) -> None:
        engine = _make_engine()
        assert engine.state is RunState.IDLE
        engine.close()

    def test_start_transitions_to_running(self) -> None:
        engine = _make_engine()
        run_id = engine.start()
        assert engine.state is RunState.RUNNING
        assert engine.run_id == run_id
        engine.stop()
        engine.close()

    def test_pause_and_resume(self) -> None:
        engine = _make_engine()
        engine.start()
        engine.pause()
        assert engine.state is RunState.PAUSED
        engine.resume()
        assert engine.state is RunState.RUNNING
        engine.stop()
        engine.close()

    def test_complete(self) -> None:
        engine = _make_engine()
        engine.start()
        engine.complete()
        assert engine.state is RunState.COMPLETED
        engine.close()

    def test_stop(self) -> None:
        engine = _make_engine()
        engine.start()
        engine.stop()
        assert engine.state is RunState.STOPPED
        engine.close()

    def test_reset_from_running(self) -> None:
        engine = _make_engine()
        engine.start()
        engine.pause()
        engine.reset()
        assert engine.state is RunState.IDLE
        assert engine.run_id is None
        engine.close()

    def test_full_lifecycle(self) -> None:
        engine = _make_engine()
        engine.start()
        engine.pause()
        engine.resume()
        engine.pause()
        engine.complete()
        assert engine.state is RunState.COMPLETED
        engine.close()


class TestInvalidTransitions:
    def test_cannot_pause_from_idle(self) -> None:
        engine = _make_engine()
        with pytest.raises(IllegalTransitionError):
            engine.pause()
        engine.close()

    def test_cannot_resume_from_idle(self) -> None:
        engine = _make_engine()
        with pytest.raises(IllegalTransitionError):
            engine.resume()
        engine.close()

    def test_step_requires_paused(self) -> None:
        engine = _make_engine()
        engine.start()
        with pytest.raises(IllegalTransitionError):
            engine.step()
        engine.stop()
        engine.close()


class TestFactorChange:
    def test_set_factor_mid_run(self) -> None:
        engine = _make_engine()
        engine.start()
        engine.set_factor(500.0)
        assert engine.clock is not None
        assert engine.clock.factor == 500.0
        engine.stop()
        engine.close()


class TestEmitEvent:
    def test_emit_event_returns_event(self) -> None:
        engine = _make_engine()
        engine.start()
        event = engine.emit_event(EventType.FLAG_RAISED, {"flag": "test"})
        assert event.type is EventType.FLAG_RAISED
        assert event.payload == {"flag": "test"}
        assert event.id.startswith("evt_")
        engine.stop()
        engine.close()

    def test_emit_without_run_raises(self) -> None:
        engine = _make_engine()
        with pytest.raises(RuntimeError, match="No active run"):
            engine.emit_event(EventType.FLAG_RAISED)
        engine.close()


class TestRecovery:
    def test_recover_running_state(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "test.db")
        engine1 = _make_engine(db_path)
        run_id = engine1.start(rng_seed=42)
        engine1.pause()
        sim_time = engine1.sim_time
        engine1.close()

        engine2 = _make_engine(db_path)
        assert engine2.recover()
        assert engine2.run_id == run_id
        assert engine2.state is RunState.PAUSED
        assert engine2.sim_time == sim_time
        engine2.close()

    def test_recover_no_prior_run(self) -> None:
        engine = _make_engine()
        assert not engine.recover()
        engine.close()

    def test_recover_completed_state(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "test.db")
        engine1 = _make_engine(db_path)
        engine1.start()
        engine1.complete()
        engine1.close()

        engine2 = _make_engine(db_path)
        assert engine2.recover()
        assert engine2.state is RunState.COMPLETED
        engine2.close()


class TestInitialTime:
    def test_start_with_initial_time(self) -> None:
        engine = _make_engine()
        engine.start(initial_time=1000.0)
        assert engine.clock is not None
        assert engine.clock.now == 1000.0
        engine.stop()
        engine.close()

    def test_start_default_initial_time_zero(self) -> None:
        engine = _make_engine()
        engine.start()
        assert engine.clock is not None
        assert engine.clock.now == 0.0
        engine.stop()
        engine.close()


class TestStep:
    def test_step_in_paused_state(self) -> None:
        engine = _make_engine()
        engine.start()
        engine.pause()

        assert engine.clock is not None
        results: list[float] = []
        engine.clock.schedule(10.0, lambda: results.append(engine.clock.now))  # type: ignore[union-attr]

        stepped = engine.step()
        assert stepped
        assert results == [10.0]
        engine.stop()
        engine.close()
