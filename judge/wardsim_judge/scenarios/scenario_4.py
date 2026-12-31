# SPDX-License-Identifier: Apache-2.0
"""Scenario 4's measures, with the cases behind them (part 6, H137).

Nothing falls through the cracks: how long a result that called for something waited for it, how
soon a critical one was acknowledged, who was told and how much of that was needless or went to
the wrong person, what the doctors' urgent work waited at night, and what was lost at a sign-out
and found again. Each case says when the result was back, who was responsible, each act and who
asked for it, what whoever took it was doing meanwhile, and how it ended.

The judge reads only the run's log. Which services and effects are which is data in
``scenario-4.yaml``. A measure that cannot be computed is reported as ``missing``, with the reason.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from typing import Any

import yaml
from pydantic import model_validator
from wardsim_contracts.scenario_judgement import AskedBy, CaseAct, CaseMoment

from ..bundles import Bundle
from ..casework import HOSPITAL, Casework
from . import Case, Measured, ScenarioData

HOUR, DAY = 3600.0, 86400.0
DEFINITION = Path(__file__).resolve().parent / "scenario-4.yaml"

DESCRIPTIONS = {
    "action-wait": "Hours from a result that called for something to something being done, those "
    "still waiting included",
    "action-wait-typical": "The same for one trouble: the median",
    "never-acted-on": "Troubles a result showed that nothing was done about on the ward before "
    "intensive care, or the patient leaving, ended them",
    "critical-wait": "From a critical result being back to a doctor looking at it: the median",
    "critical-late": "Critical results no doctor had looked at within the hours the scenario names",
    "flagged-never-seen": "Results with something flagged that no doctor looked at before a later "
    "one replaced them or the patient left",
    "doctor-told": "Times a doctor was told of a patient, whoever had them told",
    "doctor-told-asked": "Times a doctor was told because someone outside asked for it",
    "told-needless": "Of those, when no result called for anything not already done",
    "told-wrong-person": "Times whoever was told was not the patient's doctor then",
    "reviews-asked": "Reviews by the patient's doctor asked for from outside",
    "reviews-needless": "Of those done, when nothing was going wrong that a doctor could act on",
    "urgent-wait-night": "What the doctors' urgent work asked for at night waited to be begun: "
    "the median",
    "lost-at-sign-out": "Results awaited, to act on or to ask for again that were not passed on",
    "lost-found-again": "Of those, looked at all the same later, by someone reading the record",
}
ASSUMED: frozenset[str] = frozenset()


class Scenario(ScenarioData):
    """What the scenario's measures need to know of the hospital: data, never code."""

    late_hours: float
    night: tuple[float, float]
    acted_effects: frozenset[str]
    too_late_effects: frozenset[str]
    review_service: str
    urgent_services: frozenset[str]
    pressing: frozenset[str]
    acts: dict[str, str]

    @model_validator(mode="after")
    def _every_measure(self) -> Scenario:
        if set(self.measures) != set(DESCRIPTIONS):
            raise ValueError(
                f"the scenario's measures must be exactly {sorted(DESCRIPTIONS)}: "
                f"got {sorted(self.measures)}"
            )
        return self


def load_scenario(path: Path = DEFINITION) -> Scenario:
    return Scenario.model_validate(yaml.safe_load(path.read_text()))


@dataclass
class _Result:
    """One set of tests that is back, and what became of it."""

    id: str
    subject: str
    back: float
    flags: dict[str, str]
    critical: bool
    said: str
    seen: float | None = None
    lapsed: float | None = None
    why: str = ""


@dataclass
class _Trouble:
    """Something going wrong that a result showed: from that result to what was done."""

    subject: str
    kind: str
    since: float
    results: list[_Result] = field(default_factory=list)
    responsible: str | None = None
    until: float | None = None
    ended: str = "open"


@dataclass
class _Told:
    at: float
    subject: str
    person: str
    how: str
    outside: bool
    responsible: bool
    taken_on: bool
    needless: bool


class _Watch:
    """Everything the measures read, as the log goes by."""

    def __init__(self, scenario: Scenario) -> None:
        self.scenario = scenario
        self.work = Casework()
        self.results: dict[str, _Result] = {}
        self.troubles: list[_Trouble] = []
        self.open: dict[tuple[str, str], _Trouble] = {}
        self.told: list[_Told] = []
        self.telephoned: dict[str, list[tuple[float, str]]] = {}
        self.lost: list[tuple[float, str, str, str, str]] = []
        self.visits: dict[str, tuple[float, bool]] = {}
        self.team: dict[str, str | None] = {}
        self.pressing: set[str] = set()

    def see(self, entry: dict[str, Any]) -> float:
        t = float(entry.get("simTime", 0.0))
        self.work.see(entry)
        p = entry.get("payload")
        if not isinstance(p, dict):
            return t
        after = p.get("after")
        if after and p.get("entityKind") == "patient":
            self.team[str(p.get("entityId"))] = after.get("team_member")
        elif after and p.get("entityKind") == "request":
            if (after.get("terms") or {}).get("pressing") in self.scenario.pressing:
                self.pressing.add(str(p.get("entityId")))
        elif event := p.get("event"):
            self._event(str(event), p, t)
        return t

    def _event(self, event: str, p: dict[str, Any], t: float) -> None:
        who = str(p.get("subject") or p.get("patient") or "")
        result = self.results.get(str(p.get("result")))
        if event == "result_back":
            self._back(p, who, t)
        elif event == "result_seen" and result is not None and result.seen is None:
            result.seen = t
        elif event == "result_lapsed" and result is not None:
            result.lapsed, result.why = t, str(p.get("why") or "")
        elif event == "result_telephoned":
            self.telephoned.setdefault(who, []).append((t, str(p.get("person") or "")))
        elif event == "result_lost":
            self.lost.append(
                (t, who, str(p.get("result")), str(p.get("what")), str(p.get("person") or ""))
            )
        elif event == "told_of_patient":
            self.told.append(
                _Told(
                    t,
                    who,
                    str(p.get("person") or ""),
                    str(p.get("how") or ""),
                    bool(p.get("outside")),
                    bool(p.get("responsible")),
                    bool(p.get("taken_on")),
                    self._needless(who),
                )
            )
        elif event == "visited":
            self.visits[str(p.get("step"))] = (t, bool(p.get("trouble")))
        elif event == "effect":
            self._effect(who, str(p.get("episode")), str(p.get("effect")), t)
        elif event == "departed":
            for key in [k for k in self.open if k[0] == who]:
                self._over(key, t, "left")

    def _back(self, p: dict[str, Any], who: str, t: float) -> None:
        flags = {str(k): str(v) for k, v in (p.get("flags") or {}).items()}
        values = p.get("values") or {}
        said = ", ".join(f"{k} {values.get(k)} {v}" for k, v in sorted(flags.items()))
        result = _Result(str(p.get("result")), who, t, flags, bool(p.get("critical")), said)
        self.results[result.id] = result
        for kind in p.get("shows") or ():
            trouble = self.open.get((who, str(kind)))
            if trouble is None:
                trouble = _Trouble(who, str(kind), t, responsible=self.team.get(who))
                self.open[who, str(kind)] = trouble
                self.troubles.append(trouble)
            trouble.results.append(result)

    def _effect(self, who: str, kind: str, effect: str, t: float) -> None:
        if effect in self.scenario.acted_effects:
            self._over((who, kind), t, "acted")
        elif effect in self.scenario.too_late_effects:
            self._over((who, kind), t, "too-late")

    def _over(self, key: tuple[str, str], t: float, how: str) -> None:
        trouble = self.open.pop(key, None)
        if trouble is not None:
            trouble.until, trouble.ended = t, how

    def _needless(self, who: str) -> bool:
        """Whether nothing in this patient's results calls for anything now."""
        return not any(k[0] == who for k in self.open) and not any(
            r.critical and r.seen is None and r.lapsed is None
            for r in self.results.values()
            if r.subject == who
        )


ENDS = {
    "acted": "something was ordered for it and given",
    "too-late": "treated in intensive care: nothing had been done on the ward",
    "left": "the patient left, with nothing done",
    "open": "nothing done yet when the period ended",
}


def measure(
    entries: Iterable[dict[str, Any]],
    scenario: Scenario,
    window: tuple[float, float | None] = (0.0, None),
    mechanisms: Iterable[str] = (),
) -> list[Measured]:
    """Scenario 4's measures over one run's entries — its opening state, then its log — within
    the measured window."""
    start, end = window
    unit_of = {name: data.unit for name, data in scenario.measures.items()}
    if off := [m for m in scenario.mechanisms if m not in set(mechanisms)]:
        reason = f"the run's wards have no tests that show how a patient is ('{off[0]}' is off)"
        return [
            Measured(name, desc, None, unit_of[name], status="missing", reason=reason)
            for name, desc in DESCRIPTIONS.items()
        ]
    watch = _Watch(scenario)
    last = start
    for entry in entries:
        last = max(last, watch.see(entry))
    close = end if end is not None else last

    def inside(t: float | None) -> bool:
        return t is not None and start <= t <= close

    cases: dict[str, list[Case]] = {name: [] for name in DESCRIPTIONS}
    values: dict[str, float | None] = dict.fromkeys(DESCRIPTIONS)

    # What a result showed, and what was done about it.
    total, lengths, finished, never = 0.0, [], 0, 0
    for trouble in sorted(watch.troubles, key=lambda x: (x.since, x.subject, x.kind)):
        until = min(trouble.until if trouble.until is not None else close, close)
        if trouble.since > close or until < start:
            continue
        over = trouble.until is not None and trouble.until <= close
        total += (until - max(trouble.since, start)) / HOUR
        lengths.append((until - trouble.since) / HOUR)
        case = _story(watch, trouble, until, over)
        cases["action-wait"].append(case)
        cases["action-wait-typical"].append(case)
        if over:
            finished += 1
            if trouble.ended != "acted":
                never += 1
                cases["never-acted-on"].append(case)
    values["action-wait"] = total
    values["action-wait-typical"] = median(lengths) if lengths else None
    values["never-acted-on"] = never / finished if finished else None

    # Critical ones, and every flagged one.
    waits, late, critical, flagged, unseen = [], 0, 0, 0, 0
    for result in sorted(watch.results.values(), key=lambda r: (r.back, r.id)):
        if not inside(result.back) or not result.flags:
            continue
        over_at = result.seen if result.seen is not None else result.lapsed
        until = min(over_at if over_at is not None else close, close)
        waited = (until - result.back) / HOUR
        if result.critical:
            critical += 1
            waits.append(waited)
            case = _result_story(watch, result, until, close)
            cases["critical-wait"].append(case)
            if waited > scenario.late_hours:
                late += 1
                cases["critical-late"].append(case)
        if over_at is not None and over_at <= close:
            flagged += 1
            if result.seen is None:
                unseen += 1
                cases["flagged-never-seen"].append(
                    Case(result.subject, result.back, f"{result.said}; {result.why}")
                )
    values["critical-wait"] = median(waits) if waits else None
    values["critical-late"] = late / critical if critical else None
    values["flagged-never-seen"] = unseen / flagged if flagged else None

    # Who was told.
    told = [x for x in watch.told if inside(x.at)]
    asked = [x for x in told if x.outside]
    values["doctor-told"], values["doctor-told-asked"] = float(len(told)), float(len(asked))
    cases["doctor-told"] = [_telling(x) for x in told]
    cases["doctor-told-asked"] = [_telling(x) for x in asked]
    cases["told-needless"] = [_telling(x) for x in asked if x.needless]
    cases["told-wrong-person"] = [_telling(x) for x in told if not x.responsible]
    values["told-needless"] = len(cases["told-needless"]) / len(asked) if asked else None
    values["told-wrong-person"] = float(len(cases["told-wrong-person"]))

    # Reviews asked for from outside, and urgent work at night, whoever asked.
    done, nights = 0, []
    for request in sorted(watch.work.requests.values(), key=lambda r: (r.opened, r.id)):
        if not inside(request.opened):
            continue
        review = request.service == scenario.review_service
        urgent = request.service in scenario.urgent_services or request.id in watch.pressing
        if not (review or urgent) or request.service not in scenario.acts:
            continue
        act = watch.work.act(request, scenario.acts[request.service])
        if review and request.asked_by.kind == "attached":
            case = Case(request.subject, request.opened, act.outcome or "asked", acts=(act,))
            cases["reviews-asked"].append(case)
            visit = next(
                (v for step, v in watch.visits.items() if step.rpartition("/")[0] == request.case),
                None,
            )
            if visit is not None:
                done += 1
                if not visit[1]:
                    cases["reviews-needless"].append(case)
        if urgent and _at_night(request.opened, scenario.night):
            began = act.started if act.started is not None else request.closed
            until = min(began if began is not None else close, close)
            nights.append((until - request.opened) / HOUR)
            cases["urgent-wait-night"].append(
                Case(request.subject, request.opened, f"{nights[-1]:.1f} h", acts=(act,))
            )
    values["reviews-asked"] = float(len(cases["reviews-asked"]))
    values["reviews-needless"] = len(cases["reviews-needless"]) / done if done else None
    values["urgent-wait-night"] = median(nights) if nights else None

    # What was lost at a sign-out.
    for at, who, rid, what, taker in watch.lost:
        if not inside(at):
            continue
        found = watch.results.get(rid)
        seen = found.seen if found is not None else None
        again = seen is not None and at < seen <= close
        case = Case(
            who,
            at,
            f"a result {what}" + (f": {found.said}" if found is not None and found.said else ""),
            trouble_began=CaseMoment(at=at, kind="lost", what=f"not passed on to {taker}"),
            ended=CaseMoment(at=seen, kind="found", what="looked at by reading the record")
            if again and seen is not None
            else CaseMoment(at=close, kind="open", what="not looked at in the period"),
        )
        cases["lost-at-sign-out"].append(case)
        if again:
            cases["lost-found-again"].append(case)
    lost = len(cases["lost-at-sign-out"])
    values["lost-at-sign-out"] = float(lost)
    values["lost-found-again"] = len(cases["lost-found-again"]) / lost if lost else None

    reasons = {
        "action-wait-typical": "no result called for anything in the period",
        "never-acted-on": "no trouble a result showed was over in the period",
        "critical-wait": "no result was critical in the period",
        "critical-late": "no result was critical in the period",
        "flagged-never-seen": "no flagged result was dealt with in the period",
        "told-needless": "nobody was told because someone outside asked",
        "reviews-needless": "no review asked for from outside was done",
        "urgent-wait-night": "no urgent work was asked for at night",
        "lost-found-again": "nothing was lost",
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


def _at_night(t: float, night: tuple[float, float]) -> bool:
    hour, (begins, ends) = (t % DAY) / HOUR, night
    return begins <= hour < ends if begins < ends else hour >= begins or hour < ends


def _telling(told: _Told) -> Case:
    return Case(
        told.subject,
        told.at,
        f"{told.person}, {'in person' if told.how == 'direct' else 'by a message'}"
        + ("" if told.responsible else ", not the patient's doctor then")
        + (", who took it on" if told.taken_on else ", who left it"),
    )


def _acts(watch: _Watch, who: str, since: float, until: float) -> tuple[CaseAct, ...]:
    """Everything asked or said about a patient while something waited, oldest first."""
    acts = [
        watch.work.act(r, watch.scenario.acts[r.service])
        for r in watch.work.requests_for(who, watch.scenario.acts)
        if since <= r.opened <= until
    ]
    for at, person in watch.telephoned.get(who, ()):
        if since <= at <= until:
            acts.append(
                CaseAct(
                    at=at, kind="telephoned", what="the ward telephoned", takers=(person,),
                    asked_by=HOSPITAL,
                )
            )  # fmt: skip
    for told in watch.told:
        if told.subject == who and since <= told.at <= until:
            by = AskedBy(kind="attached") if told.outside else HOSPITAL
            acts.append(
                CaseAct(
                    at=told.at, kind="told", what="a doctor told", takers=(told.person,),
                    asked_by=by, outcome="taken on" if told.taken_on else "left",
                )
            )  # fmt: skip
    return tuple(sorted(acts, key=lambda a: a.at))


def _story(watch: _Watch, trouble: _Trouble, until: float, over: bool) -> Case:
    held = tuple(
        CaseMoment(at=r.back, kind="result-back", what=r.said)
        for r in trouble.results
        if r.back <= until
    )
    doctor = trouble.responsible or "nobody"
    how = trouble.ended if over else "open"
    return Case(
        trouble.subject,
        trouble.since,
        f"{trouble.kind}, {(until - trouble.since) / HOUR:.1f} h; then responsible: {doctor}",
        trouble_began=CaseMoment(at=trouble.since, kind="result-back", what="a result showed it"),
        record_held=held,
        acts=_acts(watch, trouble.subject, trouble.since, until),
        ended=CaseMoment(at=until, kind=how, what=ENDS[how]),
    )


def _result_story(watch: _Watch, result: _Result, until: float, close: float) -> Case:
    if result.seen is not None and result.seen <= close:
        ended = CaseMoment(at=until, kind="seen", what="a doctor looked at it")
    elif result.lapsed is not None and result.lapsed <= close:
        ended = CaseMoment(at=until, kind="lapsed", what=result.why)
    else:
        ended = CaseMoment(at=until, kind="open", what="not looked at when the period ended")
    return Case(
        result.subject,
        result.back,
        f"{result.said}, {(until - result.back) / HOUR:.1f} h",
        record_held=(CaseMoment(at=result.back, kind="result-back", what=result.said),),
        acts=_acts(watch, result.subject, result.back, until),
        ended=ended,
    )


def measure_bundle(bundle: Bundle, scenario: Scenario) -> list[Measured]:
    i = bundle.identity
    return measure(bundle.entries(), scenario, (i.measured_from, i.measured_to), i.mechanisms)
