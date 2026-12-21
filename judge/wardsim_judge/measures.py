# SPDX-License-Identifier: Apache-2.0
"""The judge's measures (part 3, H66): the forms, the opening state, and the definitions.

A **form** is generic code: a duration between named points, a share, a rate, a count, a
time-weighted level, a share of days. A **measure definition** is data under ``judge/measures/``:
a :class:`~wardsim_contracts.standard.MeasureSpec` (what a standard's figure must match field for
field) plus a **binding** that names the hospital — which units' cases, which kinds of place — and
the mechanism the measure depends on. The code names nothing of any hospital.

Everything is computed in one pass over the bundle's opening entries and then its log, without
holding the log in memory: a patient's cases are kept while the patient is in the hospital and
folded into the measures when they leave or the window closes.

Window rules (§4.3 of the plan). The measured period runs from the bundle's ``measuredFrom`` to its
``measuredTo``. A duration is counted for a case whose start falls in the window (``open_at_start:
excluded``) and whose stop falls in it too (``still_in_care: excluded``) unless the definition
says otherwise: ``counted-to-end`` counts a case still open at the end as lasting until then. A
level counts what was held from the window's start, whenever it began.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field
from wardsim_contracts.standard import MeasureSpec

DAY = 86400.0
SCALE = {"minutes": 60.0, "hours": 3600.0, "days": DAY}


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, frozen=True)


class Binding(_Model):
    """How a measure is found in this judge's hospital: data, never code."""

    #: Count only cases in these units (their points, their bookings). Empty: any unit.
    units: tuple[str, ...] = ()
    #: For a level: the kind of entity counted (``place``, or something held open, such as an
    #: ``intention``) and the statuses that count as held.
    entity: str = "place"
    held: tuple[str, ...] = ("held",)
    #: For a share: a case also counts in the numerator if it ended by one of these paths.
    numerator_paths: tuple[str, ...] = ()
    #: For a duration: cases whose booking starts before this time of day only (``07:45``).
    booked_before: str | None = None
    #: For a duration: the point whose time decides whether a case is in the window (the start,
    #: by default).
    anchor: str | None = None
    #: Count only cases that passed every one of these points.
    requires: tuple[str, ...] = ()
    #: For a count or a rate of a noted event: only those whose fields have these values.
    where: dict[str, str] = Field(default_factory=dict)
    #: Over a population sample (``entity: sample``): a patient counts in a share's numerator if
    #: their journey asks for one of these services, their needs have these values, and they
    #: arrived in these hours of the day (0-23) and on these weekdays (0 is Monday).
    numerator_services: tuple[str, ...] = ()
    numerator_needs: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    hours: tuple[int, ...] = ()
    weekdays: tuple[int, ...] = ()


class MeasureDefinition(_Model):
    name: str
    description: str
    spec: MeasureSpec
    binding: Binding = Field(default_factory=Binding)
    #: A mechanism of the bundle's ``mechanisms`` this measure depends on: absent, it is
    #: ``inactive``, never zero.
    mechanism: str | None = None
    #: ``outcome`` or ``guard``: which table the report puts it in.
    role: str = "outcome"
    #: Which way is the worse: ``higher``, ``lower`` or ``neither`` (0.10.1). Data, like the
    #: rest: a direction, never a target.
    worse: Literal["higher", "lower", "neither"] = "neither"


class Setting(_Model):
    """What this judge knows of the hospital it reads, beyond each measure."""

    #: The need that carries acuity: a cohort's ``needs`` on it reads the patient's acuity.
    acuity_need: str | None = None
    #: The population the patients are drawn from, in the words a standard's cohort uses.
    population: str = "adults"
    #: Over a population sample, which has no points: the needs that say a patient will pass a
    #: named point (``bed-requested`` -> ``{disposition: [admit, critical-care]}``).
    sample_points: dict[str, dict[str, tuple[str, ...]]] = Field(default_factory=dict)


class Definitions(_Model):
    setting: Setting = Field(default_factory=Setting)
    measures: tuple[MeasureDefinition, ...] = ()


def load_definitions(folder: Path) -> Definitions:
    """Every ``*.yaml`` under ``folder``, together: one setting, all their measures."""
    setting: Setting | None = None
    found: list[MeasureDefinition] = []
    for path in sorted(Path(folder).glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        one = Definitions.model_validate(data)
        if "setting" in data:
            if setting is not None and setting != one.setting:
                raise ValueError(f"{path}: a second, different setting")
            setting = one.setting
        found.extend(one.measures)
    names = [m.name for m in found]
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        raise ValueError(f"measures defined twice: {twice}")
    return Definitions(setting=setting or Setting(), measures=tuple(found))


@dataclass(frozen=True)
class Result:
    """A measure of one bundle: its value (``None`` if there was nothing to compute from) and the
    number of cases behind it."""

    value: float | None
    cases: int


# ------------------------------------------------------------------- one pass


@dataclass
class _Case:
    id: str
    unit: str = ""
    subject: str = ""
    booking: str | None = None
    path: str | None = None
    points: dict[str, float] = field(default_factory=dict)


@dataclass
class _Patient:
    id: str
    source: str = ""
    journey: str = ""
    acuity: str = ""
    needs: dict[str, Any] = field(default_factory=dict)
    points: dict[str, float] = field(default_factory=dict)
    cases: dict[str, _Case] = field(default_factory=dict)


@dataclass
class _Collector:
    definition: MeasureDefinition
    values: list[float] = field(default_factory=list)
    hits: int = 0
    total: int = 0
    by_day: dict[int, float] = field(default_factory=dict)


class Measurer:
    """Reads a run's entries once and takes every measure of ``definitions``."""

    def __init__(
        self,
        definitions: Definitions,
        window: tuple[float, float | None],
    ) -> None:
        self.setting = definitions.setting
        self.collect = [_Collector(d) for d in definitions.measures]
        self.t0, self.t1 = window
        self.end = self.t0
        self.patients: dict[str, _Patient] = {}
        self.cases: dict[str, _Case] = {}
        self.bookings: dict[str, dict[str, Any]] = {}
        # Levels: (entity kind, id) -> (kind of place or entity, unit, status); area per measure
        self.places: dict[tuple[str, str], tuple[str, str, str]] = {}
        self.tracked = {
            c.definition.binding.entity for c in self.collect if c.definition.spec.form == "level"
        }
        self.last = self.t0
        self.area: dict[int, float] = {}
        self.events: dict[int, int] = {}

    # --------------------------------------------------------------- reading

    def read(self, entries: Iterable[dict[str, Any]]) -> None:
        for entry in entries:
            if entry.get("kind") != "truth":
                continue
            t = float(entry["simTime"])
            if self.t1 is not None and t > self.t1:
                continue
            self.end = max(self.end, t)
            self._see(t, entry["payload"])

    def _see(self, t: float, p: dict[str, Any]) -> None:
        event = p.get("event")
        if event == "point":
            self._point(t, p)
            return
        if event is not None:
            self._note(t, str(event), p)
            return
        kind = p.get("entityKind")
        after = p.get("after")
        change = p.get("change")
        if kind == "patient":
            if after:
                patient = self.patients.setdefault(after["id"], _Patient(after["id"]))
                patient.source = str(after.get("source", ""))
                patient.journey = str(after.get("journey", ""))
                patient.acuity = str(after.get("acuity", "") or "")
                patient.needs = dict(after.get("needs") or {})
            elif change == "remove":
                gone = self.patients.pop(str(p.get("entityId")), None)
                if gone is not None:
                    self._fold(gone, closed=True)
        elif kind == "case" and after:
            case = self.cases.get(after["id"])
            if case is None:
                case = _Case(after["id"])
                self.cases[case.id] = case
                owner = self.patients.get(str(after.get("subject")))
                if owner is not None:
                    owner.cases[case.id] = case
            case.unit = str(after.get("unit", ""))
            case.subject = str(after.get("subject", ""))
            case.booking = after.get("booking") or case.booking
            case.path = after.get("path") or case.path
        elif kind == "case" and change == "remove":
            # Kept with its patient until the patient leaves: a cohort may ask what came after.
            case_id = str(p.get("entityId"))
            case = self.cases.pop(case_id, None)
            if case is not None and case.subject not in self.patients:
                self._fold_case(None, case, closed=True)
        elif kind == "booking" and after:
            self.bookings[after["id"]] = {
                "start": float(after.get("start") or 0.0),
                "status": after.get("status"),
                "service": after.get("service"),
                "unit": after.get("unit"),
            }
        elif kind in self.tracked and after:
            self._place(t, str(kind), after)
        elif kind in self.tracked and change == "remove":
            self._advance(t)
            self.places.pop((str(kind), str(p.get("entityId"))), None)

    def _point(self, t: float, p: dict[str, Any]) -> None:
        point = str(p["point"])
        subject = str(p.get("subject", ""))
        patient = self.patients.get(subject)
        if patient is not None:
            patient.points.setdefault(point, t)
        case_id = p.get("case")
        if case_id:
            case = self.cases.get(str(case_id))
            if case is None:
                case = _Case(str(case_id), unit=str(p.get("unit", "")), subject=subject)
                self.cases[case.id] = case
                if patient is not None:
                    patient.cases[case.id] = case
            case.points.setdefault(point, t)
        for c in self.collect:
            spec = c.definition.spec
            if spec.form in ("rate", "count") and spec.start == point and self._in(t):
                if self._unit_ok(c.definition, str(p.get("unit", ""))) and (
                    patient is None or self._cohort(c.definition, patient)
                ):
                    c.hits += 1

    def _note(self, t: float, event: str, p: dict[str, Any]) -> None:
        name = f"event:{event}"
        for c in self.collect:
            spec = c.definition.spec
            if spec.form in ("rate", "count") and spec.start == name and self._in(t):
                where = c.definition.binding.where
                if self._unit_ok(c.definition, str(p.get("unit", ""))) and all(
                    str(p.get(k)) == v for k, v in where.items()
                ):
                    c.hits += 1

    def _place(self, t: float, entity: str, after: dict[str, Any]) -> None:
        self._advance(t)
        self.places[(entity, str(after["id"]))] = (
            str(after.get("place_kind", entity)),
            str(after.get("unit", "")),
            str(after.get("status", "")),
        )

    def _advance(self, t: float) -> None:
        start = max(self.last, self.t0)
        if t > start:
            for i, c in enumerate(self.collect):
                if c.definition.spec.form == "level":
                    self.area[i] = self.area.get(i, 0.0) + self._held(c.definition) * (t - start)
        self.last = max(self.last, t)

    def _held(self, definition: MeasureDefinition) -> int:
        kind, entity = definition.spec.cohort.place_kind, definition.binding.entity
        return sum(
            1
            for (e, _), (k, unit, status) in self.places.items()
            if e == entity
            and k == kind
            and status in definition.binding.held
            and self._unit_ok(definition, unit)
        )

    def _places_of(self, definition: MeasureDefinition) -> int:
        kind, entity = definition.spec.cohort.place_kind, definition.binding.entity
        return sum(
            1
            for (e, _), (k, unit, _) in self.places.items()
            if e == entity and k == kind and self._unit_ok(definition, unit)
        )

    # --------------------------------------------------------------- deciding

    def _in(self, t: float) -> bool:
        return t >= self.t0 and (self.t1 is None or t <= self.t1)

    @staticmethod
    def _unit_ok(definition: MeasureDefinition, unit: str) -> bool:
        units = definition.binding.units
        return not units or unit in units

    def _cohort(self, definition: MeasureDefinition, patient: _Patient) -> bool:
        cohort = definition.spec.cohort
        if cohort.sources and patient.source not in cohort.sources and "any" not in cohort.sources:
            return False
        if any(point not in patient.points for point in cohort.passed):
            return False
        if any(point in patient.points for point in cohort.not_passed):
            return False
        for need, values in cohort.needs.items():
            have = (
                patient.acuity
                if need == self.setting.acuity_need
                else str(patient.needs.get(need, ""))
            )
            if have not in values:
                return False
        return True

    def _moment(self, case: _Case, name: str) -> float | None:
        if name.startswith("later:"):
            found = [self._moment(case, part) for part in name[6:].split("|")]
            if any(f is None for f in found):
                return None
            return max(f for f in found if f is not None)
        if name == "booked-start":
            booking = self.bookings.get(case.booking or "")
            return None if booking is None else float(booking["start"])
        return case.points.get(name)

    # ---------------------------------------------------------------- folding

    def _fold(self, patient: _Patient, *, closed: bool) -> None:
        for case in patient.cases.values():
            self._fold_case(patient, case, closed=closed)
        patient.cases.clear()

    def _fold_case(self, patient: _Patient | None, case: _Case, *, closed: bool) -> None:
        for c in self.collect:
            d = c.definition
            spec = d.spec
            if spec.form not in ("duration", "share", "day-share"):
                continue
            if not self._unit_ok(d, case.unit):
                continue
            if any(point not in case.points for point in d.binding.requires):
                continue
            if patient is None or not self._cohort(d, patient):
                if not (patient is None and not _narrows(spec)):
                    continue
            if spec.form == "day-share":
                self._day(c, case)
            elif spec.form == "share" and spec.booking_status:
                continue  # over bookings, at the end
            elif spec.form == "share" and spec.numerator:
                anchor = case.points.get(spec.start) if spec.start else _first(case.points)
                if anchor is None or not self._in(anchor):
                    continue
                c.total += 1
                passed = patient is not None and spec.numerator in patient.points
                passed = passed or spec.numerator in case.points
                if not passed and case.path in d.binding.numerator_paths:
                    passed = True
                c.hits += 1 if passed else 0
            else:
                self._duration(c, case, patient, closed=closed)

    def _duration(
        self, c: _Collector, case: _Case, patient: _Patient | None, *, closed: bool
    ) -> None:
        spec, binding = c.definition.spec, c.definition.binding
        assert spec.start and spec.stop
        start = self._moment(case, spec.start)
        if start is None:
            return
        if binding.booked_before is not None:
            booked = self._moment(case, "booked-start")
            if booked is None or booked % DAY >= _time_of_day(binding.booked_before):
                return
        anchor = self._moment(case, binding.anchor) if binding.anchor else start
        if anchor is None:
            return
        if anchor < self.t0:
            if spec.open_at_start != "counted-from-start":
                return
            start = max(start, self.t0)
        if self.t1 is not None and anchor > self.t1:
            return
        stop = self._moment(case, spec.stop)
        if stop is None and patient is not None and spec.stop in patient.points:
            # A clock that stops in a later case of the same patient: their first passing of
            # the point after the start.
            stop = patient.points[spec.stop]
        if stop is not None and stop < start:
            stop = None
        if stop is None or (self.t1 is not None and stop > self.t1):
            if spec.still_in_care != "counted-to-end" or closed:
                return
            stop = self.t1 if self.t1 is not None else self.end
        minutes = (stop - start) / SCALE.get(spec.unit, 1.0) if spec.form == "duration" else 0.0
        if spec.at_most is not None or spec.at_least is not None:
            length = (stop - start) / SCALE[str(spec.threshold_unit)]
            ok = (spec.at_most is None or length <= spec.at_most) and (
                spec.at_least is None or length >= spec.at_least
            )
            c.total += 1
            c.hits += 1 if ok else 0
            return
        c.values.append(minutes)

    def _day(self, c: _Collector, case: _Case) -> None:
        spec = c.definition.spec
        booked = self._moment(case, "booked-start")
        stop = self._moment(case, str(spec.stop))
        if booked is None or stop is None or not self._in(booked):
            return
        day = int(booked // DAY)
        c.by_day[day] = max(c.by_day.get(day, -math.inf), stop % DAY)

    # ------------------------------------------------------------------ results

    def results(self) -> dict[str, Result]:
        # Patients still in the hospital at the window's end: their cases fold as still in care.
        for patient in list(self.patients.values()):
            self._fold(patient, closed=False)
        end = self.t1 if self.t1 is not None else self.end
        self._advance(end)
        days = max((end - self.t0) / DAY, 1e-9)
        found: dict[str, Result] = {}
        for i, c in enumerate(self.collect):
            spec = c.definition.spec
            if spec.form == "duration" and spec.at_most is None and spec.at_least is None:
                found[c.definition.name] = _statistic(c.values, spec)
            elif spec.form == "share" and spec.booking_status:
                found[c.definition.name] = self._booking_share(c.definition)
            elif spec.form in ("share", "duration"):
                found[c.definition.name] = Result(c.hits / c.total if c.total else None, c.total)
            elif spec.form == "rate":
                found[c.definition.name] = Result(c.hits / days, c.hits)
            elif spec.form == "count":
                found[c.definition.name] = Result(float(c.hits), c.hits)
            elif spec.form == "level":
                span = max(end - self.t0, 1e-9)
                if spec.statistic == "count":
                    # The mean number held over the window, for things held open.
                    found[c.definition.name] = Result(
                        self.area.get(i, 0.0) / span, self._places_of(c.definition)
                    )
                    continue
                places = self._places_of(c.definition)
                value = self.area.get(i, 0.0) / span / places if places else None
                found[c.definition.name] = Result(value, places)
            elif spec.form == "day-share":
                limit = _time_of_day(str(spec.after_time_of_day))
                late = [latest > limit for latest in c.by_day.values()]
                found[c.definition.name] = Result(
                    sum(late) / len(late) if late else None, len(late)
                )
        return found

    def _booking_share(self, definition: MeasureDefinition) -> Result:
        spec = definition.spec
        chosen = [
            b
            for b in self.bookings.values()
            if self._in(float(b["start"]))
            and (spec.cohort.service is None or b["service"] == spec.cohort.service)
            and self._unit_ok(definition, str(b.get("unit") or ""))
        ]
        hits = sum(1 for b in chosen if b["status"] == spec.booking_status)
        return Result(hits / len(chosen) if chosen else None, len(chosen))


def _narrows(spec: MeasureSpec) -> bool:
    cohort = spec.cohort
    return bool(cohort.sources or cohort.passed or cohort.not_passed or cohort.needs)


def _first(points: dict[str, float]) -> float | None:
    return min(points.values()) if points else None


def _time_of_day(text: str) -> float:
    hours, minutes = text.split(":")
    return int(hours) * 3600.0 + int(minutes) * 60.0


def _statistic(values: list[float], spec: MeasureSpec) -> Result:
    if not values:
        return Result(None, 0)
    if spec.quantile is not None:
        ordered = sorted(values)
        position = spec.quantile * (len(ordered) - 1)
        low = math.floor(position)
        high = min(low + 1, len(ordered) - 1)
        value = ordered[low] + (ordered[high] - ordered[low]) * (position - low)
        return Result(value, len(values))
    if spec.statistic == "mean":
        return Result(statistics.fmean(values), len(values))
    return Result(statistics.median(values), len(values))


def measure_entries(
    entries: Iterator[dict[str, Any]],
    definitions: Definitions,
    window: tuple[float, float | None],
) -> dict[str, Result]:
    """Every measure of ``definitions`` over a run's entries (opening first, then the log)."""
    measurer = Measurer(definitions, window)
    measurer.read(entries)
    return measurer.results()
