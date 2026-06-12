# SPDX-License-Identifier: Apache-2.0
"""SimPy-based simulation clock (ARCHITECTURE §7, §12).

Wraps ``simpy.Environment`` with manual pacing via ``threading.Event`` waits,
pause/resume/step/factor controls. The clock runs in a background thread;
external code interacts through thread-safe methods. A deterministic RNG is
seeded once per run.
"""

from __future__ import annotations

import logging
import random
import threading
import time
from collections.abc import Callable
from typing import Any

import simpy

logger = logging.getLogger(__name__)


class SimClock:
    """Simulation clock backed by SimPy ``Environment`` with manual pacing.

    Thread-safety notes:

    ``_lock`` (re-entrant) guards every mutation of the SimPy env:
    ``schedule()`` may be called from any thread while the clock is
    running (command injection, NATS control handlers), so ``_run_loop``
    acquires the same lock around ``env.peek()`` / ``env.step()``.  The
    lock is an ``RLock`` because callbacks executed inside ``env.step()``
    (pump/heartbeat/timeline) re-enter ``schedule()`` on the run-loop
    thread.  The lock is NOT held during the wall-clock wait between
    events, so external scheduling never blocks on a sleeping run loop.

    * ``set_factor()`` writes a single Python float — atomic under
      CPython's GIL; the run loop reads it without a lock.
    * ``step()`` is intended for tests/manual stepping when the run loop
      is not active; calling it while the clock is running is unsupported.
    """

    def __init__(
        self,
        factor: float = 60.0,
        rng_seed: int | None = None,
        initial_time: float = 0.0,
    ) -> None:
        self._factor = factor
        self._initial_time = initial_time
        self._env = simpy.Environment(initial_time=initial_time)
        self._rng = random.Random(rng_seed)
        self._rng_seed = rng_seed if rng_seed is not None else self._rng.getrandbits(31)

        self._running = False
        self._paused = threading.Event()
        self._stop_requested = threading.Event()
        # Set whenever the run loop must re-evaluate its wait: new event
        # scheduled, pause/stop requested, or factor changed.
        self._wake = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.RLock()

    @property
    def now(self) -> float:
        return self._env.now

    @property
    def factor(self) -> float:
        return self._factor

    @property
    def rng_seed(self) -> int:
        return self._rng_seed

    @property
    def rng(self) -> random.Random:
        return self._rng

    @property
    def is_running(self) -> bool:
        return self._running and not self._paused.is_set()

    @property
    def is_paused(self) -> bool:
        return self._running and self._paused.is_set()

    def set_factor(self, factor: float) -> None:
        self._factor = factor
        # Re-pace immediately: the run loop may be mid-wait at the old factor.
        self._wake.set()

    def schedule(self, delay: float, callback: Callable[[], Any]) -> None:
        with self._lock:
            event = self._env.timeout(delay)
            event.callbacks.append(lambda evt: callback())
        # Wake the run loop: it may be sleeping until a later event and must
        # re-peek so a newly scheduled earlier event (e.g. a command pump
        # tick) fires promptly instead of after the original wait.
        self._wake.set()

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._stop_requested.clear()
        self._paused.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def pause(self) -> None:
        if not self._running:
            return
        self._paused.set()
        self._wake.set()

    def resume(self) -> None:
        if not self._running:
            return
        self._paused.clear()

    def step(self) -> bool:
        """Advance to the next scheduled event. Returns True if an event was processed."""
        try:
            self._env.step()
            return True
        except simpy.core.EmptySchedule:
            return False

    def stop(self) -> None:
        self._stop_requested.set()
        self._wake.set()
        self._paused.clear()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5.0)
        self._running = False

    def _run_loop(self) -> None:
        heartbeat_interval = 0.1
        # Wall-clock pacing is anchored per (target sim-time, factor):
        # interruptions (schedule()/set_factor() wakes) re-evaluate the
        # earliest event but keep the original deadline for an unchanged
        # target, so partial waits aren't forgotten.
        pace_target: tuple[float, float] | None = None
        pace_deadline = 0.0
        while not self._stop_requested.is_set():
            if self._paused.is_set():
                pace_target = None
                while self._paused.is_set() and not self._stop_requested.is_set():
                    self._stop_requested.wait(timeout=0.05)
                if self._stop_requested.is_set():
                    break
                continue
            # Clear before peeking: a schedule() racing in after the peek
            # re-sets _wake, so the wait below returns immediately and we
            # re-peek instead of sleeping through the new earlier event.
            self._wake.clear()
            try:
                with self._lock:
                    peek = self._env.peek()
            except AttributeError:
                break
            if peek == float("inf"):
                self._wake.wait(timeout=heartbeat_interval)
                continue
            factor = self._factor
            if factor > 0:
                if pace_target != (peek, factor):
                    pace_target = (peek, factor)
                    pace_deadline = (
                        time.monotonic() + (peek - self._env.now) / factor
                    )
                remaining = pace_deadline - time.monotonic()
                if remaining > 0:
                    # Woken early (new event / factor change / pause / stop)
                    # or partial timeout — either way re-evaluate from the
                    # top; an unchanged target keeps its deadline.
                    self._wake.wait(timeout=remaining)
                    continue
            pace_target = None
            try:
                with self._lock:
                    self._env.step()
            except simpy.core.EmptySchedule:
                break
            except Exception:
                logger.exception("Clock callback raised an exception")
