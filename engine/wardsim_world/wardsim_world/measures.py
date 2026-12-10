# SPDX-License-Identifier: Apache-2.0
"""Measures: neutral facts about a run (ARCHITECTURE §12).

Counts, times and durations, computed from the run log. **No thresholds, no targets, no scores,
no comparison with anything.** Whether a number is good is the judge's business, in another
repository.

The engine supports a few general forms, and unit definitions say which to record:

* a **count** of cases reaching a named point, or ending on a named path;
* a **duration** between two named points, per subject;
* the **occupancy** of a kind of place over time;
* the **queue** for a role or a kind of place over time;
* a **count by hour** of the day;
* the **gap between uses** of a place — from one use ending to the next beginning;
* **staffing** against a role's caseload over time (H31): free places not staffed, patients past
  everyone's limit, and patients with nobody responsible — counts, nothing more.

A measure may carry a filter: ``first_of_day_in_place``, or ``need:<code>=<value>``.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Iterable
from typing import Any

from wardsim_content.schema import Measure, UnitDefinition

DAY = 86400.0


def summarise(values: list[float]) -> dict[str, Any]:
    """Neutral statistics of a set of values. Nothing here says whether they are good."""
    if not values:
        return {"n": 0}
    ordered = sorted(values)

    def quantile(q: float) -> float:
        return ordered[min(len(ordered) - 1, int(q * len(ordered)))]

    return {
        "n": len(ordered),
        "mean": statistics.fmean(ordered),
        "median": statistics.median(ordered),
        "p90": quantile(0.9),
        "min": ordered[0],
        "max": ordered[-1],
    }


class Log:
    """The parts of a run log that measures are computed from, indexed once."""

    def __init__(
        self,
        entries: Iterable[dict[str, Any]],
        end: float,
        *,
        start: float = 0.0,
        initial: dict[str, list[dict[str, Any]]] | None = None,
    ) -> None:
        """``initial`` is the truth a run started with, by kind, if it did not start empty: the
        places already held and the steps already waiting at ``start``."""
        self.end = end
        self.start = start
        #: (time, point, subject, unit, place)
        self.points: list[tuple[float, str, str, str, str | None]] = []
        self.paths: list[tuple[float, str, str]] = []  # (time, unit, path)
        self.places: dict[str, list[tuple[float, str]]] = defaultdict(list)  # id -> (time, status)
        self.place_info: dict[str, tuple[str, str]] = {}  # id -> (unit, kind)
        self.steps: dict[str, list[tuple[float, str]]] = defaultdict(list)  # id -> (time, status)
        self.step_info: dict[str, tuple[str, str, str]] = {}  # id -> (unit, case, name)
        self.case_chain: dict[str, str] = {}
        self.needs: dict[str, dict[str, str]] = {}
        self.booked: dict[str, float] = {}
        #: (unit, role) -> (time, counts) as a unit's staffing changed (H31).
        self.staffing: dict[tuple[str, str], list[tuple[float, dict[str, int]]]] = defaultdict(list)
        for kind, rows in (initial or {}).items():
            for row in rows:
                self._entity(kind, row, None, start)
        for entry in entries:
            if entry.get("kind") != "truth":
                continue
            payload, at = entry["payload"], float(entry["simTime"])
            if payload.get("event") == "point":
                self.points.append(
                    (
                        at,
                        payload["point"],
                        payload["subject"],
                        payload["unit"],
                        payload.get("place"),
                    )
                )
                continue
            after, kind = payload.get("after"), payload.get("entityKind")
            if after is None:
                continue
            self._entity(kind, after, payload, at)

    def _entity(
        self, kind: str | None, after: dict[str, Any], payload: dict[str, Any] | None, at: float
    ) -> None:
        if kind == "place":
            self.place_info[after["id"]] = (after["unit"], after["place_kind"])
            self.places[after["id"]].append((at, after["status"]))
        elif kind == "step":
            self.step_info[after["id"]] = (after["unit"], after["case"], after["name"])
            self.steps[after["id"]].append((at, after["status"]))
        elif kind == "case":
            self.case_chain[after["id"]] = after["chain"]
            before = (payload or {}).get("before") or {}
            if payload is not None and after.get("path") and not before.get("path"):
                self.paths.append((at, after["unit"], after["path"]))
        elif kind == "patient":
            needs = dict(after.get("needs") or {})
            if after.get("acuity"):
                needs["__acuity__"] = after["acuity"]
            self.needs[after["id"]] = needs
        elif kind == "booking":
            self.booked[after["subject"]] = float(after["start"])
        elif kind == "staffing":
            counts = {k: int(after[k]) for k in ("not_staffed", "over", "uncovered", "patients")}
            self.staffing[(after["unit"], after["role"])].append((at, counts))


def _time_weighted(
    changes: list[tuple[float, int]], end: float, start: float = 0.0
) -> dict[str, Any]:
    """Average and peak of a level that steps up and down between ``start`` and ``end``."""
    changes = sorted(changes)
    level, last, area, peak = 0, start, 0.0, 0
    for at, delta in changes:
        area += level * (at - last)
        level += delta
        peak = max(peak, level)
        last = at
    area += level * max(0.0, end - last)
    return {"mean": area / (end - start) if end > start else 0.0, "max": peak}


def compute(
    unit: str,
    definition: UnitDefinition,
    measures: Iterable[Measure],
    log: Log,
    *,
    start_second_of_day: float = 0.0,
) -> dict[str, Any]:
    """Every measure of one unit, as plain data."""
    out: dict[str, Any] = {}
    for measure in measures:
        out[measure.name] = {
            "form": measure.form,
            **_one(unit, definition, measure, log, start_second_of_day),
        }
    return out


def _keeps(measure: Measure, subject: str, log: Log) -> bool:
    if not measure.where or not measure.where.startswith("need:"):
        return True
    need, _, value = measure.where[5:].partition("=")
    return log.needs.get(subject, {}).get(need) == value


def _one(
    unit: str, definition: UnitDefinition, measure: Measure, log: Log, start_second_of_day: float
) -> dict[str, Any]:
    form = measure.form
    in_unit = [p for p in log.points if p[3] == unit]
    if form == "count":
        if measure.point:
            return {
                "count": sum(
                    1 for p in in_unit if p[1] == measure.point and _keeps(measure, p[2], log)
                )
            }
        return {"count": sum(1 for _, u, path in log.paths if u == unit and path == measure.path)}
    if form == "count_by_hour":
        hours = [0] * 24
        for at, point, subject, _, _ in in_unit:
            if point == measure.point and _keeps(measure, subject, log):
                hours[int(((at + start_second_of_day) % DAY) // 3600)] += 1
        return {"by_hour": hours}
    if form == "duration":
        # The start may have been reached in another unit: a shared point means the same anywhere.
        starts: dict[str, float] = {}
        if measure.from_ == "booked_start":
            starts = dict(log.booked)
        else:
            for at, point, subject, _, _ in log.points:
                if point == measure.from_:
                    starts.setdefault(subject, at)
        seen_places: set[tuple[str | None, int]] = set()
        values = []
        for at, point, subject, _, place in sorted(in_unit):
            if point != measure.to or subject not in starts or not _keeps(measure, subject, log):
                continue
            if measure.where == "first_of_day_in_place":
                key = (place, int((at + start_second_of_day) // DAY))
                if key in seen_places:
                    continue
                seen_places.add(key)
            values.append(at - starts.pop(subject))
        return {"seconds": summarise(values)}
    if form == "occupancy":
        ids = [i for i, (u, kind) in log.place_info.items() if u == unit and kind == measure.place]
        changes: list[tuple[float, int]] = []
        for place_id in ids:
            previous = "free"
            for at, status in log.places[place_id]:
                if status != previous:
                    changes.append((at, 1 if status == "held" else -1))
                    previous = status
        return {"places": len(ids), "in_use": _time_weighted(changes, log.end, log.start)}
    if form == "queue":
        wanted = _steps_needing(definition, measure)
        changes = []
        for step_id, (u, case, name) in log.step_info.items():
            if u != unit or (log.case_chain.get(case), name) not in wanted:
                continue
            waiting = False
            for at, status in log.steps[step_id]:
                now_waiting = status in ("ready", "queued")
                if now_waiting != waiting:
                    changes.append((at, 1 if now_waiting else -1))
                    waiting = now_waiting
        return {"waiting": _time_weighted(changes, log.end, log.start)}
    if form == "staffing":
        out: dict[str, Any] = {}
        history = log.staffing.get((unit, measure.role or ""), [])
        for field in ("not_staffed", "over", "uncovered"):
            changes = []
            level = 0
            for at, counts in history:
                if counts[field] != level:
                    changes.append((at, counts[field] - level))
                    level = counts[field]
            out[field] = _time_weighted(changes, log.end, log.start)
        return out
    # gap_between_uses: from one use of a place ending to the next beginning.
    ends: dict[str, float] = {}
    gaps = []
    for at, point, _, _, place in sorted(in_unit):
        if place is None or log.place_info.get(place, ("", ""))[1] != measure.place:
            continue
        if point == measure.to and place in ends:
            gaps.append(at - ends.pop(place))
        if point == measure.from_:
            ends[place] = at
    return {"seconds": summarise(gaps)}


def _steps_needing(definition: UnitDefinition, measure: Measure) -> set[tuple[str | None, str]]:
    """The (chain, step) pairs that wait for the role or the kind of place a queue is about."""
    found: set[tuple[str | None, str]] = set()
    for chain in definition.chains:
        for step in chain.steps:
            if measure.role and measure.role in step.who:
                found.add((chain.chain, step.step))
            if measure.place and step.where is not None and step.where.kind == measure.place:
                found.add((chain.chain, step.step))
    return found
