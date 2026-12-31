# SPDX-License-Identifier: Apache-2.0
"""Scenario 5's measures, with the cases behind them (part 6, H125).

The right bed at the right time: the hours patients waited for one by every way to it, the beds
that stood idle meanwhile, who lay on a ward of another service, who was moved and what was lost
with them, and the beds kept for someone. Each case of a wait says when a bed was wanted, what was
asked about it and by whom, and how it ended.

The judge reads only the run's log. Which services find a bed, and which beds would do, is data in
``scenario-5.yaml``. A measure that cannot be computed is reported as ``missing``, with the reason.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator
from wardsim_contracts.scenario_judgement import CaseMoment

from ..bundles import Bundle
from ..casework import Casework
from . import Case, Measured, ScenarioData

HOUR, DAY = 3600.0, 86400.0
#: The beds a case of an idle bed names, the longest ready first; its detail counts them all.
BEDS_NAMED = 3
DEFINITION = Path(__file__).resolve().parent / "scenario-5.yaml"

DESCRIPTIONS = {
    "bed-wait": "Hours patients waited for a bed, by every way, those still waiting included",
    "bed-wait-long": "Waited longer for a bed than the hours the scenario names",
    "wait-emergency-to-ward": "Hours waited in the emergency department for a ward bed",
    "wait-recovery-to-ward": "Hours waited in recovery for a ward bed, once ready to leave it",
    "wait-home-to-ward": "Hours waited for a ward bed by patients coming from home",
    "wait-into-critical-care": "Hours waited for an intensive-care bed, from anywhere",
    "wait-out-of-critical-care": "Hours waited in intensive care for a ward bed, once ready to go",
    "wrong-ward-days": "Time patients lay on a ward of another service",
    "placed-on-wrong-ward": "Ward beds found that were on a ward of another service",
    "moves": "Patients moved from ward to ward because someone asked, for every 100 who came to a "
    "ward",
    "facts-lost-at-moves": "Things known of a patient that were not passed on as they moved",
    "usable-bed-idle": "Time a bed that was ready, with a nurse for it, stood empty while someone "
    "of its service waited",
    "kept-bed-hours": "Time beds were kept empty for someone who had not come yet",
    "kept-unused": "Beds kept for someone who did not come to them",
}
ASSUMED: frozenset[str] = frozenset()


class Route(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    service: str
    #: The beginning of the unit's name it is asked from; '' for nowhere; None for anywhere.
    from_: str | None = Field(alias="from")
    ready_step: str | None = None


class Beds(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    service: str
    kind: str
    need: str | None = None
    #: The need's value (``any`` where there is none) -> the beginning of the units' names.
    units: dict[str, str]


class Scenario(ScenarioData):
    """What the scenario's measures need to know of the hospital: data, never code."""

    long_wait_hours: float
    routes: dict[str, Route]
    beds: tuple[Beds, ...]
    ready_state: str
    found_event: str
    kept_event: str
    moved_event: str
    lost_event: str
    outside_event: str
    #: The services that are a stay on a ward: a hundred of them is what moves are counted by.
    stay_services: tuple[str, ...]
    #: The services that are a case's acts, and what each is, in words.
    acts: dict[str, str]

    @model_validator(mode="after")
    def _every_measure(self) -> Scenario:
        if set(self.measures) != set(DESCRIPTIONS):
            raise ValueError(
                f"the scenario's measures must be exactly {sorted(DESCRIPTIONS)}: "
                f"got {sorted(self.measures)}"
            )
        if not set(self.routes) <= set(DESCRIPTIONS):
            raise ValueError("every route is one of the measures")
        return self


def load_scenario(path: Path = DEFINITION) -> Scenario:
    return Scenario.model_validate(yaml.safe_load(path.read_text()))


@dataclass
class _Wait:
    """One search for a bed: whose, by which way, since when, and when it was had."""

    request: str
    subject: str
    route: str
    service: str
    since: float
    until: float | None = None
    #: The unit they waited in: '' for at home.
    origin: str = ""


@dataclass
class _Idle:
    """Beds that would do and patients who wait, counted as they change (one pool of beds)."""

    beds: set[str] = field(default_factory=set)
    waiting: set[str] = field(default_factory=set)
    since: float = 0.0
    seconds: float = 0.0
    #: Each time a bed became one that would do, or stopped being one: when, which, and which way.
    changes: list[tuple[float, str, bool]] = field(default_factory=list)

    def upto(self, t: float, start: float, close: float | None) -> None:
        until = t if close is None else min(t, close)
        spent = max(0.0, until - max(self.since, start))
        self.seconds += spent * min(len(self.beds), len(self.waiting))
        self.since = t

    def bed(self, t: float, place: str, usable: bool) -> None:
        (self.beds.add if usable else self.beds.discard)(place)
        self.changes.append((t, place, usable))

    def stood(self, since: float, until: float) -> tuple[float, float, dict[str, float]]:
        """Of a stretch of time: the seconds in which any bed would have done, when the first of
        them was, and those beds, each with when it became ready."""
        ready: dict[str, float] = {}
        met: dict[str, float] = {}
        seconds, first, last = 0.0, until, since
        for t, place, usable in (*self.changes, (until, "", False)):
            now = min(max(t, since), until)
            if ready and now > last:
                seconds += now - last
                first = min(first, last)
                met = {**ready, **met}
            last = now
            if t >= until:
                break
            if usable:
                ready[place] = t
            else:
                ready.pop(place, None)
        return seconds, first, met


class _Watch:
    """Everything the measures read, as the log goes by."""

    def __init__(self, scenario: Scenario, start: float, end: float | None) -> None:
        self.scenario, self.start, self.end = scenario, start, end
        self.work = Casework()
        self.waits: dict[str, _Wait] = {}
        self.needs: dict[str, dict[str, Any]] = {}
        self.outside: dict[str, float] = {}
        self.outside_spells: list[tuple[str, str, float, float | None]] = []
        self.wards: dict[str, str] = {}
        self.pools = {
            (beds.service, value): _Idle() for beds in scenario.beds for value in beds.units
        }
        self.kept: dict[str, float] = {}
        self.kept_seconds = 0.0
        self.unused: list[Case] = []
        self.moved: list[Case] = []
        self.lost: list[Case] = []
        self.placed_outside: list[Case] = []
        self.found = 0
        self.stays = 0
        #: The bed each search found, by its case; and when a patient last left each bed.
        self.bed_of: dict[str, str] = {}
        self.left: dict[str, list[float]] = {}
        self._lain_in: set[str] = set()
        self._ready_at: dict[tuple[str, str], float] = {}
        self._ready_steps = {r.ready_step for r in scenario.routes.values() if r.ready_step}
        self._stay_started: set[str] = set()

    def inside(self, t: float) -> bool:
        return self.start <= t and (self.end is None or t <= self.end)

    # ------------------------------------------------------------------ seeing the log

    def see(self, entry: dict[str, Any]) -> float:
        t = float(entry.get("simTime", 0.0))
        self.work.see(entry)
        p = entry.get("payload")
        if not isinstance(p, dict):
            return t
        kind, after = p.get("entityKind"), p.get("after")
        if after:
            if kind == "patient":
                self._patient(after, t)
            elif kind == "place":
                self._place(str(p.get("entityId")), after, t)
            elif kind == "request":
                self._request(str(p.get("entityId")), after, t)
            elif kind == "step" and after.get("name") in self._ready_steps:
                self._step(after)
        elif event := p.get("event"):
            self._event(str(event), p, t)
        return t

    def _patient(self, after: dict[str, Any], t: float) -> None:
        who = str(after.get("id"))
        self.needs[who] = after.get("needs") or {}
        unit = after.get("outside") if after.get("status") != "departed" else None
        if unit and after.get("unit") == unit:
            if who not in self.outside:
                self.outside[who] = t
                self.wards[who] = str(unit)
        elif who in self.outside:
            self._no_longer_outside(who, t)

    def _no_longer_outside(self, who: str, t: float | None) -> None:
        self.outside_spells.append((who, self.wards[who], self.outside.pop(who), t))

    def _place(self, place: str, after: dict[str, Any], t: float) -> None:
        owner = str(after.get("owner") or "")
        case = self.work._cases.get(owner)
        if case is not None and case.subject != place:  # whoever cleans it does not lie in it
            self._lain_in.add(place)
        elif place in self._lain_in:
            self._lain_in.discard(place)
            self.left.setdefault(place, []).append(t)
        usable = (
            after.get("status") == "free"
            and after.get("state") == self.scenario.ready_state
            and after.get("staffed", True)
        )
        for beds in self.scenario.beds:
            if after.get("place_kind") != beds.kind:
                continue
            if owner.startswith("reserved:"):
                self.kept.setdefault(place, t)
            elif place in self.kept:
                self._no_longer_kept(place, t)
            for value, prefix in beds.units.items():
                pool = self.pools[beds.service, value]
                if str(after.get("unit")).startswith(prefix) and usable != (place in pool.beds):
                    pool.upto(t, self.start, self.end)
                    pool.bed(t, place, bool(usable))

    def _no_longer_kept(self, place: str, t: float) -> None:
        since = self.kept.pop(place)
        until = t if self.end is None else min(t, self.end)
        self.kept_seconds += max(0.0, until - max(since, self.start))

    def _pool_of(self, wait: _Wait) -> _Idle | None:
        for beds in self.scenario.beds:
            if beds.service == wait.service:
                value = str(self.needs.get(wait.subject, {}).get(beds.need)) if beds.need else "any"
                return self.pools.get((beds.service, value))
        return None

    def _request(self, rid: str, after: dict[str, Any], t: float) -> None:
        if (
            after.get("service") in self.scenario.stay_services
            and after.get("case")
            and rid not in self._stay_started
        ):
            self._stay_started.add(rid)
            self.stays += self.inside(t)
        wait = self.waits.get(rid)
        if wait is None:
            route = self._route(after)
            if route is None or after.get("closed") is not None:
                return
            wait = self.waits[rid] = _Wait(
                rid,
                str(after.get("subject")),
                route,
                str(after.get("service")),
                float(after.get("opened") or t),
                origin=str(after.get("from_unit") or ""),
            )
            if self.scenario.routes[route].ready_step is None and (pool := self._pool_of(wait)):
                pool.upto(t, self.start, self.end)
                pool.waiting.add(rid)
        if after.get("closed") is not None and wait.until is None:
            wait.until = float(after["closed"])
            if pool := self._pool_of(wait):
                pool.upto(t, self.start, self.end)
                pool.waiting.discard(rid)
            if not after.get("outcome") and self.inside(wait.until):
                self.found += self.scenario.routes[wait.route].service in self._ward_services()

    def _ward_services(self) -> set[str]:
        return {b.service for b in self.scenario.beds if b.need}

    def _route(self, after: dict[str, Any]) -> str | None:
        origin = str(after.get("from_unit") or "")
        for name, route in self.scenario.routes.items():
            if route.service != after.get("service"):
                continue
            if route.from_ is None or (
                origin.startswith(route.from_) if route.from_ else not origin
            ):
                return name
        return None

    def _step(self, after: dict[str, Any]) -> None:
        """A patient is ready to leave where they waited for a bed asked for earlier."""
        if after.get("finished") is None:
            return
        case = self.work._cases.get(str(after.get("case")))
        if case is None:
            return
        at = float(after["finished"])
        if self._ready_at.setdefault((case.subject, str(after["name"])), at) != at:
            return
        for wait in self.waits.values():
            if (
                wait.subject == case.subject
                and wait.until is None
                and self.scenario.routes[wait.route].ready_step == after["name"]
                and (pool := self._pool_of(wait)) is not None
            ):
                pool.upto(at, self.start, self.end)
                pool.waiting.add(wait.request)

    def _event(self, event: str, p: dict[str, Any], t: float) -> None:
        if event == self.scenario.found_event:
            self.bed_of[str(p.get("case"))] = str(p.get("place"))
        if not self.inside(t):
            return
        s, who = self.scenario, str(p.get("subject", ""))
        if event == s.kept_event and p.get("how") != "taken":
            kept = float(p.get("seconds") or 0.0) / HOUR
            self.unused.append(Case(who, t, f"{p.get('place')}, kept {kept:.1f} h"))
        elif event == s.moved_event and p.get("by"):
            self.moved.append(Case(who, t, f"{p.get('from_place')} to {p.get('place')}"))
        elif event == s.lost_event and p.get("how") == "move":
            self.lost.append(Case(who, t, str(p.get("fact") or "")))
        elif event == s.outside_event:
            self.placed_outside.append(Case(who, t, str(p.get("unit") or "")))

    def close(self, t: float) -> float:
        close = self.end if self.end is not None else t
        for pool in self.pools.values():
            pool.upto(close, self.start, self.end)
        for place in list(self.kept):
            self._no_longer_kept(place, close)
        for who in list(self.outside):
            self._no_longer_outside(who, None)
        return close

    # ----------------------------------------------------------------------- the waits

    def hours(self, wait: _Wait, close: float) -> tuple[float, float] | None:
        """A wait's own length up to the period's end, and its part within the period. None: it
        was over before they were ready, or before the period."""
        since = wait.since
        if step := self.scenario.routes[wait.route].ready_step:
            ready = self._ready_at.get((wait.subject, step))
            if ready is None:
                return None if wait.until is None or wait.until < self.start else (0.0, 0.0)
            since = max(since, ready)
        until = min(wait.until if wait.until is not None else close, close)
        if since > close or until < self.start:
            return None
        return max(0.0, until - since) / HOUR, max(0.0, until - max(since, self.start)) / HOUR


def measure(
    entries: Iterable[dict[str, Any]],
    scenario: Scenario,
    window: tuple[float, float | None] = (0.0, None),
    mechanisms: Iterable[str] = (),
) -> list[Measured]:
    """Scenario 5's measures over one run's entries — its opening state, then its log — within
    the measured window."""
    start, end = window
    unit_of = {name: data.unit for name, data in scenario.measures.items()}
    if off := [m for m in scenario.mechanisms if m not in set(mechanisms)]:
        reason = f"the run has no office that finds every bed (mechanism '{off[0]}' is off)"
        return [
            Measured(name, desc, None, unit_of[name], status="missing", reason=reason)
            for name, desc in DESCRIPTIONS.items()
        ]
    watch = _Watch(scenario, start, end)
    last = start
    for entry in entries:
        last = max(last, watch.see(entry))
    close = watch.close(last)

    total = 0.0
    by_route = dict.fromkeys(scenario.routes, 0.0)
    cases: dict[str, list[Case]] = {name: [] for name in DESCRIPTIONS}
    searches = 0
    for wait in sorted(watch.waits.values(), key=lambda w: (w.since, w.request)):
        found = watch.hours(wait, close)
        if found is None:
            continue
        length, within = found
        searches += 1
        total += within
        by_route[wait.route] += within
        if within > 0:
            case = _story(watch, wait, length, close)
            cases[wait.route].append(case)
            cases["bed-wait"].append(case)
            if length > scenario.long_wait_hours:
                cases["bed-wait-long"].append(case)
            if (idle := _idle(watch, wait, case, within, close)) is not None:
                cases["usable-bed-idle"].append(idle)
    outside = 0.0
    for who, ward, since, until in sorted(watch.outside_spells, key=lambda x: (x[2], x[0])):
        spent = min(close, until if until is not None else close) - max(start, since)
        if spent > 0:
            outside += spent
            cases["wrong-ward-days"].append(Case(who, since, f"{ward}, {spent / HOUR:.1f} h"))
    cases["placed-on-wrong-ward"] = watch.placed_outside
    cases["moves"], cases["facts-lost-at-moves"] = watch.moved, watch.lost
    cases["kept-unused"] = watch.unused
    values: dict[str, float | None] = {
        "bed-wait": total,
        "bed-wait-long": len(cases["bed-wait-long"]) / searches if searches else None,
        **by_route,
        "wrong-ward-days": outside / DAY,
        "placed-on-wrong-ward": len(watch.placed_outside) / watch.found if watch.found else None,
        "moves": 100.0 * len(watch.moved) / watch.stays if watch.stays else None,
        "facts-lost-at-moves": float(len(watch.lost)),
        "usable-bed-idle": sum(p.seconds for p in watch.pools.values()) / HOUR,
        "kept-bed-hours": watch.kept_seconds / HOUR,
        "kept-unused": float(len(watch.unused)),
    }
    reasons = {
        "bed-wait-long": "no bed was asked for in the period",
        "placed-on-wrong-ward": "no ward bed was found in the period",
        "moves": "nobody came to a ward in the period",
    }
    return [
        Measured(
            name,
            description,
            values[name],
            unit_of[name],
            cases[name],
            status="missing" if values[name] is None else "measured",
            reason=reasons.get(name, "") if values[name] is None else "",
            assumed=name in ASSUMED,
        )
        for name, description in DESCRIPTIONS.items()
    ]


def _story(watch: _Watch, wait: _Wait, length: float, close: float) -> Case:
    over = wait.until is not None and wait.until <= close
    until = wait.until if over and wait.until is not None else close
    acts = tuple(
        watch.work.act(r, watch.scenario.acts[r.service])
        for r in watch.work.requests_for(wait.subject, watch.scenario.acts)
        if wait.since <= r.opened <= until
    )
    request = watch.work.requests[wait.request]
    ended = "a bed was kept for them" if not request.outcome else "the search was ended"
    bed = watch.bed_of.get(str(request.case)) if over and not request.outcome else None
    asked = CaseMoment(at=wait.since, kind="bed-asked", what="asked for in the record")
    left = [t for t in watch.left.get(bed or "", ()) if t <= until]
    was_left = CaseMoment(
        at=left[-1], kind="bed-left", what=f"{bed} last left", reference=_location(bed)
    ) if left else None  # fmt: skip
    where = f"waiting in {wait.origin}" if wait.origin else "waiting at home"
    return Case(
        wait.subject,
        wait.since,
        f"{length:.1f} h" + ("" if over else ", still waiting"),
        trouble_began=CaseMoment(
            at=until - length * HOUR,
            kind="bed-wanted",
            what=f"a bed wanted, {where}",
            reference=_location(wait.origin),
        ),
        record_held=tuple(sorted((m for m in (asked, was_left) if m), key=lambda m: m.at)),
        acts=acts,
        ended=CaseMoment(
            at=until,
            kind="bed-found",
            what=f"{ended}: {bed}" if bed else ended,
            reference=_location(bed),
        )
        if over
        else CaseMoment(at=close, kind="open", what="still waiting when the period ended"),
    )


def _idle(watch: _Watch, wait: _Wait, case: Case, within: float, close: float) -> Case | None:
    """The part of a wait in which a bed that would do stood ready, and which beds they were."""
    pool = watch._pool_of(wait)
    if pool is None:
        return None
    until = min(wait.until if wait.until is not None else close, close)
    seconds, first, beds = pool.stood(until - within * HOUR, until)
    if seconds <= 0:
        return None
    longest = sorted(beds.items(), key=lambda b: (b[1], b[0]))
    others = f" and {len(longest) - 1} more" if len(longest) > 1 else ""
    return replace(
        case,
        at=first,
        detail=f"{seconds / HOUR:.1f} h with a bed ready: {longest[0][0]}{others}",
        record_held=tuple(
            CaseMoment(at=t, kind="bed-ready", what=f"{b} ready", reference=_location(b))
            for b, t in longest[:BEDS_NAMED]
        ),
    )


def _location(place: str | None) -> str | None:
    """A place or a unit as the record refers to it."""
    return "Location/" + re.sub(r"[^A-Za-z0-9\-.]", "-", place) if place else None


def measure_bundle(bundle: Bundle, scenario: Scenario) -> list[Measured]:
    i = bundle.identity
    return measure(bundle.entries(), scenario, (i.measured_from, i.measured_to), i.mechanisms)
