# SPDX-License-Identifier: Apache-2.0
"""Simulation engine — orchestrates clock, state machine, and persistence.

Ties together the SimClock, RunStateMachine, and SQLAlchemy persistence to
provide a complete scenario-agnostic simulation lifecycle (ARCHITECTURE §7, §9).
Scenario logic is layered on top in Phase 4.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from wardsim_contracts.events import CausedBy, Event, EventType
from wardsim_fhir.tz import sim_timezone

from wardsim_contracts import RunState

from .clock import SimClock
from .persistence import (
    CommandRow,
    EventRow,
    RunRow,
    append_command,
    append_event,
    create_tables,
    load_latest_run,
    make_engine,
    make_session_factory,
    new_event_id,
    new_run_id,
    next_event_seq,
    query_events,
    save_run,
)
from .state_machine import RunStateMachine


class SimEngine:
    """Scenario-agnostic simulation engine with persistence and crash recovery."""

    def __init__(
        self,
        db_url: str,
        *,
        factor: float = 60.0,
        on_event: Callable[[Event], None] | None = None,
    ) -> None:
        self._db_engine = make_engine(db_url)
        create_tables(self._db_engine)
        self._session_factory = make_session_factory(self._db_engine)
        self._session = self._session_factory()
        self._db_lock = threading.RLock()
        self._factor = factor
        self._on_event = on_event

        self._clock: SimClock | None = None
        self._run_id: str | None = None
        self._state_machine = RunStateMachine(on_change=self._on_state_change)

    @property
    def state(self) -> RunState:
        return self._state_machine.current

    @property
    def run_id(self) -> str | None:
        return self._run_id

    @property
    def clock(self) -> SimClock | None:
        return self._clock

    @property
    def sim_time(self) -> float:
        if self._clock is None:
            return 0.0
        return self._clock.now

    def start(
        self,
        *,
        scenario_id: str | None = None,
        params: dict[str, Any] | None = None,
        rng_seed: int | None = None,
        factor: float | None = None,
        initial_time: float = 0.0,
    ) -> str:
        """Start a new simulation run. Returns the run ID."""
        if factor is not None:
            self._factor = factor

        self._run_id = new_run_id()
        self._clock = SimClock(
            factor=self._factor, rng_seed=rng_seed, initial_time=initial_time
        )

        self._state_machine.transition(RunState.SEEDING)

        run = RunRow(
            id=self._run_id,
            state=self._state_machine.current.value,
            scenario_id=scenario_id,
            scenario_params=params,
            sim_time=self._clock.now,
            speed_factor=self._factor,
            rng_seed=self._clock.rng_seed,
        )
        with self._db_lock:
            save_run(self._session, run)

        self._state_machine.transition(RunState.RUNNING)
        self._clock.start()

        return self._run_id

    def pause(self) -> None:
        self._state_machine.transition(RunState.PAUSED)
        if self._clock:
            self._clock.pause()
        self._persist_run_state()

    def resume(self) -> None:
        self._state_machine.transition(RunState.RUNNING)
        if self._clock:
            self._clock.resume()
        self._persist_run_state()

    def step(self) -> bool:
        """Advance to the next event. Must be paused. Returns True if processed."""
        if self.state != RunState.PAUSED:
            from .state_machine import IllegalTransitionError

            raise IllegalTransitionError(self.state, RunState.PAUSED)
        if self._clock is None:
            return False
        result = self._clock.step()
        self._persist_run_state()
        return result

    def complete(self) -> None:
        self._state_machine.transition(RunState.COMPLETED)
        if self._clock:
            self._clock.stop()
        self._persist_run_state()

    def stop(self) -> None:
        self._state_machine.transition(RunState.STOPPED)
        if self._clock:
            self._clock.stop()
        self._persist_run_state()

    def reset(self) -> None:
        self._state_machine.reset()
        if self._clock:
            self._clock.stop()
        self._clock = None
        self._run_id = None
        self._persist_run_state()

    def set_factor(self, factor: float) -> None:
        self._factor = factor
        if self._clock:
            self._clock.set_factor(factor)
        self._persist_run_state()

    def emit_event(
        self,
        event_type: EventType,
        payload: dict[str, Any] | None = None,
        caused_by: CausedBy | None = None,
    ) -> Event:
        """Create, persist, and return a domain event."""
        if self._run_id is None:
            raise RuntimeError("No active run")

        now_wall = datetime.now(UTC)
        sim_time_val = self.sim_time

        event = Event(
            id=new_event_id(),
            type=event_type,
            sim_time=datetime.fromtimestamp(sim_time_val, tz=sim_timezone()),
            wall_time=now_wall,
            payload=payload or {},
            caused_by=caused_by,
        )

        with self._db_lock:
            seq = next_event_seq(self._session, self._run_id)
            row = EventRow(
                id=event.id,
                run_id=self._run_id,
                type=event_type.value,
                sim_time=sim_time_val,
                wall_time=now_wall,
                payload=payload or {},
                caused_by=caused_by.model_dump(mode="json", by_alias=True) if caused_by else None,
                seq=seq,
            )
            append_event(self._session, row)
        if self._on_event is not None:
            self._on_event(event)
        return event

    def save_command(self, cmd: CommandRow) -> None:
        """Persist a new command row. Thread-safe."""
        with self._db_lock:
            append_command(self._session, cmd)

    def update_command(self, cmd: CommandRow) -> None:
        """Update an existing command row. Thread-safe."""
        with self._db_lock:
            self._session.merge(cmd)
            self._session.commit()

    def get_events(
        self, run_id: str, since_seq: int = 0, limit: int = 5000
    ) -> list[dict[str, Any]]:
        """Query events for a run. Thread-safe."""
        with self._db_lock:
            return query_events(self._session, run_id, since_seq=since_seq, limit=limit)

    def recover(self) -> bool:
        """Attempt to recover from the last persisted run state.

        Returns True if a run was recovered, False if no prior run found.
        """
        with self._db_lock:
            run = load_latest_run(self._session)
        if run is None:
            return False

        restored_state = RunState(run.state)

        if restored_state in (RunState.COMPLETED, RunState.STOPPED, RunState.IDLE):
            self._state_machine = RunStateMachine(initial=restored_state)
            self._run_id = run.id
            return True

        self._run_id = run.id
        self._state_machine = RunStateMachine(
            initial=restored_state, on_change=self._on_state_change
        )

        self._clock = SimClock(
            factor=run.speed_factor,
            rng_seed=run.rng_seed,
            initial_time=run.sim_time,
        )

        if restored_state == RunState.RUNNING:
            self._clock.start()
        elif restored_state == RunState.PAUSED:
            self._clock.start()
            self._clock.pause()

        return True

    def close(self) -> None:
        # Stop the clock thread first (outside the lock) so it can finish any
        # in-flight, lock-held session work and exit before we tear the session
        # down. Acquiring the lock here would deadlock against that thread.
        if self._clock:
            self._clock.stop()
        # Closing the session/engine is itself shared-session access; serialize
        # it through the same lock so it cannot race a straggler (e.g. an
        # in-flight NATS query handler) still using the session on another thread.
        with self._db_lock:
            self._session.close()
            self._db_engine.dispose()

    def _on_state_change(self, old: RunState, new: RunState) -> None:
        if self._run_id is None:
            return
        event_map = {
            RunState.RUNNING: EventType.SIM_STARTED
            if old == RunState.SEEDING
            else EventType.SIM_RESUMED,
            RunState.PAUSED: EventType.SIM_PAUSED,
            RunState.COMPLETED: EventType.SIM_COMPLETED,
            RunState.STOPPED: EventType.SIM_COMPLETED,
            RunState.IDLE: EventType.SIM_RESET,
        }
        event_type = event_map.get(new)
        if event_type:
            self.emit_event(event_type, {"from": old.value, "to": new.value})

    def _persist_run_state(self) -> None:
        if self._run_id is None:
            return
        with self._db_lock:
            run = self._session.get(RunRow, self._run_id)
            if run is None:
                return
            run.state = self._state_machine.current.value
            run.sim_time = self.sim_time
            run.speed_factor = self._factor
            run.updated_at = datetime.now(UTC)
            save_run(self._session, run)
