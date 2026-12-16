# SPDX-License-Identifier: Apache-2.0
"""The kernel clock: jump when nothing is in flight, hold when something is (ARCHITECTURE §5.1).

The clock owns simulated time. It processes **one simulated instant at a time**: every event at
the current simulated time runs, the instant is *settled* (the record is brought up to date and
events are published — the settle hooks), and only then does the clock look at whether agent work
is in flight.

* Nothing in flight: it **jumps** straight to the next event.
* Work in flight: it **holds**. Work is a set of *leases*, each with an ID and a time-to-live, so
  a reporter that crashes cannot freeze a run.
* When the last lease ends it waits a short wall-clock **tail** before moving, so the next piece
  of agent work can start. A lease that arrives during the tail returns the clock to holding.
* A **maximum hold** stops a stuck set of leases freezing a run; when it fires, that is recorded,
  the leases are abandoned, and the clock moves on by at least one instant before holding again.

Simulated time is a float number of **seconds** since the start of the run. The mapping to a
calendar date belongs to the run (the start date in the run manifest), not to the clock.

Threading. One thread — the engine thread — runs the loop and is the only thread that executes
scheduled events. Other threads may call :meth:`KernelClock.schedule_event`,
:meth:`KernelClock.inject`, :meth:`KernelClock.start_work`, :meth:`KernelClock.finish_work`,
:meth:`KernelClock.pause` and :meth:`KernelClock.resume`; a re-entrant lock guards the event
queue, as it did in the v0.5 clock this is ported from.

The clock knows nothing about hospitals.
"""

from __future__ import annotations

import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

import simpy


class ClockState(StrEnum):
    """Where the clock is. ``HOLDING`` and ``TAIL`` are both "holding" to an outside reader."""

    IDLE = "idle"
    JUMPING = "jumping"
    HOLDING = "holding"
    TAIL = "tail"
    PAUSED = "paused"
    FINISHED = "finished"
    STOPPED = "stopped"
    #: Something the loop runs raised: the run cannot go on (E16).
    FAILED = "failed"


@dataclass(frozen=True)
class ClockSettings:
    """Settings of the clock. All wall-clock values are in real seconds."""

    #: Wall-clock wait after the last lease ends (or an observable publish) before moving on.
    tail_seconds: float = 1.5
    #: The longest the clock holds on one unbroken set of leases before giving up on them.
    max_hold_seconds: float = 600.0
    #: Time-to-live given to a lease whose reporter does not state one.
    default_lease_ttl_seconds: float = 120.0
    #: Whether publishing something agents can observe also starts a tail. Without it, an agent
    #: that learns of an event has no chance to report "work started" before the clock jumps.
    tail_after_publish: bool = True
    #: Quiet speed: simulated seconds per wall-clock second between events. ``None`` is "jump".
    quiet_speed: float | None = None


@dataclass(frozen=True)
class ClockEvent:
    """Something the clock did, for the recorder."""

    kind: str
    sim_time: float
    wall_time: float
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ClockReading:
    """What "read the clock" returns (ARCHITECTURE §10.3)."""

    sim_time: float
    state: ClockState
    #: True while the clock is not advancing because of agent work (holding, or in the tail).
    holding: bool
    in_flight: int


@dataclass(frozen=True)
class ScheduledEvent:
    """A future event as data, so the queue can be written to a snapshot and rebuilt."""

    seq: int
    time: float
    kind: str
    payload: dict[str, Any]


class Wall(Protocol):
    """Real time, and a way to wait on it that another thread can interrupt."""

    def monotonic(self) -> float: ...

    def wait(self, timeout: float) -> None: ...

    def wake(self) -> None: ...


class RealWall:
    """The machine's own clock."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def monotonic(self) -> float:
        return time.monotonic()

    def wait(self, timeout: float) -> None:
        if timeout > 0:
            self._event.wait(timeout)
        self._event.clear()

    def wake(self) -> None:
        self._event.set()


EventHandler = Callable[[dict[str, Any]], None]
#: An in-flight probe answers "how much work is in flight that you know of?" when the clock asks.
#: It is the pull form of a reporter: a lease is pushed to the clock, a probe is asked.
InFlightProbe = Callable[[], int]
#: A settle hook brings the outside world up to date after an instant. It returns True if it
#: published anything agents can observe.
SettleHook = Callable[[float], bool]

_TIMER_KIND = "kernel.timer"
_HORIZON_KIND = "kernel.horizon"
_TRANSIENT_KIND = "kernel.transient"


class KernelClock:
    """The simulation clock and scheduler."""

    def __init__(
        self,
        settings: ClockSettings | None = None,
        *,
        wall: Wall | None = None,
        initial_time: float = 0.0,
    ) -> None:
        self.settings = settings or ClockSettings()
        self._wall: Wall = wall or RealWall()
        self._env = simpy.Environment(initial_time=initial_time)
        self._lock = threading.RLock()
        self._state = ClockState.IDLE

        self._seq = 0
        self._transient_seq = 0
        self._pending: dict[int, ScheduledEvent] = {}
        self._transient: dict[int, Callable[[], Any]] = {}
        self._handlers: dict[str, EventHandler] = {
            _TIMER_KIND: self._fire_timer,
            _HORIZON_KIND: self._reach_horizon,
        }

        self._leases: dict[str, float] = {}
        self._hold_started: float | None = None
        # Set when the maximum hold fires: the clock then moves on by one instant before it will
        # hold again, so a reporter that keeps renewing cannot freeze the run a second time.
        self._must_advance = False
        self._quiet_since: float | None = None
        self._allowed_time = initial_time
        self._instant_ran = False
        self._pace: tuple[float, float, float] | None = None

        self._pause_requested = False
        self._stop_requested = False
        self._finished = False
        self._thread: threading.Thread | None = None
        #: What ended the run, if something the loop ran raised (E16).
        self.failure: BaseException | None = None
        #: While an event runs under the lock, what listeners are to be told after (A18).
        self._deferred: list[ClockEvent] | None = None

        self._listeners: list[Callable[[ClockEvent], None]] = []
        self._settle_hooks: list[SettleHook] = []
        self._timer_listeners: list[Callable[[str, str, float], bool]] = []
        self._probes: dict[str, InFlightProbe] = {}
        self._probed: dict[str, int] = {}

    # ------------------------------------------------------------------ reading

    @property
    def now(self) -> float:
        """Simulated seconds since the start of the run."""
        return float(self._env.now)

    @property
    def state(self) -> ClockState:
        return self._state

    def read(self) -> ClockReading:
        with self._lock:
            return ClockReading(
                sim_time=self.now,
                state=self._state,
                holding=self._state in (ClockState.HOLDING, ClockState.TAIL),
                in_flight=len(self._leases) + sum(self._probed.values()),
            )

    def in_flight(self) -> list[str]:
        with self._lock:
            return sorted(self._leases)

    # ------------------------------------------------------------- registration

    def add_listener(self, listener: Callable[[ClockEvent], None]) -> None:
        """Be told of everything the clock does (the recorder hangs here)."""
        self._listeners.append(listener)

    def add_settle_hook(self, hook: SettleHook) -> None:
        """Run ``hook(sim_time)`` after every instant, before the in-flight set is looked at."""
        self._settle_hooks.append(hook)

    def add_timer_listener(self, listener: Callable[[str, str, float], bool]) -> None:
        """Be told when a timer fires: ``listener(topic, requester, sim_time)``.

        Returns True if it published something observable.
        """
        self._timer_listeners.append(listener)

    def add_in_flight_probe(self, name: str, probe: InFlightProbe) -> None:
        """Ask ``probe`` for work in flight every time the clock is about to move.

        The clock holds while any probe answers above zero, exactly as it does for a lease, and
        the maximum hold applies to it in the same way. A probe is how something that already
        counts outstanding work — a message bus, for instance — reports it without anyone
        calling "work started".
        """
        self._probes[name] = probe

    def register_handler(self, kind: str, handler: EventHandler) -> None:
        """Name the function that runs events of ``kind``. World modules register theirs."""
        if kind.startswith("kernel."):
            raise ValueError(f"the 'kernel.' prefix is reserved: {kind}")
        self._handlers[kind] = handler

    # --------------------------------------------------------------- scheduling

    def schedule_event(self, delay: float, kind: str, payload: dict[str, Any] | None = None) -> int:
        """Schedule an event of a registered ``kind`` after ``delay`` simulated seconds.

        This is how world logic is scheduled: the event is data, so a snapshot can hold it.
        Returns the event's sequence number, which :meth:`cancel` accepts.
        """
        if delay < 0:
            raise ValueError("an event cannot be scheduled in the past")
        if kind not in self._handlers and kind != _TRANSIENT_KIND:
            raise KeyError(f"no handler is registered for events of kind '{kind}'")
        with self._lock:
            if kind == _TRANSIENT_KIND:
                # Injected actions are numbered apart (and negative), so that the numbers the
                # world's own events get do not depend on how many actions were injected — a
                # run with agents and its replay without them then number events alike.
                self._transient_seq -= 1
                seq = self._transient_seq
            else:
                self._seq += 1
                seq = self._seq
            entry = ScheduledEvent(seq=seq, time=self.now + delay, kind=kind, payload=payload or {})
            self._pending[seq] = entry
            self._arm(entry, delay)
        self._wall.wake()
        return seq

    def schedule(self, delay: float, callback: Callable[[], Any]) -> int:
        """Schedule a plain callback. **Transient:** it cannot be written to a snapshot.

        Kept for the kernel's own use and for tests. World logic uses :meth:`schedule_event`.
        """
        with self._lock:
            seq = self.schedule_event(delay, _TRANSIENT_KIND)
            self._transient[seq] = callback
        return seq

    def inject(self, callback: Callable[[], Any]) -> int:
        """Run ``callback`` on the engine thread at the current simulated time.

        This is how an agent's action enters the world: between events, never mid-event, and
        without moving the clock.
        """
        return self.schedule(0.0, callback)

    def cancel(self, seq: int) -> bool:
        """Cancel a scheduled event. Returns False if it has already run or never existed."""
        with self._lock:
            self._transient.pop(seq, None)
            return self._pending.pop(seq, None) is not None

    def wake_at(self, sim_time: float, topic: str, requester: str = "") -> int:
        """Set a timer: an ordinary future event. Waiting on one is not work in flight."""
        delay = max(0.0, sim_time - self.now)
        return self.schedule_event(delay, _TIMER_KIND, {"topic": topic, "requester": requester})

    def set_horizon(self, sim_time: float) -> None:
        """End the run when simulated time reaches ``sim_time``."""
        self.schedule_event(max(0.0, sim_time - self.now), _HORIZON_KIND)

    def pending_events(self) -> list[ScheduledEvent]:
        """Every future event, in the order it will run. What a snapshot stores."""
        with self._lock:
            return sorted(self._pending.values(), key=lambda e: (e.time, e.seq))

    def has_transient_events(self) -> bool:
        """True if a plain callback is pending — which a snapshot cannot hold."""
        with self._lock:
            return bool(self._transient)

    def restore(self, sim_time: float, events: list[ScheduledEvent]) -> None:
        """Replace the queue with ``events`` at simulated time ``sim_time`` (snapshot load).

        Events are re-created in their original order, so events at the same simulated time run
        in the same order as they would have.
        """
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("the clock cannot be restored while it is running")
            self._env = simpy.Environment(initial_time=sim_time)
            self._pending.clear()
            self._transient.clear()
            self._allowed_time = sim_time
            self._finished = False
            for entry in sorted(events, key=lambda e: (e.time, e.seq)):
                if entry.kind not in self._handlers:
                    raise KeyError(f"no handler is registered for events of kind '{entry.kind}'")
                self._pending[entry.seq] = entry
                self._seq = max(self._seq, entry.seq)
                self._arm(entry, max(0.0, entry.time - sim_time))

    def _arm(self, entry: ScheduledEvent, delay: float) -> None:
        seq = entry.seq

        def fire(_event: simpy.Event) -> None:
            self._fire(seq)

        timeout = self._env.timeout(delay)
        timeout.callbacks.append(fire)

    def _fire(self, seq: int) -> None:
        entry = self._pending.pop(seq, None)
        if entry is None:
            return  # cancelled
        self._instant_ran = True
        if entry.kind == _TRANSIENT_KIND:
            callback = self._transient.pop(seq, None)
            if callback is not None:
                callback()
            return
        self._handlers[entry.kind](entry.payload)

    # ---------------------------------------------------------- work in flight

    def start_work(self, work_id: str, ttl: float | None = None) -> None:
        """Report that a piece of agent work has started. Renews the lease if it exists."""
        ttl = self.settings.default_lease_ttl_seconds if ttl is None else ttl
        if ttl <= 0:
            raise ValueError("a lease needs a positive time-to-live")
        with self._lock:
            renewed = work_id in self._leases
            self._leases[work_id] = self._wall.monotonic() + ttl
        self._emit("lease_renewed" if renewed else "lease_started", work_id=work_id, ttl=ttl)
        self._wall.wake()

    def finish_work(self, work_id: str) -> bool:
        """Report that a piece of agent work has finished. False if no such lease is held."""
        with self._lock:
            known = self._leases.pop(work_id, None) is not None
        if known:
            self._emit("lease_finished", work_id=work_id)
            self._wall.wake()
        return known

    def _ask_probes(self) -> int:
        total = 0
        for name, probe in self._probes.items():
            count = max(0, int(probe()))
            if bool(count) != bool(self._probed.get(name, 0)):
                self._emit("probe_holding" if count else "probe_released", probe=name, count=count)
            self._probed[name] = count
            total += count
        return total

    def _expire_leases(self, wall_now: float) -> None:
        with self._lock:
            expired = sorted(k for k, deadline in self._leases.items() if deadline <= wall_now)
            for work_id in expired:
                del self._leases[work_id]
        for work_id in expired:
            self._emit("lease_expired", work_id=work_id)

    # -------------------------------------------------------- operator control

    def pause(self) -> None:
        self._pause_requested = True
        self._wall.wake()

    def resume(self) -> None:
        self._pause_requested = False
        self._wall.wake()

    def start(self) -> None:
        """Run the loop on its own thread until the run finishes or :meth:`stop` is called."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_requested = False
        self._thread = threading.Thread(target=self.run, name="wardsim-clock", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_requested = True
        self._wall.wake()
        thread = self._thread
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=5.0)

    def join(self, timeout: float | None = None) -> bool:
        """Wait for the clock's thread to end. True if it has (or never started)."""
        thread = self._thread
        if thread is None or thread is threading.current_thread():
            return True
        thread.join(timeout)
        return not thread.is_alive()

    def run(self) -> None:
        """Run the loop on the calling thread until the run finishes or is stopped."""
        while self.tick():
            pass

    # ----------------------------------------------------------------- the loop

    def tick(self) -> bool:
        """Do one turn of the loop. Returns False once the run has finished or been stopped.

        Public so that tests can drive the clock deterministically with a fake wall clock.
        """
        if self._stop_requested:
            self._set_state(ClockState.STOPPED)
            return False
        if self._finished:
            self._set_state(ClockState.FINISHED)
            return False
        if self._pause_requested:
            self._set_state(ClockState.PAUSED)
            self._pace = None
            # Work handed in while paused — an agent's write — is done at this instant and
            # settled, without moving time: a pause looks to an agent like time standing still
            # (A19). Nothing scheduled later runs, even if the clock had decided to move on.
            self._allowed_time = self.now
            ran = self._run_instant()
            if ran is None:
                return False
            if not ran[0]:
                self._wall.wait(0.05)
            return True

        if self._state in (ClockState.PAUSED, ClockState.IDLE):
            # Leaving a pause (or starting): report what the clock is now doing straight away,
            # rather than staying "paused" while events run.
            with self._lock:
                held = bool(self._leases)
            self._set_state(ClockState.HOLDING if held else ClockState.JUMPING)

        # 1. One instant at a time: run everything due, then settle it.
        ran = self._run_instant()
        if ran is None:
            return False
        drained, published = ran
        if drained:
            if published and self.settings.tail_after_publish and self.settings.tail_seconds > 0:
                self._quiet_since = self._wall.monotonic()
            self._emit("instant_settled", published=published)
            return True  # look again: settling may have scheduled more at this same instant

        # 2. Only now look at the in-flight set.
        wall_now = self._wall.monotonic()
        self._expire_leases(wall_now)
        with self._lock:
            deadlines = [] if self._must_advance else list(self._leases.values())
        probed = 0 if self._must_advance else self._ask_probes()
        if probed and not deadlines:
            # Work known only to a probe has no expiry of its own: ask again shortly.
            deadlines = [wall_now + 0.05]
        if deadlines:
            if self._hold_started is None:
                self._hold_started = wall_now
            self._set_state(ClockState.HOLDING)
            give_up_at = self._hold_started + self.settings.max_hold_seconds
            if wall_now >= give_up_at:
                with self._lock:
                    abandoned = sorted(self._leases)
                    self._leases.clear()
                abandoned += sorted(f"probe:{name}" for name, n in self._probed.items() if n)
                self._emit("max_hold_reached", abandoned=abandoned)
                self._hold_started = None
                self._quiet_since = None
                self._must_advance = True
                return True
            self._wall.wait(min(min(deadlines), give_up_at) - wall_now)
            return True
        if self._hold_started is not None and not self._must_advance:
            # The set has just emptied: the tail starts now.
            self._hold_started = None
            self._quiet_since = wall_now
        if self._quiet_since is not None:
            remaining = self._quiet_since + self.settings.tail_seconds - wall_now
            if remaining > 0:
                self._set_state(ClockState.TAIL)
                self._wall.wait(remaining)
                return True
            self._quiet_since = None

        # 3. Nothing in flight: jump to the next event.
        self._set_state(ClockState.JUMPING)
        with self._lock:
            peek = float(self._env.peek())
        if math.isinf(peek):
            self._wall.wait(0.1)  # nothing scheduled; something may yet be injected
            return True
        speed = self.settings.quiet_speed
        if speed is not None and speed > 0 and peek > self.now:
            if self._pace is None or self._pace[0] != peek or self._pace[1] != speed:
                self._pace = (peek, speed, wall_now + (peek - self.now) / speed)
            remaining = self._pace[2] - wall_now
            if remaining > 0:
                self._wall.wait(remaining)
                return True
        self._pace = None
        self._allowed_time = peek
        self._must_advance = False
        return True

    def _run_instant(self) -> tuple[bool, bool] | None:
        """Run everything due now and settle it: (anything ran, anything published). ``None``
        if something raised: the run ends as failed, said out loud, rather than the thread dying
        quietly while the run still looks as if it were running (E16)."""
        try:
            drained = self._drain_instant()
            published = False
            if drained:
                for hook in self._settle_hooks:
                    published = hook(self.now) or published
        except Exception as exc:
            self.failure = exc
            self._set_state(ClockState.FAILED)
            self._emit("failed", reason=f"{type(exc).__name__}: {exc}")
            return None
        return drained, published

    def _drain_instant(self) -> bool:
        """Run every event due at the allowed simulated time. True if anything ran."""
        self._instant_ran = False
        while True:
            with self._lock:
                if float(self._env.peek()) > self._allowed_time:
                    break
                # What listeners are told while an event runs is told once the clock's lock is
                # let go: a listener may take another lock, and someone holding that one may be
                # waiting for the clock's (A18).
                self._deferred = []
                try:
                    self._env.step()
                finally:
                    deferred, self._deferred = self._deferred, None
            for event in deferred:
                self._tell(event)
        # Once time has moved, only events at the new "now" are due.
        self._allowed_time = self.now
        return self._instant_ran

    def _fire_timer(self, payload: dict[str, Any]) -> None:
        topic, requester = str(payload.get("topic", "")), str(payload.get("requester", ""))
        published = False
        for listener in self._timer_listeners:
            published = listener(topic, requester, self.now) or published
        if published and self.settings.tail_after_publish and self.settings.tail_seconds > 0:
            self._quiet_since = self._wall.monotonic()
        self._emit("timer_fired", topic=topic, requester=requester)

    def _reach_horizon(self, _payload: dict[str, Any]) -> None:
        self._finished = True
        self._emit("horizon_reached")

    # ---------------------------------------------------------------- internals

    def _set_state(self, state: ClockState) -> None:
        if state is self._state:
            return
        previous, self._state = self._state, state
        self._emit("state_changed", previous=previous.value, state=state.value)

    def _emit(self, kind: str, **detail: Any) -> None:
        event = ClockEvent(
            kind=kind, sim_time=self.now, wall_time=self._wall.monotonic(), detail=detail
        )
        if self._deferred is not None:
            self._deferred.append(event)
            return
        self._tell(event)

    def _tell(self, event: ClockEvent) -> None:
        for listener in self._listeners:
            listener(event)
