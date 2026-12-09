# SPDX-License-Identifier: Apache-2.0
"""The kernel as one object: clock, randomness, truth store and recorder, wired together.

It also takes and loads **snapshots** — the whole of a run's state as plain data — which is what
lets every run start from the same already-busy hospital, and what makes recovery real.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from wardsim_kernel.bundle import BundleError, Provenance, RunBundle
from wardsim_kernel.clock import ClockSettings, KernelClock, ScheduledEvent, Wall
from wardsim_kernel.randomness import Randomness
from wardsim_kernel.recorder import EntryKind, LogSink, Recorder, Visibility
from wardsim_kernel.truth import TruthStore

SNAPSHOT_FORMAT = 1


class SnapshotError(Exception):
    """A snapshot that cannot be taken or cannot be loaded."""


class Kernel:
    """Everything a run stands on. Knows nothing about hospitals."""

    def __init__(
        self,
        seed: int,
        *,
        clock_settings: ClockSettings | None = None,
        wall: Wall | None = None,
        sink: LogSink | None = None,
        initial_time: float = 0.0,
        first_seq: int = 1,
    ) -> None:
        self.clock = KernelClock(clock_settings, wall=wall, initial_time=initial_time)
        self.randomness = Randomness(seed)
        self.truth = TruthStore(now=lambda: self.clock.now)
        self.recorder = Recorder(lambda: self.clock.now, sink=sink, first_seq=first_seq)
        self.truth.subscribe(self.recorder.on_truth_change)
        self.clock.add_listener(self.recorder.on_clock_event)
        self._parts: dict[str, tuple[Callable[[], Any], Callable[[Any], None]]] = {}

    def register_part(
        self, name: str, dump: Callable[[], Any], load: Callable[[Any], None]
    ) -> None:
        """Add something to every snapshot: state held outside the truth store.

        ``dump()`` returns plain data and ``load(data)`` restores it. The record view uses this.
        """
        self._parts[name] = (dump, load)

    # ---------------------------------------------------------------- snapshots

    def snapshot(self, provenance: Provenance | None = None) -> dict[str, Any]:
        """The whole kernel as plain data.

        Refused while a plain callback is scheduled: a function cannot be written down, and a
        snapshot that silently dropped it would continue differently.
        """
        if self.clock.has_transient_events():
            raise SnapshotError(
                "a plain callback is scheduled; world logic must schedule events as data"
            )
        return {
            "format": SNAPSHOT_FORMAT,
            "simTime": self.clock.now,
            "seed": self.randomness.seed,
            "lastSeq": self.recorder.last_seq,
            "events": [
                {"seq": e.seq, "time": e.time, "kind": e.kind, "payload": e.payload}
                for e in self.clock.pending_events()
            ],
            "truth": self.truth.dump(),
            "parts": {name: dump() for name, (dump, _) in sorted(self._parts.items())},
            "provenance": provenance.to_dict() if provenance else None,
        }

    def restore(
        self,
        snapshot: dict[str, Any],
        *,
        same_seed: bool = True,
        keep_event: Callable[[str, dict[str, Any]], bool] | None = None,
    ) -> None:
        """Load a snapshot into this kernel.

        Entity types and event handlers must already be registered — they are code, and a
        snapshot holds only data. With ``same_seed`` false the kernel keeps its own seed: what
        was drawn before the snapshot stays as it is, and what is drawn from here on is new.
        ``keep_event(kind, payload)`` may leave future events out.
        """
        if snapshot.get("format") != SNAPSHOT_FORMAT:
            raise SnapshotError(f"unknown snapshot format: {snapshot.get('format')}")
        if same_seed and int(snapshot["seed"]) != self.randomness.seed:
            raise SnapshotError("the snapshot was taken under a different seed")
        self.truth.load(snapshot["truth"])
        for name, data in snapshot.get("parts", {}).items():
            if name not in self._parts:
                raise SnapshotError(f"the snapshot holds a part nothing has registered: '{name}'")
            self._parts[name][1](data)
        self.clock.restore(
            float(snapshot["simTime"]),
            [
                ScheduledEvent(int(e["seq"]), float(e["time"]), str(e["kind"]), dict(e["payload"]))
                for e in snapshot["events"]
                if keep_event is None or keep_event(str(e["kind"]), dict(e["payload"]))
            ],
        )

    @classmethod
    def from_snapshot(
        cls,
        snapshot: dict[str, Any],
        *,
        clock_settings: ClockSettings | None = None,
        wall: Wall | None = None,
        sink: LogSink | None = None,
        seed: int | None = None,
    ) -> Kernel:
        """A fresh kernel positioned where the snapshot was taken, with nothing registered yet.

        Register entity types and handlers, then call :meth:`restore` with the same snapshot.
        ``seed`` gives the kernel a seed of its own instead of the snapshot's.
        """
        return cls(
            int(snapshot["seed"]) if seed is None else seed,
            clock_settings=clock_settings,
            wall=wall,
            sink=sink,
            initial_time=float(snapshot["simTime"]),
            first_seq=int(snapshot["lastSeq"]) + 1,
        )

    # ------------------------------------------------------------------ running

    def run_to_end(self) -> None:
        """Run on the calling thread until the horizon. For runs with nothing attached."""
        self.clock.run()

    def record_run_event(self, event: str, **detail: Any) -> None:
        self.recorder.record(
            EntryKind.RUN, {"event": event, **detail}, visibility=Visibility.INTERNAL
        )


def check_replayable(bundle: RunBundle, current: Provenance) -> None:
    """Refuse to replay a bundle against a different seed or resolved parameter set."""
    recorded = bundle.provenance
    if recorded.identity() != current.identity():
        raise BundleError(
            "the bundle was produced from a different seed or resolved parameter set: "
            f"recorded {recorded.identity()}, current {current.identity()}"
        )
