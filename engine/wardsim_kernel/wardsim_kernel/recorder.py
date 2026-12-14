# SPDX-License-Identifier: Apache-2.0
"""The recorder: the complete record of a run (ARCHITECTURE §5.4).

Every world change, every record change, every agent request, every message and every clock hold
becomes one entry, in one total order. The judge, the operator and the UI read it; agents never
do — the **visibility** flag on each entry is what enforces the wall between truth and record.
Visibility is stated when an entry is recorded, at the door, and is never guessed afterwards.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from wardsim_kernel.clock import ClockEvent
from wardsim_kernel.truth import Applied


class EntryKind(StrEnum):
    TRUTH = "truth"
    RECORD = "record"
    AGENT_REQUEST = "agent_request"
    MESSAGE = "message"
    CLOCK = "clock"
    DISRUPTION = "disruption"
    CONTROL = "control"
    TIMER = "timer"
    RUN = "run"


class Visibility(StrEnum):
    #: Could be seen in the world: it may reach the agent event stream.
    OBSERVABLE = "observable"
    #: Engine only: it must never reach agents.
    INTERNAL = "internal"


@dataclass(frozen=True)
class LogEntry:
    """One entry of the run log: the eight fields of ARCHITECTURE §5.4."""

    seq: int
    sim_time: float
    wall_time: float
    kind: EntryKind
    visibility: Visibility
    actor: str
    cause: int | None
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "simTime": self.sim_time,
            "wallTime": self.wall_time,
            "kind": self.kind.value,
            "visibility": self.visibility.value,
            "actor": self.actor,
            "cause": self.cause,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LogEntry:
        return cls(
            seq=int(data["seq"]),
            sim_time=float(data["simTime"]),
            wall_time=float(data["wallTime"]),
            kind=EntryKind(data["kind"]),
            visibility=Visibility(data["visibility"]),
            actor=str(data.get("actor", "")),
            cause=data.get("cause"),
            payload=dict(data.get("payload", {})),
        )

    def comparable(self) -> dict[str, Any]:
        """Everything that must be identical between two runs of the same manifest.

        Wall-clock time is left out: it is when the entry happened for real, and differs.
        """
        data = self.to_dict()
        del data["wallTime"]
        return data


class LogSink(Protocol):
    """Somewhere durable the log is written: the run bundle."""

    def append(self, entry: LogEntry) -> None: ...


#: Clock happenings that depend on real time or on who is attached, not on the world. They are
#: recorded, but two runs of one manifest may differ in them, so they are marked as such.
WALL_DEPENDENT_CLOCK_EVENTS = frozenset(
    {
        "state_changed",
        "lease_started",
        "lease_renewed",
        "lease_finished",
        "lease_expired",
        "max_hold_reached",
        "probe_holding",
        "probe_released",
    }
)


class Recorder:
    """Assigns sequence numbers, keeps a tail in memory for live readers, and feeds the sink."""

    def __init__(
        self,
        now: Callable[[], float],
        *,
        sink: LogSink | None = None,
        tail_size: int = 5000,
        wall: Callable[[], float] = time.time,
        first_seq: int = 1,
    ) -> None:
        self._now = now
        self._wall = wall
        self._sink = sink
        self._tail: deque[LogEntry] = deque(maxlen=tail_size)
        self._listeners: list[Callable[[LogEntry], None]] = []
        self._next = first_seq
        # Entries come from the engine thread and from whoever calls the control face.
        self._lock = threading.RLock()
        #: While something is being applied — an agent's write — the sequence number of its
        #: entry: every entry recorded meanwhile names it as its cause (H37).
        self.causing: int | None = None
        #: What an entry involves — subject, places, people, devices, units — as the layer that
        #: knows the world says; added to the entry where it is made (H37).
        self.involvement: Callable[[EntryKind, dict[str, Any]], dict[str, Any] | None] | None = None

    @property
    def last_seq(self) -> int:
        return self._next - 1

    def subscribe(self, listener: Callable[[LogEntry], None]) -> None:
        self._listeners.append(listener)

    def record(
        self,
        kind: EntryKind,
        payload: dict[str, Any],
        *,
        visibility: Visibility,
        actor: str = "",
        cause: int | None = None,
    ) -> LogEntry:
        """Record one entry. ``visibility`` has no default: it is decided here, at the door."""
        with self._lock:
            return self._record(kind, payload, visibility, actor, cause)

    def _record(
        self,
        kind: EntryKind,
        payload: dict[str, Any],
        visibility: Visibility,
        actor: str,
        cause: int | None,
    ) -> LogEntry:
        if cause is None and self.causing is not None:
            cause = self.causing  # recorded while something else was being applied (H37)
        if self.involvement is not None and "involves" not in payload:
            involves = self.involvement(kind, payload)
            if involves:
                payload = {**payload, "involves": involves}
        entry = LogEntry(
            seq=self._next,
            sim_time=self._now(),
            wall_time=self._wall(),
            kind=kind,
            visibility=visibility,
            actor=actor,
            cause=cause,
            payload=payload,
        )
        self._next += 1
        self._tail.append(entry)
        if self._sink is not None:
            self._sink.append(entry)
        for listener in self._listeners:
            listener(entry)
        return entry

    def tail(self, since_seq: int = 0, limit: int = 5000) -> list[LogEntry]:
        """Recent entries after ``since_seq``, for live readers (the events endpoint, the UI)."""
        return [e for e in self._tail if e.seq > since_seq][:limit]

    # ------------------------------------------------------------- the two doors

    def on_truth_change(self, applied: Applied) -> None:
        """Listener for the truth store's door. The truth is internal: agents see the record."""
        change = applied.change
        self.record(
            EntryKind.TRUTH,
            {
                "change": change.kind.value,
                "entityKind": change.entity_kind,
                "entityId": change.entity_id,
                "before": applied.before.to_dict() if applied.before else None,
                "after": applied.after.to_dict() if applied.after else None,
            },
            visibility=Visibility.INTERNAL,
            actor=change.actor,
            cause=change.cause,
        )

    def on_clock_event(self, event: ClockEvent) -> None:
        """Listener for the clock. Clock entries are internal."""
        if event.kind == "instant_settled":
            return  # one per instant would double the log and says nothing the entries do not
        self.record(
            EntryKind.CLOCK,
            {
                "event": event.kind,
                "wallDependent": event.kind in WALL_DEPENDENT_CLOCK_EVENTS,
                **event.detail,
            },
            visibility=Visibility.INTERNAL,
        )
