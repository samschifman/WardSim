# SPDX-License-Identifier: Apache-2.0
"""Test support for part 2.5: run an invented hospital under a set of conditions over several
seeds, and answer from the log alone whether a kind of failure occurred, how often, and with what
cause given (``DEVELOPMENT_PLAN_PART2_5.md``, M1).

It reads **only the log**: entries as plain data, each a payload with its simulated time. It never
looks at the truth store, so what it finds is what any reader of a run bundle could find. A failure
is something the world wrote down as having happened (``due_lapsed``, ``slot_lost``,
``placed_outside_service``), with the cause in its own fields; nothing here decides that anything
is a failure or how bad it was.

Typical use, in a test::

    logs = trial(lambda root, seed: block(root, seed), seeds=range(5), until=DAY, root=tmp)
    found = occurrences(logs, "due_lapsed")
    assert found.runs_with == 5 and found.causes["least_visible"] > 0
"""

from __future__ import annotations

import statistics
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink

#: The fields of an entry that may carry its cause, in the order they are read.
CAUSE_FIELDS = ("cause", "why", "reason")


@dataclass(frozen=True)
class RunLog:
    """One run's log as plain entries: each a payload with ``at`` (simulated seconds) added."""

    seed: int
    entries: tuple[dict[str, Any], ...]

    @classmethod
    def from_sink(cls, seed: int, sink: ListSink) -> RunLog:
        return cls(seed, tuple({**e.payload, "at": e.sim_time} for e in sink.entries))

    @classmethod
    def from_entries(cls, entries: Iterable[dict[str, Any]], seed: int = 0) -> RunLog:
        """A log written by hand, as a test of the harness itself does."""
        return cls(seed, tuple(dict(e) for e in entries))

    def events(self, event: str, **where: Any) -> list[dict[str, Any]]:
        """Entries noting ``event`` whose fields match ``where`` (a callable value is a test)."""
        return [e for e in self.entries if e.get("event") == event and _matches(e, where)]

    def first(self, event: str, **where: Any) -> dict[str, Any] | None:
        found = self.events(event, **where)
        return found[0] if found else None


@dataclass
class Occurrences:
    """How often a kind of entry appeared across runs, and what causes it gave."""

    event: str
    runs: int
    per_run: list[int] = field(default_factory=list)
    causes: Counter[str] = field(default_factory=Counter)
    examples: list[dict[str, Any]] = field(default_factory=list)

    @property
    def total(self) -> int:
        return sum(self.per_run)

    @property
    def runs_with(self) -> int:
        return sum(1 for n in self.per_run if n)

    @property
    def occurred(self) -> bool:
        return self.total > 0

    @property
    def mean(self) -> float:
        return self.total / self.runs if self.runs else 0.0


def trial(
    build: Callable[[Path, int], Any],
    *,
    seeds: Iterable[int],
    until: float,
    root: Path,
) -> list[RunLog]:
    """Build and run one world a seed, each in its own folder, and keep each log.

    ``build(folder, seed)`` returns a pair ``(world, sink)``: the world, and the
    :class:`ListSink` its kernel writes to (``bench(..., sink=sink)`` makes one so). Each world
    runs to ``until`` simulated seconds.
    """
    logs = []
    for seed in seeds:
        folder = root / f"seed-{seed}"
        folder.mkdir(parents=True, exist_ok=True)
        world, sink = build(folder, seed)
        if not isinstance(sink, ListSink):
            raise TypeError("the harness reads a ListSink: give the world's kernel one")
        world.clock.set_horizon(until)
        world.kernel.run_to_end()
        logs.append(RunLog.from_sink(seed, sink))
    return logs


def occurrences(logs: Iterable[RunLog], event: str, **where: Any) -> Occurrences:
    """Count entries noting ``event`` (matching ``where``) in each run, with their causes."""
    logs = list(logs)
    found = Occurrences(event, len(logs))
    for log in logs:
        hits = log.events(event, **where)
        found.per_run.append(len(hits))
        for hit in hits:
            found.causes[cause_of(hit)] += 1
            if len(found.examples) < 5:
                found.examples.append({"seed": log.seed, **hit})
    return found


def cause_of(entry: dict[str, Any]) -> str:
    """The cause an entry gives in its own words, or ``""`` if it gives none."""
    for name in CAUSE_FIELDS:
        value = entry.get(name)
        if isinstance(value, str) and value:
            return value
    return ""


def gaps(
    logs: Iterable[RunLog],
    start: str,
    end: str,
    *,
    key: str = "subject",
    start_where: dict[str, Any] | None = None,
    end_where: dict[str, Any] | None = None,
) -> list[float]:
    """Seconds from the first ``start`` entry to the first ``end`` entry after it, for each value
    of ``key`` that has both, across every run. A key with no ``end`` gives nothing: count those
    with :func:`unclosed`."""
    out: list[float] = []
    for log in logs:
        for begun, ended in _pairs(log, start, end, key, start_where or {}, end_where or {}):
            if ended is not None:
                out.append(ended - begun)
    return out


def unclosed(
    logs: Iterable[RunLog],
    start: str,
    end: str,
    *,
    key: str = "subject",
    start_where: dict[str, Any] | None = None,
    end_where: dict[str, Any] | None = None,
) -> int:
    """How many ``start`` entries, keyed by ``key``, never met an ``end`` in their run."""
    count = 0
    for log in logs:
        for _begun, ended in _pairs(log, start, end, key, start_where or {}, end_where or {}):
            count += ended is None
    return count


def median(values: Iterable[float]) -> float:
    values = list(values)
    return statistics.median(values) if values else 0.0


def _pairs(
    log: RunLog,
    start: str,
    end: str,
    key: str,
    start_where: dict[str, Any],
    end_where: dict[str, Any],
) -> Iterator[tuple[float, float | None]]:
    begun: dict[Any, float] = {}
    ended: dict[Any, float] = {}
    for entry in log.entries:
        value = entry.get(key)
        if value is None:
            continue
        if entry.get("event") == start and _matches(entry, start_where) and value not in begun:
            begun[value] = float(entry.get("at", 0.0))
        elif (
            entry.get("event") == end
            and _matches(entry, end_where)
            and value in begun
            and value not in ended
        ):
            ended[value] = float(entry.get("at", 0.0))
    for value, at in begun.items():
        yield at, ended.get(value)


def _matches(entry: dict[str, Any], where: dict[str, Any]) -> bool:
    for name, wanted in where.items():
        value = entry.get(name)
        if callable(wanted):
            if not wanted(value):
                return False
        elif value != wanted:
            return False
    return True
