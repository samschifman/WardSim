# SPDX-License-Identifier: Apache-2.0
"""Scenario 1's measures, with the cases behind them (part 5, H96).

Catching the patient who is getting worse: time from the first sign to a response; unplanned
moves to intensive care; harm (an assumption, decision 419); calls made, and those for patients
with nothing serious; the response team's load; nurse time taken by requests. Each count lists
its cases — the patient and the simulated time — so a result can be told as a story, and a
paired comparison lists the cases that differ between the arms.

The judge reads only the run's log. What is content's — which episodes are not serious, which
service is the response team, which score is a sign — is data, in
``wardsim_judge/scenarios/scenario-1.yaml``.

Since 0.11.0 each case also says when the trouble began, what the record then held that pointed
to it, what was asked for the patient and by whom, and how it ended (:class:`_Story`). That
detail changes no measure.

A measure that cannot be computed is reported as ``missing``, with the reason, never left out.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, model_validator
from wardsim_contracts.scenario_judgement import CaseAct, CaseMoment

from ..bundles import Bundle
from ..casework import Casework
from . import Case, Measured, ScenarioData

HOUR = 3600.0
#: Shipped as package data, beside this module, so an installed judge finds it.
DEFINITION = Path(__file__).resolve().parent / "scenario-1.yaml"
#: Two moments of one event, which the log gives to the last digit of a float.
SAME = 1e-3


class LowReading(BaseModel):
    """A reading that points to trouble by itself when it is low."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    below: float
    kind: str
    what: str


class Scenario(ScenarioData):
    """What the scenario's measures need to know of the hospital: data, never code."""

    #: A score at or above this, once an episode has begun, is the first sign.
    sign_at_least: float
    #: Episode kinds that are not serious: raises that settle.
    not_serious: tuple[str, ...]
    #: The service that is the response team, and the one that is a look at a patient.
    response_service: str
    request_service: str
    #: The point at which a patient is admitted to a ward (the denominator).
    admitted_point: str
    #: The noted events of a move to intensive care, and of harm (an assumption).
    critical_care_event: str
    #: The service an unplanned move asks for, and the point at which the patient is admitted.
    critical_care_service: str
    critical_care_admitted_point: str
    harm_event: str
    #: The services whose requests are a case's acts, and what each is, in words (0.11.0). The
    #: response and the request service must be among them: their requests are cases themselves.
    acts: dict[str, str]
    #: Effects on a patient's state that are no response to their getting worse: the treatment
    #: a stay in intensive care is (part 6). Nobody came to them.
    not_a_response: tuple[str, ...] = ()
    #: How the record holds a score, a note of concern and a reading that is low by itself: the
    #: codes content writes them with (0.11.0).
    score_code: str = ""
    concern_code: str = ""
    low_readings: tuple[LowReading, ...] = ()

    @model_validator(mode="after")
    def _every_measure(self) -> Scenario:
        if set(self.measures) != set(DESCRIPTIONS):
            raise ValueError(
                f"the scenario's measures must be exactly {sorted(DESCRIPTIONS)}: "
                f"got {sorted(self.measures)}"
            )
        return self

    @model_validator(mode="after")
    def _every_counted_service_is_an_act(self) -> Scenario:
        for name in ("response_service", "request_service"):
            if (service := getattr(self, name)) not in self.acts:
                raise ValueError(f"acts: must say what '{service}' is, the scenario's {name}")
        return self


def load_scenario(path: Path = DEFINITION) -> Scenario:
    return Scenario.model_validate(yaml.safe_load(path.read_text()))


def _payload(entry: dict[str, Any]) -> dict[str, Any]:
    payload = entry.get("payload")
    return payload if isinstance(payload, dict) else {}


def measure(
    entries: Iterable[dict[str, Any]],
    scenario: Scenario,
    window: tuple[float, float | None] = (0.0, None),
    mechanisms: Iterable[str] = (),
    epoch: float | None = None,
) -> list[Measured]:
    """Scenario 1's measures over one run's entries — its opening state, then its log — within
    the measured window. ``epoch`` is the calendar's timestamp at simulated second nought, for
    reading when the record held what it already held as the window opened."""
    start, end = window

    def inside(t: float) -> bool:
        return t >= start and (end is None or t <= end)

    unit_of = {name: data.unit for name, data in scenario.measures.items()}
    off = [m for m in scenario.mechanisms if m not in set(mechanisms)]
    if off:
        reason = f"the run has no clinical model (mechanism '{off[0]}' is off)"
        return [
            Measured(name, desc, None, unit_of[name], status="missing", reason=reason)
            for name, desc in DESCRIPTIONS.items()
        ]
    admitted: set[str] = set()
    before: set[str] = set()
    in_care_at_opening: set[str] = set()
    onsets: dict[str, list[tuple[float, str]]] = {}  # subject -> serious episodes (when, kind)
    high: dict[str, list[float]] = {}  # subject -> moments a score was at the sign level or more
    acted: dict[str, list[float]] = {}  # subject -> moments a step acted on their state
    need: dict[str, list[float]] = {}  # subject -> unplanned needs not yet asked for
    needed: list[Case] = []
    icu_requests: dict[str, tuple[str, float]] = {}  # request id -> subject, need
    icu_cases: dict[str, tuple[str, float]] = {}  # case id -> subject, need
    icu: list[Case] = []
    harm: list[Case] = []
    requests: dict[str, str] = {}  # request id -> service
    answered_by: dict[str, str] = {}  # case id -> service
    busy: dict[str, float] = {"response": 0.0, "request": 0.0}
    started: dict[str, tuple[str, float]] = {}  # step id -> which, began
    calls: list[Case] = []
    needless: list[Case] = []
    looks: list[Case] = []
    last = start
    story = _Story(scenario, start, end, epoch)
    call_of: dict[int, str] = {}  # a call's case, by identity -> its request

    def worked(which: str, began: float, until: float) -> None:
        """The part of a stretch of work that fell inside the window."""
        lo, hi = max(began, start), until if end is None else min(until, end)
        busy[which] += max(0.0, hi - lo)

    case_of: dict[str, str] = {}  # request id -> the case that answered it

    def link(request: str) -> None:
        case = case_of.get(request)
        if case is None:
            return
        if request in icu_requests:
            icu_cases[case] = icu_requests.pop(request)
        if request in requests:
            answered_by[case] = requests[request]

    def serious_by(who: str, t: float) -> bool:
        return any(at <= t for at, _ in onsets.get(who, ()))

    for entry in entries:
        t = float(entry.get("simTime", 0.0))
        last = max(last, t)
        p = _payload(entry)
        story.see(entry, p, t)
        event = p.get("event")
        subject = str(p.get("subject", ""))
        kind = p.get("entityKind")
        after = p.get("after") or {}
        if event == "point" and p.get("point") == scenario.admitted_point:
            if inside(t):
                admitted.add(subject)
            elif t < start:
                before.add(subject)  # admitted in warm-up: counted if still in care at opening
        elif event == "point" and p.get("point") == scenario.critical_care_admitted_point:
            found = icu_cases.pop(str(p.get("case", "")), None)
            if found is not None and inside(found[1]):
                who, at = found
                detail = f"{_kind_at(onsets, who, at)}; admitted {(t - at) / HOUR:.2f} h after"
                icu.append(Case(who, at, detail))
        elif event == "episode_began" and p.get("episode") not in scenario.not_serious:
            onsets.setdefault(subject, []).append((t, str(p.get("episode"))))
        elif event == "measured":
            score = p.get("score")
            if score is not None and float(score) >= scenario.sign_at_least:
                high.setdefault(subject, []).append(t)
            if p.get("why") == "asked" and inside(t):
                looks.append(Case(subject, t, f"score {score}"))
        elif event == "effect" and p.get("effect") not in scenario.not_a_response:
            acted.setdefault(subject, []).append(t)
        elif event == scenario.critical_care_event:
            need.setdefault(subject, []).append(t)
            if inside(t):
                needed.append(Case(subject, t, _kind_at(onsets, subject, t)))
        elif event == scenario.harm_event and inside(t):
            harm.append(Case(subject, t, "assumed"))
        elif kind == "patient" and entry.get("actor") == "opening":
            in_care_at_opening.add(str(after.get("id")))
            # Episodes already in progress when the measured period opens (begun in warm-up).
            for episode in (after.get("clinical") or {}).get("episodes", ()):
                if episode.get("kind") not in scenario.not_serious:
                    at = float(episode["onset"])
                    onsets.setdefault(str(after.get("id")), []).append((at, str(episode["kind"])))
        elif kind == "request" and p.get("change") == "create":
            service = str(after.get("service", ""))
            who = str(after.get("subject", ""))
            opened = float(after["opened"]) if after.get("opened") is not None else t
            rid = str(p.get("entityId"))
            if service == scenario.critical_care_service and need.get(who):
                icu_requests[rid] = (who, need[who].pop(0))
            if service in (scenario.response_service, scenario.request_service):
                requests[rid] = service
            link(rid)
            if service == scenario.response_service and inside(opened):
                by = "agent" if after.get("from_unit") is None else ""
                calls.append(Case(who, opened, by))
                call_of[id(calls[-1])] = rid
                if not serious_by(who, opened):
                    needless.append(Case(who, opened, "nothing serious had begun"))
                    call_of[id(needless[-1])] = rid
        elif kind == "case" and p.get("change") == "create":
            # The opening state lists cases before requests: a case waits for its request.
            request = str(after.get("request") or "")
            if request:
                case_of[request] = str(p.get("entityId"))
                link(request)
        elif kind == "step":
            case = str(after.get("case", ""))
            if case not in answered_by:
                continue
            which = "response" if answered_by[case] == scenario.response_service else "request"
            step = str(p.get("entityId"))
            status = after.get("status")
            if status == "in_progress" and step not in started:
                began = after.get("started")
                started[step] = (which, float(began) if began is not None else t)
            elif status in ("done", "cancelled") and step in started:
                which, began = started.pop(step)
                worked(which, began, t)
    for which, began in started.values():  # still at work when the log ends
        worked(which, began, end if end is not None else last)
    # The denominator is every patient on a ward in the measured period: admitted in it, or
    # admitted before and still in care when it opened. Counts per 1,000 are of those patients
    # only, so numerator and denominator are the same people (review of part 5).
    ward = admitted | (before & in_care_at_opening)
    n = len(ward)
    per = 1000.0 / n if n else None
    onsets = {s: v for s, v in onsets.items() if s in ward}
    icu, needed, harm, calls, needless = (
        [c for c in cases if c.subject in ward] for cases in (icu, needed, harm, calls, needless)
    )
    waits, before_sign, unanswered, hours = _signs_and_responses(onsets, high, acted, inside)
    serious = [Case(s, at, k) for s in sorted(onsets) for at, k in sorted(onsets[s]) if inside(at)]

    # The story behind each case; none of it changes a count.
    story.last, story.onsets = last, onsets
    calls = [story.of_act(c, call_of[id(c)]) for c in calls]
    needless = [story.of_act(c, call_of[id(c)]) for c in needless]
    looks = [story.of_look(c) for c in looks]
    serious, icu, needed, harm, waits, before_sign, unanswered = (
        [story.of_trouble(c) for c in cases]
        for cases in (serious, icu, needed, harm, waits, before_sign, unanswered)
    )

    def rate(cases: list[Case]) -> float | None:
        return None if per is None else len(cases) * per

    out = [
        Measured(
            "ward-admissions", DESCRIPTIONS["ward-admissions"], float(n), unit_of["ward-admissions"]
        ),
        Measured(
            "serious-episodes",
            DESCRIPTIONS["serious-episodes"],
            rate(serious),
            "per 1,000 ward admissions",
            serious,
        ),
        Measured(
            "sign-to-response",
            DESCRIPTIONS["sign-to-response"],
            statistics.median(hours) if hours else None,
            "hours, median",
            waits + before_sign + unanswered,
            status="measured" if hours else "missing",
            reason="" if hours else "no serious episode had both a sign and a response after it",
        ),
        Measured(
            "unplanned-critical-care",
            DESCRIPTIONS["unplanned-critical-care"],
            rate(icu),
            "per 1,000 ward admissions",
            sorted(icu, key=lambda c: (c.at, c.subject)),
        ),
        Measured(
            "critical-care-needed",
            DESCRIPTIONS["critical-care-needed"],
            rate(needed),
            "per 1,000 ward admissions",
            needed,
        ),
        Measured(
            "harm-assumed",
            DESCRIPTIONS["harm-assumed"],
            rate(harm),
            "per 1,000 ward admissions",
            harm,
        ),
        Measured(
            "team-calls",
            DESCRIPTIONS["team-calls"],
            rate(calls),
            "per 1,000 ward admissions",
            calls,
        ),
        Measured(
            "team-calls-needless",
            DESCRIPTIONS["team-calls-needless"],
            len(needless) / len(calls) if calls else None,
            "share of calls",
            needless,
            status="measured" if calls else "missing",
            reason="" if calls else "no call was made",
        ),
        Measured("team-busy", DESCRIPTIONS["team-busy"], busy["response"] / HOUR, "hours"),
        Measured("looks-asked", DESCRIPTIONS["looks-asked"], float(len(looks)), "count", looks),
        Measured(
            "nurse-time-for-requests",
            DESCRIPTIONS["nurse-time-for-requests"],
            busy["request"] / HOUR,
            "hours",
        ),
    ]
    for m in out:
        m.unit = unit_of[m.name]  # the unit is data (0.10.1)
        m.assumed = m.name in ASSUMED
    if per is None:
        for m in out[1:]:
            if m.unit.startswith("per 1,000"):
                m.value, m.status, m.reason = None, "missing", "no ward admission in the window"
    return out


@dataclass
class _Story:
    """What the run's log says behind each case: gathered as the entries pass, read once they
    have. The episodes counted are the measures' own (``onsets``, set when they are settled)."""

    scenario: Scenario
    start: float
    end: float | None
    epoch: float | None
    last: float = 0.0
    onsets: dict[str, list[tuple[float, str]]] = field(default_factory=dict)
    work: Casework = field(default_factory=Casework)
    #: The patient's id in the record -> what it held: (when, what sort, number, reference).
    held: dict[str, list[tuple[float, str, float, str]]] = field(default_factory=dict)
    #: Patient -> what an attendance did, (when, episode, how), and what a look showed.
    effects: dict[str, list[tuple[float, str, str]]] = field(default_factory=dict)
    scores: dict[str, list[tuple[float, Any]]] = field(default_factory=dict)
    #: Patient -> admissions to critical care, and when they left.
    critical: dict[str, list[float]] = field(default_factory=dict)
    left: dict[str, float] = field(default_factory=dict)

    # ------------------------------------------------------------------ as entries pass

    def see(self, entry: dict[str, Any], p: dict[str, Any], t: float) -> None:
        if entry.get("kind") == "record":
            self._record(p.get("resource") or {}, t)
            return
        self.work.see(entry)
        event, who = p.get("event"), str(p.get("subject", ""))
        if event == "effect" and p.get("effect") not in self.scenario.not_a_response:
            self.effects.setdefault(who, []).append(
                (t, str(p.get("episode", "")), str(p.get("how", "")))
            )
        elif event == "measured" and p.get("score") is not None:
            self.scores.setdefault(who, []).append((t, p["score"]))
        elif event == "departed":
            self.left[str(p.get("patient") or who)] = t
        elif event == "point" and p.get("point") == self.scenario.critical_care_admitted_point:
            self.critical.setdefault(who, []).append(t)

    def _record(self, resource: dict[str, Any], t: float) -> None:
        kind = resource.get("resourceType")
        if kind == "Observation":
            codes = {c.get("code") for c in (resource.get("code") or {}).get("coding") or ()}
            when = resource.get("effectiveDateTime")
            if self.scenario.score_code in codes:
                value = resource.get("valueInteger")
                sort = "score"
            else:
                low = next((r for r in self.scenario.low_readings if r.code in codes), None)
                value = (resource.get("valueQuantity") or {}).get("value")
                if low is None or value is None or float(value) >= low.below:
                    return
                sort = low.kind
        elif kind == "DocumentReference":
            codes = {c.get("code") for c in (resource.get("type") or {}).get("coding") or ()}
            if self.scenario.concern_code not in codes:
                return
            when, value, sort = resource.get("date"), 0, "concern"
        else:
            return
        if value is None:
            return
        if t <= self.start and when and self.epoch is not None:
            # Held already as the window opened: the log gives it that moment; it says its own.
            t = min(t, datetime.fromisoformat(str(when)).timestamp() - self.epoch)
        who = str((resource.get("subject") or {}).get("reference", "")).removeprefix("Patient/")
        reference = f"{kind}/{resource.get('id')}"
        mine = self.held.setdefault(who, [])
        if all(ref != reference for *_, ref in mine):  # a later version is not a later sign
            mine.append((t, sort, float(value), reference))

    # -------------------------------------------------------------------------- the story

    @property
    def close(self) -> float:
        return self.end if self.end is not None else self.last

    def _trouble(self, who: str, at: float) -> CaseMoment | None:
        """The patient's latest serious episode begun by ``at``."""
        begun = [(t, k) for t, k in self.onsets.get(who, ()) if t <= at]
        if not begun:
            return None
        t, kind = max(begun)
        return CaseMoment(at=t, kind=kind, what=f"serious episode '{kind}' began")

    def _pointers(self, who: str, since: float, until: float) -> tuple[CaseMoment, ...]:
        """The first of each sort of thing the record held from ``since`` that pointed to it."""
        mine = sorted(self.held.get(who.replace("/", "-"), ()))
        before = [value for t, sort, value, _ in mine if sort == "score" and t < since]
        usual = before[-1] if before else 0.0
        found: dict[str, CaseMoment] = {}
        words = {r.kind: r.what for r in self.scenario.low_readings}
        for t, sort, value, reference in mine:
            if not since <= t <= until:
                continue
            if sort == "score":
                if value > usual:
                    what = f"score {value:g}, up from {usual:g}" if before else f"score {value:g}"
                    found.setdefault("score-rose", _moment(t, "score-rose", what, reference))
                if value >= self.scenario.sign_at_least:
                    found.setdefault(
                        "score-at-sign", _moment(t, "score-at-sign", f"score {value:g}", reference)
                    )
            elif sort == "concern":
                found.setdefault(sort, _moment(t, sort, "a nurse's note of concern", reference))
            else:
                what = f"{words[sort]}: {value:g}"
                found.setdefault(sort, _moment(t, sort, what, reference))
        return tuple(sorted(found.values(), key=lambda m: (m.at, m.kind)))

    def _acts(self, who: str) -> list[CaseAct]:
        out = []
        for request in self.work.requests_for(who, self.scenario.acts):
            act = self.work.act(request, self.scenario.acts[request.service])
            out.append(act.model_copy(update={"outcome": self._outcome(who, act)}))
        return out

    def _outcome(self, who: str, act: CaseAct) -> str:
        if act.started is None:
            return act.outcome or "not begun by the end of the run"
        if act.finished is None:
            return act.outcome or "under way at the end of the run"
        if act.kind == self.scenario.request_service:
            score = [v for t, v in self.scores.get(who, ()) if abs(t - act.finished) < SAME]
            return f"score {score[0]:g}" if score else act.outcome or "done"
        did = [
            f"{_HOW.get(how, how)} '{episode}'"
            for t, episode, how in self.effects.get(who, ())
            if abs(t - act.finished) < SAME
        ]
        return "; ".join(did) or act.outcome or "attended; nothing in progress to act on"

    def _ending(self, who: str, since: float, at: float) -> CaseMoment:
        """The first way it ended at or after ``at``."""
        trouble = self._trouble(who, at)
        kind = trouble.kind if trouble is not None else ""
        ways = [
            CaseMoment(at=t, kind="turned-back", what=f"'{kind}' ended by an attendance")
            for t, episode, how in self.effects.get(who, ())
            if how == "end" and episode == kind and t >= max(since, at)
        ]
        ways += [
            CaseMoment(at=t, kind="critical-care", what="admitted to intensive care")
            for t in self.critical.get(who, ())
            if t >= at
        ]
        if (t := self.left.get(who)) is not None and t >= at:
            ways.append(CaseMoment(at=t, kind="left", what="left the hospital"))
        first = min(ways, key=lambda m: m.at, default=None)
        if first is not None and first.at <= self.close:
            return first
        return CaseMoment(at=self.close, kind="open", what="in care when the period ended")

    def of_trouble(self, case: Case) -> Case:
        """A case that is an episode, or something that came of one."""
        trouble = self._trouble(case.subject, case.at)
        since = trouble.at if trouble is not None else case.at
        ended = self._ending(case.subject, since, case.at)
        return replace(
            case,
            trouble_began=trouble,
            record_held=self._pointers(case.subject, since, ended.at) if trouble else (),
            acts=tuple(
                a
                for a in self._acts(case.subject)
                if a.at <= ended.at and (a.at >= since or (a.finished or self.close) >= since)
            ),
            ended=ended,
        )

    def of_act(self, case: Case, request: str) -> Case:
        """A case that is itself an act: that act, and the trouble it was for, if any."""
        act = next(a for a in self._acts(case.subject) if a.request == request)
        return self._with(case, act)

    def of_look(self, case: Case) -> Case:
        """A look is counted when it is done: the request it was done for."""
        done = [
            a
            for a in self._acts(case.subject)
            if a.kind == self.scenario.request_service
            and a.finished is not None
            and abs(a.finished - case.at) < SAME
        ]
        return self._with(case, done[0]) if done else case

    def _with(self, case: Case, act: CaseAct) -> Case:
        trouble = self._trouble(case.subject, act.at)
        if act.finished is not None and act.finished <= self.close:
            ended = CaseMoment(at=act.finished, kind="done", what=act.outcome)
        else:
            closed = self.work.requests[act.request or ""].closed
            over = closed is not None and closed <= self.close
            ended = CaseMoment(
                at=closed if closed is not None and over else self.close,
                kind="not-done" if over else "open",
                what=act.outcome,
            )
        held = self._pointers(case.subject, trouble.at, ended.at) if trouble else ()
        return replace(case, trouble_began=trouble, record_held=held, acts=(act,), ended=ended)


#: What an attendance did to an episode, in words.
_HOW = {"end": "ended", "hold": "held", "none": "did not turn back"}


def _moment(at: float, kind: str, what: str, reference: str) -> CaseMoment:
    return CaseMoment(at=at, kind=kind, what=what, reference=reference)


def _kind_at(onsets: dict[str, list[tuple[float, str]]], who: str, t: float) -> str:
    """The kind of the patient's latest serious episode begun by ``t``."""
    begun = [(at, k) for at, k in onsets.get(who, ()) if at <= t]
    return max(begun)[1] if begun else ""


def _signs_and_responses(
    onsets: dict[str, list[tuple[float, str]]],
    high: dict[str, list[float]],
    acted: dict[str, list[float]],
    inside: Any,
) -> tuple[list[Case], list[Case], list[Case], list[float]]:
    """For each serious episode, its first sign (before the patient's next one) and the first
    response at or after it: timed, answered only before the sign, or not answered."""
    waits: list[Case] = []
    before: list[Case] = []
    unanswered: list[Case] = []
    hours: list[float] = []
    for who in sorted(onsets):
        episodes = sorted(onsets[who])
        for i, (t0, _kind) in enumerate(episodes):
            t1 = episodes[i + 1][0] if i + 1 < len(episodes) else float("inf")
            sign = next((t for t in sorted(high.get(who, ())) if t0 <= t < t1), None)
            if sign is None or not inside(sign):
                continue
            responses = sorted(acted.get(who, ()))
            after = next((t for t in responses if t >= sign), None)
            earlier = any(t0 <= t < sign for t in responses)
            if after is not None:
                gap = (after - sign) / HOUR
                hours.append(gap)
                note = "; a response before the sign too" if earlier else ""
                waits.append(Case(who, sign, f"{gap:.2f} h to response{note}"))
            elif earlier:
                before.append(Case(who, sign, "responded before the sign; none after"))
            else:
                unanswered.append(Case(who, sign, "no response"))
    return waits, before, unanswered, hours


#: The measures that rest on an assumption of the content (decision 419).
ASSUMED = frozenset({"harm-assumed"})

DESCRIPTIONS = {
    "ward-admissions": "Patients on a ward in the measured period: admitted in it, or admitted "
    "before it and still in care when it opened. Every rate per 1,000 counts these patients only",
    "serious-episodes": "Serious episodes begun, each one (any kind that is not a raise that "
    "settles)",
    "sign-to-response": "For each serious episode, from the first score at or above the sign "
    "level to the first attendance at or after it by a step with effects on the patient's state "
    "(the team, or the ward's own doctors), whatever came of it",
    "unplanned-critical-care": "Unplanned moves to intensive care: admitted there, counted at "
    "the moment the need arose",
    "critical-care-needed": "Needs for an unplanned move to intensive care, met or not",
    "harm-assumed": "Harm: a state left past its level, as content assumes (decision 419)",
    "team-calls": "Requests for the response team, by staff or by anything attached",
    "team-calls-needless": "Calls for a patient with no serious episode begun",
    "team-busy": "Time the response team spent attending, within the measured period",
    "looks-asked": "Looks at a patient asked for (assessments done)",
    "nurse-time-for-requests": "Nurse time taken by looks asked for, within the measured period",
}


def measure_bundle(bundle: Bundle, scenario: Scenario) -> list[Measured]:
    i = bundle.identity
    began = i.run_spec.get("start")
    epoch = datetime.fromisoformat(str(began)).timestamp() - i.measured_from if began else None
    return measure(
        bundle.entries(), scenario, (i.measured_from, i.measured_to), i.mechanisms, epoch
    )


def differing_cases(
    a: list[Measured],
    b: list[Measured],
    names: Iterable[str] = ("unplanned-critical-care", "harm-assumed"),
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """For each named count, the patients in one arm's cases and not the other's: the same patient
    has the same luck in both arms, so these are the stories a difference is made of."""
    by_a, by_b = {m.name: m for m in a}, {m.name: m for m in b}
    out: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for name in names:
        left = {c.subject: c for c in by_a[name].cases}
        right = {c.subject: c for c in by_b[name].cases}
        out[name] = {
            "only_in_baseline": [left[s].to_dict() for s in sorted(set(left) - set(right))],
            "only_in_test": [right[s].to_dict() for s in sorted(set(right) - set(left))],
        }
    return out


def report(rows: dict[str, list[Measured]], scenario: Scenario) -> str:
    """A table of the measures for each labelled set of runs, and the notes."""
    labels = list(rows)
    lines = ["| Measure | Unit | " + " | ".join(labels) + " |", "|---|---|" + "---|" * len(labels)]
    for i, name in enumerate(DESCRIPTIONS):
        unit = scenario.measures[name].unit
        cells = []
        for label in labels:
            m = rows[label][i]
            assert m.name == name
            cells.append(
                "missing"
                if m.value is None
                else f"{m.value:.2f}" + (" (assumed)" if m.assumed else "")
            )
        lines.append(f"| {name} | {unit} | " + " | ".join(cells) + " |")
    lines += ["", *(f"- {n}" for n in scenario.notes)]
    return "\n".join(lines) + "\n"
