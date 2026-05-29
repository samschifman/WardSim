# SPDX-License-Identifier: Apache-2.0
"""Integration tests for the SimEngine against real PostgreSQL.

Requires a running compose stack (``make compose-up``). The ``wardsim``
database must exist on the Postgres instance (created by the init script).
"""

from __future__ import annotations

import os
import time

import pytest
from wardsim_contracts.events import EventType
from wardsim_sim.engine import SimEngine

from wardsim_contracts import RunState

WARDSIM_DB_URL = os.environ.get(
    "WARDSIM_DB_URL",
    "postgresql+psycopg://admin:admin@localhost:5432/wardsim",
)


@pytest.fixture
def engine() -> SimEngine:
    eng = SimEngine(db_url=WARDSIM_DB_URL, factor=10000.0)
    yield eng
    if eng.state not in (RunState.IDLE, RunState.COMPLETED, RunState.STOPPED):
        try:
            eng.stop()
        except Exception:
            pass
    eng.close()


@pytest.mark.integration
class TestEngineIntegration:
    def test_full_lifecycle(self, engine: SimEngine) -> None:
        assert engine.state is RunState.IDLE
        run_id = engine.start(rng_seed=42)
        assert engine.state is RunState.RUNNING
        assert run_id is not None

        engine.pause()
        assert engine.state is RunState.PAUSED

        engine.resume()
        assert engine.state is RunState.RUNNING

        engine.pause()
        engine.complete()
        assert engine.state is RunState.COMPLETED

    def test_factor_change_mid_run(self, engine: SimEngine) -> None:
        engine.start(factor=100.0)
        assert engine.clock is not None
        assert engine.clock.factor == 100.0

        engine.set_factor(500.0)
        assert engine.clock.factor == 500.0
        engine.stop()

    def test_step_by_step(self, engine: SimEngine) -> None:
        engine.start()
        engine.pause()

        assert engine.clock is not None
        results: list[float] = []
        engine.clock.schedule(10.0, lambda: results.append(engine.clock.now))  # type: ignore[union-attr]
        engine.clock.schedule(20.0, lambda: results.append(engine.clock.now))  # type: ignore[union-attr]

        engine.step()
        assert results == [10.0]

        engine.step()
        assert results == [10.0, 20.0]
        engine.stop()

    def test_emit_event(self, engine: SimEngine) -> None:
        engine.start()
        event = engine.emit_event(EventType.FLAG_RAISED, {"flag": "test"})
        assert event.type is EventType.FLAG_RAISED
        assert event.id.startswith("evt_")
        engine.stop()

    def test_crash_recovery(self) -> None:
        engine1 = SimEngine(db_url=WARDSIM_DB_URL, factor=10000.0)
        run_id = engine1.start(rng_seed=42)
        engine1.pause()
        sim_time = engine1.sim_time

        engine1.clock.schedule(100.0, lambda: None)  # type: ignore[union-attr]
        engine1.close()

        engine2 = SimEngine(db_url=WARDSIM_DB_URL, factor=10000.0)
        assert engine2.recover()
        assert engine2.run_id == run_id
        assert engine2.state is RunState.PAUSED
        assert engine2.sim_time == sim_time

        engine2.resume()
        assert engine2.state is RunState.RUNNING
        time.sleep(0.05)
        engine2.stop()
        engine2.close()

    def test_reset_clears_state(self, engine: SimEngine) -> None:
        engine.start()
        engine.pause()
        engine.reset()
        assert engine.state is RunState.IDLE
        assert engine.run_id is None
