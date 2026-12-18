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
A measure that cannot be computed is reported as ``missing``, with the reason, never left out.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict

from .bundles import Bundle

HOUR = 3600.0
#: Shipped as package data, beside this module, so an installed judge finds it.
DEFINITION = Path(__file__).resolve().parent / "scenarios" / "scenario-1.yaml"


class Scenario(BaseModel):
    """What the scenario's measures need to know of the hospital: data, never code."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    description: str = ""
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
    #: Notes every report of these measures carries.
    notes: tuple[str, ...] = ()


def load_scenario(path: Path = DEFINITION) -> Scenario:
    return Scenario.model_validate(yaml.safe_load(path.read_text()))


@dataclass(frozen=True)
class Case:
    """One case behind a count: whose, when (simulated seconds), and what."""

    subject: str
    at: float
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"subject": self.subject, "at": self.at, "detail": self.detail}


@dataclass
class Measured:
    name: str
    description: str
    value: float | None
    unit: str
    cases: list[Case] = field(default_factory=list)
    status: str = "measured"
    reason: str = ""
    assumed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "value": self.value,
            "unit": self.unit,
            "status": self.status,
            "reason": self.reason,
            "assumed": self.assumed,
            "cases": [c.to_dict() for c in self.cases],
        }


def _payload(entry: dict[str, Any]) -> dict[str, Any]:
    payload = entry.get("payload")
    return payload if isinstance(payload, dict) else {}


def measure(
    entries: Iterable[dict[str, Any]],
    scenario: Scenario,
    window: tuple[float, float | None] = (0.0, None),
    mechanisms: Iterable[str] = (),
) -> list[Measured]:
    """Scenario 1's measures over one run's entries — its opening state, then its log — within
    the measured window."""
    start, end = window

    def inside(t: float) -> bool:
        return t >= start and (end is None or t <= end)

    if "clinical" not in set(mechanisms):
        reason = "the run has no clinical model (mechanism 'clinical' is off)"
        return [
            Measured(name, desc, None, unit, status="missing", reason=reason)
            for name, desc, unit in _NAMES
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
        elif event == "effect":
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
                if not serious_by(who, opened):
                    needless.append(Case(who, opened, "nothing serious had begun"))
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

    def rate(cases: list[Case]) -> float | None:
        return None if per is None else len(cases) * per

    out = [
        Measured("ward-admissions", _DESC["ward-admissions"], float(n), "count"),
        Measured(
            "serious-episodes",
            _DESC["serious-episodes"],
            rate(serious),
            "per 1,000 ward admissions",
            serious,
        ),
        Measured(
            "sign-to-response",
            _DESC["sign-to-response"],
            statistics.median(hours) if hours else None,
            "hours, median",
            waits + before_sign + unanswered,
            status="measured" if hours else "missing",
            reason="" if hours else "no serious episode had both a sign and a response after it",
        ),
        Measured(
            "unplanned-critical-care",
            _DESC["unplanned-critical-care"],
            rate(icu),
            "per 1,000 ward admissions",
            sorted(icu, key=lambda c: (c.at, c.subject)),
        ),
        Measured(
            "critical-care-needed",
            _DESC["critical-care-needed"],
            rate(needed),
            "per 1,000 ward admissions",
            needed,
        ),
        Measured(
            "harm-assumed",
            _DESC["harm-assumed"],
            rate(harm),
            "per 1,000 ward admissions",
            harm,
            assumed=True,
        ),
        Measured(
            "team-calls", _DESC["team-calls"], rate(calls), "per 1,000 ward admissions", calls
        ),
        Measured(
            "team-calls-needless",
            _DESC["team-calls-needless"],
            len(needless) / len(calls) if calls else None,
            "share of calls",
            needless,
            status="measured" if calls else "missing",
            reason="" if calls else "no call was made",
        ),
        Measured("team-busy", _DESC["team-busy"], busy["response"] / HOUR, "hours"),
        Measured("looks-asked", _DESC["looks-asked"], float(len(looks)), "count", looks),
        Measured(
            "nurse-time-for-requests",
            _DESC["nurse-time-for-requests"],
            busy["request"] / HOUR,
            "hours",
        ),
    ]
    if per is None:
        for m in out[1:]:
            if m.unit.startswith("per 1,000"):
                m.value, m.status, m.reason = None, "missing", "no ward admission in the window"
    return out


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


_DESC = {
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
_UNITS = {
    "ward-admissions": "count",
    "serious-episodes": "per 1,000 ward admissions",
    "sign-to-response": "hours, median",
    "unplanned-critical-care": "per 1,000 ward admissions",
    "critical-care-needed": "per 1,000 ward admissions",
    "harm-assumed": "per 1,000 ward admissions",
    "team-calls": "per 1,000 ward admissions",
    "team-calls-needless": "share of calls",
    "team-busy": "hours",
    "looks-asked": "count",
    "nurse-time-for-requests": "hours",
}
_NAMES = [(n, _DESC[n], _UNITS[n]) for n in _DESC]


def measure_bundle(bundle: Bundle, scenario: Scenario) -> list[Measured]:
    i = bundle.identity
    return measure(bundle.entries(), scenario, (i.measured_from, i.measured_to), i.mechanisms)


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
    for i, (name, _desc, unit) in enumerate(_NAMES):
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


def scenario_report(baseline: Path, run: Path | None = None) -> tuple[dict[str, Any], str]:
    """Scenario 1's measures for a run set (its index), or for a pair seed by seed: the mean of
    each measure over the seeds, every seed's cases, and, for a pair, the cases that differ."""
    from .bundles import open_bundle
    from .judging import DEMONSTRATION_NOTE, JudgingError
    from .pairs import check_pair, load_index

    scenario = load_scenario()
    # Repeats of a seed are not averaged here: refused, never silently cut to the first.
    for index_path in (baseline, *([run] if run is not None else [])):
        repeats = load_index(index_path).repeats().items()
        repeated = sorted(seed for seed, paths in repeats if len(paths) > 1)
        if repeated:
            raise JudgingError(
                f"{index_path}: seeds {repeated} have repeats; scenario 1's measures take one run "
                "per seed (judge repeats with judge-pair)"
            )
    # A pair is judged only if the two run sets are alike but for their declared difference,
    # seed for seed, as every paired judgement is (pairs.check_pair): never over whichever seeds
    # each side happens to hold.
    if run is None:
        index = load_index(baseline)
        bundles = {"baseline": [open_bundle(Path(p)) for _, p in sorted(index.bundles().items())]}
    else:
        _kind, base, test = check_pair(load_index(baseline), load_index(run))
        bundles = {"baseline": base, "test": test}
    by_seed: dict[str, dict[int, list[Measured]]] = {}
    demonstration = False
    for label, found_bundles in bundles.items():
        by_seed[label] = {}
        for bundle in found_bundles:
            demonstration = demonstration or "demonstration" in bundle.identity.mechanisms
            by_seed[label][bundle.identity.seed] = measure_bundle(bundle, scenario)
    means: dict[str, list[Measured]] = {}
    for label, seeds in by_seed.items():
        rows = list(seeds.values())
        if not rows:
            continue
        merged = []
        for i, first in enumerate(rows[0]):
            values = [v for r in rows if (v := r[i].value) is not None]
            merged.append(
                Measured(
                    first.name,
                    first.description,
                    statistics.mean(values) if values else None,
                    first.unit,
                    status="measured" if values else "missing",
                    reason="" if values else first.reason,
                    assumed=first.assumed,
                )
            )
        means[f"{label} (mean of {len(rows)} seeds)"] = merged
    found: dict[str, Any] = {
        "scenario": "scenario-1",
        "notes": list(scenario.notes) + ([DEMONSTRATION_NOTE] if demonstration else []),
        "sides": {
            label: {str(seed): [m.to_dict() for m in ms] for seed, ms in seeds.items()}
            for label, seeds in by_seed.items()
        },
    }
    if "test" in by_seed:
        found["differing"] = {
            str(seed): differing_cases(by_seed["baseline"][seed], by_seed["test"][seed])
            for seed in sorted(by_seed["baseline"])
        }
    text = report(means, scenario)
    if demonstration:
        text += f"- {DEMONSTRATION_NOTE}\n"
    return found, text
