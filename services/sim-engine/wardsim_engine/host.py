# SPDX-License-Identifier: Apache-2.0
"""The engine host: one run at a time, its lifecycle, and its clock.

The lifecycle is the one in ``wardsim_contracts.run_state`` — ``IDLE → SEEDING → RUNNING ⇄
PAUSED → COMPLETED | STOPPED``, with ``reset`` back to ``IDLE``. "The clock is holding" is **not**
a run state: it is a condition inside ``RUNNING``, read from the clock.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from wardsim_contracts.run_state import RunState, can_reset, can_transition
from wardsim_kernel.clock import Wall

from wardsim_kernel import ClockEvent, ClockSettings, KernelClock


class LifecycleError(Exception):
    """An operation that the run's current state does not allow."""


@dataclass(frozen=True)
class RunSettings:
    """What a run is created with. The full run manifest replaces this in phase H8."""

    #: Simulated seconds the run lasts; ``None`` runs until stopped.
    length_seconds: float | None = None
    #: The calendar moment that simulated second zero stands for.
    start: datetime = datetime(2027, 3, 1, tzinfo=UTC)
    clock: ClockSettings = ClockSettings()


#: Told when a timer fires: ``(topic, requester, sim_seconds, sim_datetime)``.
TimerSink = Callable[[str, str, float, datetime], None]


class EngineHost:
    """Owns the current run. Safe to call from any thread."""

    def __init__(self, *, wall_factory: Callable[[], Wall] | None = None) -> None:
        self._lock = threading.RLock()
        self._wall_factory = wall_factory
        self._state = RunState.IDLE
        self._run_id: str | None = None
        self._settings = RunSettings()
        self._clock: KernelClock | None = None
        self._clock_listeners: list[Callable[[ClockEvent], None]] = []
        self._timer_sinks: list[TimerSink] = []

    # ------------------------------------------------------------------ reading

    @property
    def state(self) -> RunState:
        return self._state

    @property
    def run_id(self) -> str | None:
        return self._run_id

    @property
    def clock(self) -> KernelClock | None:
        return self._clock

    def sim_datetime(self, sim_seconds: float | None = None) -> datetime:
        """The calendar moment a simulated time stands for (now, if not given)."""
        seconds = (self._clock.now if self._clock else 0.0) if sim_seconds is None else sim_seconds
        return self._settings.start + timedelta(seconds=seconds)

    def read_clock(self) -> dict[str, Any]:
        with self._lock:
            clock = self._clock
            reading = clock.read() if clock else None
            return {
                "runId": self._run_id,
                "runState": self._state.value,
                "simSeconds": reading.sim_time if reading else 0.0,
                "simTime": self.sim_datetime(reading.sim_time if reading else 0.0).isoformat(),
                "clockState": reading.state.value if reading else "idle",
                "holding": reading.holding if reading else False,
                "inFlight": reading.in_flight if reading else 0,
            }

    # ------------------------------------------------------------- registration

    def add_clock_listener(self, listener: Callable[[ClockEvent], None]) -> None:
        """Be told of everything every run's clock does."""
        self._clock_listeners.append(listener)

    def add_timer_sink(self, sink: TimerSink) -> None:
        self._timer_sinks.append(sink)

    # ---------------------------------------------------------------- lifecycle

    def create_run(self, settings: RunSettings | None = None) -> str:
        """Create a run and its clock. ``IDLE → SEEDING``."""
        with self._lock:
            self._move(RunState.SEEDING)
            self._settings = settings or RunSettings()
            self._run_id = f"run-{datetime.now(UTC):%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
            wall = self._wall_factory() if self._wall_factory else None
            clock = KernelClock(self._settings.clock, wall=wall)
            for listener in self._clock_listeners:
                clock.add_listener(listener)
            clock.add_listener(self._on_clock_event)
            clock.add_timer_listener(self._on_timer)
            if self._settings.length_seconds is not None:
                clock.set_horizon(self._settings.length_seconds)
            self._clock = clock
            return self._run_id

    def start(self) -> str:
        """Start the run, creating a default one first if none exists. ``SEEDING → RUNNING``."""
        with self._lock:
            if self._state is RunState.IDLE:
                self.create_run()
            self._move(RunState.RUNNING)
            assert self._clock is not None and self._run_id is not None
            self._clock.start()
            return self._run_id

    def pause(self) -> None:
        with self._lock:
            self._move(RunState.PAUSED)
            assert self._clock is not None
            self._clock.pause()

    def resume(self) -> None:
        with self._lock:
            if self._state is not RunState.PAUSED:
                raise LifecycleError(f"cannot resume a run that is {self._state.value}")
            self._move(RunState.RUNNING)
            assert self._clock is not None
            self._clock.resume()

    def stop(self) -> None:
        with self._lock:
            self._move(RunState.STOPPED)
            clock = self._clock
        if clock is not None:
            clock.stop()

    def reset(self) -> None:
        """Drop the run and return to ``IDLE``. Allowed from any state but ``IDLE``."""
        with self._lock:
            if not can_reset(self._state):
                raise LifecycleError("nothing to reset")
            clock, self._clock = self._clock, None
            self._state = RunState.IDLE
            self._run_id = None
        if clock is not None:
            clock.stop()

    def set_quiet_speed(self, speed: float | None) -> None:
        """Change the pace between events; ``None`` or zero is "jump"."""
        with self._lock:
            clock = self._require_clock()
            quiet = speed if speed and speed > 0 else None
            clock.settings = ClockSettings(
                tail_seconds=clock.settings.tail_seconds,
                max_hold_seconds=clock.settings.max_hold_seconds,
                default_lease_ttl_seconds=clock.settings.default_lease_ttl_seconds,
                tail_after_publish=clock.settings.tail_after_publish,
                quiet_speed=quiet,
            )

    # ---------------------------------------------------- work in flight, timers

    def start_work(self, work_id: str, ttl: float | None = None) -> None:
        self._require_clock().start_work(work_id, ttl)

    def finish_work(self, work_id: str) -> bool:
        return self._require_clock().finish_work(work_id)

    def set_timer(self, at: float | datetime, topic: str, requester: str) -> dict[str, Any]:
        """Publish an event on ``topic`` when simulated time reaches ``at``."""
        clock = self._require_clock()
        if isinstance(at, datetime):
            at = (at - self._settings.start).total_seconds()
        timer_id = clock.wake_at(at, topic, requester)
        fires_at = max(at, clock.now)
        return {
            "timerId": timer_id,
            "firesAtSeconds": fires_at,
            "firesAt": self.sim_datetime(fires_at).isoformat(),
        }

    # ---------------------------------------------------------------- internals

    def _require_clock(self) -> KernelClock:
        clock = self._clock
        if clock is None or self._state in (RunState.IDLE, RunState.COMPLETED, RunState.STOPPED):
            raise LifecycleError(f"there is no active run (state {self._state.value})")
        return clock

    def _move(self, target: RunState) -> None:
        if not can_transition(self._state, target):
            raise LifecycleError(f"cannot go from {self._state.value} to {target.value}")
        self._state = target

    def _on_clock_event(self, event: ClockEvent) -> None:
        if event.kind == "horizon_reached":
            with self._lock:
                if can_transition(self._state, RunState.COMPLETED):
                    self._state = RunState.COMPLETED

    def _on_timer(self, topic: str, requester: str, sim_seconds: float) -> bool:
        when = self.sim_datetime(sim_seconds)
        for sink in self._timer_sinks:
            sink(topic, requester, sim_seconds, when)
        return bool(self._timer_sinks)


def wall_now() -> float:
    """Wall-clock seconds since the epoch; separate so tests can replace it."""
    return time.time()
