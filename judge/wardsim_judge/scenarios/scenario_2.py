# SPDX-License-Identifier: Apache-2.0
"""Scenario 2's measures, with the cases behind them (part 6, H114).

Getting patients home when they are ready: from fit to gone, the beds that took, who left with
signs out of their limits or care still to do, who came back, the wait downstairs for a ward bed,
and the staff time asked for. Each case says when the patient became fit, when the record said so,
what stood in the way with who asked for it, and how it ended.

The judge reads only the run's log. Which services stand in the way, and what the simulator calls
each event, is data in ``scenario-2.yaml``. A measure that cannot be computed is reported as
``missing``, with the reason.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import model_validator
from wardsim_contracts.scenario_judgement import CaseAct, CaseMoment

from ..bundles import Bundle
from ..casework import Casework
from . import Case, Measured, ScenarioData

HOUR, DAY = 3600.0, 86400.0
DEFINITION = Path(__file__).resolve().parent / "scenario-2.yaml"

DESCRIPTIONS = {
    "discharges": "Patients who left the hospital after a stay on a ward",
    "fit-to-gone": "From the moment a patient was fit to go to the moment they left, for those who "
    "left having been fit",
    "fit-days": "Time patients spent in the hospital after they were fit to go, all of them, "
    "within the measured period",
    "left-with-signs-out": "Left with a sign outside its limits within the last day",
    "left-with-care-to-do": "Left with care they came for still to do",
    "came-back": "Came back because of how they left: signs out, care not done, or an episode "
    "nobody had ended",
    "before-noon": "Left before noon",
    "ward-bed-wait": "From a ward bed being asked for to the patient having one",
    "ward-bed-wait-long": "Waited longer for a ward bed than the hours the scenario names, those "
    "still waiting at the end included",
    "staff-time-asked": "Staff time spent on what an attached system asked for, of any service",
}
#: The chance of coming back for care not done is the content's assumption.
ASSUMED = frozenset({"came-back"})


class Scenario(ScenarioData):
    """What the scenario's measures need to know of the hospital: data, never code."""

    long_wait_hours: float
    #: The service that is the wait for a ward bed.
    bed_service: str
    #: What the log calls each thing.
    fit_event: str
    no_longer_fit_event: str
    said_event: str
    left_event: str
    came_back_event: str
    ordered_point: str
    #: The services that are a case's acts, and what each is, in words.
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
class _Stay:
    """One patient's way out, as the log tells it."""

    #: Stretches of being fit: began, and ended (None: still).
    fit: list[tuple[float, float | None]]
    said: list[float]
    ordered: list[float]
    left: float | None = None
    signs: tuple[str, ...] = ()
    care_left: float = 0.0


def measure(
    entries: Iterable[dict[str, Any]],
    scenario: Scenario,
    window: tuple[float, float | None] = (0.0, None),
    mechanisms: Iterable[str] = (),
    second_of_day: float = 0.0,
) -> list[Measured]:
    """Scenario 2's measures over one run's entries — its opening state, then its log — within
    the measured window. ``second_of_day`` is the time of day at simulated second nought."""
    start, end = window
    unit_of = {name: data.unit for name, data in scenario.measures.items()}
    off = [m for m in scenario.mechanisms if m not in set(mechanisms)]
    if off:
        reason = f"the run has no patients who are fit to go (mechanism '{off[0]}' is off)"
        return [
            Measured(name, desc, None, unit_of[name], status="missing", reason=reason)
            for name, desc in DESCRIPTIONS.items()
        ]
    stays: dict[str, _Stay] = {}
    back: list[Case] = []
    work = Casework()
    last = start

    def stay(who: str) -> _Stay:
        return stays.setdefault(who, _Stay([], [], []))

    for entry in entries:
        t = float(entry.get("simTime", 0.0))
        last = max(last, t)
        work.see(entry)
        p = entry.get("payload")
        if not isinstance(p, dict):
            continue
        event, who = p.get("event"), str(p.get("subject", ""))
        if event == scenario.fit_event:
            stay(who).fit.append((t, None))
        elif event == scenario.no_longer_fit_event:
            _end_fit(stay(who), t)
        elif event == scenario.said_event:
            stay(who).said.append(t)
        elif event == "point" and p.get("point") == scenario.ordered_point:
            stay(who).ordered.append(t)
        elif event == scenario.left_event:
            s = stay(who)
            _end_fit(s, t)
            s.left, s.care_left = t, float(p.get("care_left") or 0.0)
            s.signs = tuple(str(x) for x in p.get("signs") or ())
        elif event == scenario.came_back_event and t >= start and (end is None or t <= end):
            after = float(p.get("after") or 0.0) / DAY
            back.append(
                Case(who, t, f"{after:.1f} days after leaving: {_WHY.get(str(p.get('why')), '')}")
            )
        elif p.get("entityKind") == "patient" and entry.get("actor") == "opening":
            # Already fit as the measured period opened: the opening state says since when.
            after_ = p.get("after") or {}
            since = (after_.get("clinical") or {}).get("fit_since")
            if since is not None:
                stay(str(after_.get("id"))).fit.append((float(since), None))
    close = end if end is not None else last

    def inside(t: float | None) -> bool:
        return t is not None and start <= t <= close

    gone = {who: s for who, s in stays.items() if inside(s.left)}
    story = _Story(scenario, work, close)
    left_cases = {who: story.of(who, s) for who, s in sorted(gone.items())}
    waited = {
        who: (s.left - s.fit[-1][0]) / HOUR
        for who, s in gone.items()
        if s.fit and s.left is not None and s.fit[-1][1] == s.left
    }
    held = 0.0
    held_cases = []
    for who, s in sorted(stays.items()):
        mine = sum(
            max(0.0, min(close, b if b is not None else close) - max(start, a)) for a, b in s.fit
        )
        held += mine
        if mine > 0:
            case = left_cases.get(who) or story.of(who, s)
            held_cases.append(replace(case, detail=f"{mine / HOUR:.1f} h fit in the period"))
    signs = [
        replace(left_cases[w], detail=f"out: {', '.join(s.signs)}")
        for w, s in sorted(gone.items())
        if s.signs
    ]
    undone = [
        replace(left_cases[w], detail=f"{s.care_left / HOUR:.1f} h of care still to do")
        for w, s in sorted(gone.items())
        if s.care_left > 0
    ]
    noon = [
        left_cases[w]
        for w, s in sorted(gone.items())
        if s.left is not None and (s.left + second_of_day) % DAY < DAY / 2
    ]
    beds, long, waits = _bed_waits(work, scenario, start, close)
    asked = [r for r in work.requests.values() if r.asked_by.kind == "attached"]
    asked_hours, asked_cases = 0.0, []
    for request in sorted(asked, key=lambda r: (r.opened, r.id)):
        spent = work.staff_time(request, start, close) / HOUR
        asked_hours += spent
        if spent > 0:
            asked_cases.append(
                Case(request.subject, request.opened, f"{request.service}: {spent:.2f} h",
                     acts=(work.act(request, scenario.acts.get(request.service, "")),))
            )  # fmt: skip
    n = len(gone)
    none_left = "nobody left in the period"
    rows: dict[str, tuple[float | None, list[Case], str]] = {
        "discharges": (float(n), list(left_cases.values()), ""),
        "fit-to-gone": (
            statistics.median(waited.values()) if waited else None,
            [replace(left_cases[w], detail=f"{h:.1f} h") for w, h in sorted(waited.items())],
            "nobody left in the period having been fit",
        ),
        "fit-days": (held / DAY, held_cases, ""),
        "left-with-signs-out": (len(signs) / n if n else None, signs, none_left),
        "left-with-care-to-do": (len(undone) / n if n else None, undone, none_left),
        "came-back": (100.0 * len(back) / n if n else None, back, none_left),
        "before-noon": (len(noon) / n if n else None, noon, none_left),
        "ward-bed-wait": (
            statistics.median(h for _, h in beds if h is not None)
            if any(h is not None for _, h in beds)
            else None,
            waits,
            "nobody was given a ward bed in the period",
        ),
        "ward-bed-wait-long": (
            len(long) / len(beds) if beds else None,
            long,
            "no ward bed was asked for in the period",
        ),
        "staff-time-asked": (asked_hours, asked_cases, ""),
    }
    return [
        Measured(
            name,
            description,
            rows[name][0],
            unit_of[name],
            rows[name][1],
            status="missing" if rows[name][0] is None else "measured",
            reason=rows[name][2] if rows[name][0] is None else "",
            assumed=name in ASSUMED,
        )
        for name, description in DESCRIPTIONS.items()
    ]


#: Why a patient came back, in words.
_WHY = {
    "signs": "signs were out of their limits as they left",
    "care": "care they came for was still to do",
    "worse": "an episode nobody had ended went on",
}


def _end_fit(stay: _Stay, t: float) -> None:
    if stay.fit and stay.fit[-1][1] is None:
        stay.fit[-1] = (stay.fit[-1][0], t)


def _bed_waits(
    work: Casework, scenario: Scenario, start: float, close: float
) -> tuple[list[tuple[str, float | None]], list[Case], list[Case]]:
    """Each ward bed asked for in the period, with the hours until it was had (None: not yet, and
    not yet waited long); the long waits; and every wait that ended, which the median is of."""
    beds: list[tuple[str, float | None]] = []
    long: list[Case] = []
    waits: list[Case] = []
    for r in sorted(work.requests.values(), key=lambda r: (r.opened, r.id)):
        if r.service != scenario.bed_service or not start <= r.opened <= close:
            continue
        over = r.closed is not None and r.closed <= close
        hours = ((r.closed if over and r.closed is not None else close) - r.opened) / HOUR
        beds.append((r.subject, hours if over else None))
        what = f"{hours:.1f} h" + ("" if over else ", still waiting")
        case = Case(
            r.subject,
            r.opened,
            what,
            trouble_began=CaseMoment(at=r.opened, kind="bed-wanted", what="a ward bed asked for"),
            ended=CaseMoment(at=r.closed, kind="bed-found", what=r.outcome or "a bed was had")
            if over and r.closed is not None
            else CaseMoment(at=close, kind="open", what="still waiting when the period ended"),
        )
        if over:
            waits.append(case)
        if hours > scenario.long_wait_hours:
            long.append(case)
    return beds, long, waits


@dataclass
class _Story:
    """What the log says behind a patient's way out."""

    scenario: Scenario
    work: Casework
    close: float

    def of(self, who: str, stay: _Stay) -> Case:
        fit = stay.fit[-1][0] if stay.fit else None
        left = stay.left if stay.left is not None and stay.left <= self.close else None
        held = []
        since = fit if fit is not None else (stay.said[-1] if stay.said else 0.0)
        # The first time it was said after they were fit; else the last time before.
        for moments, kind, what in (
            (stay.said, "said-fit", "a doctor called them fit to go"),
            (stay.ordered, "discharge-ordered", "the order to discharge"),
        ):
            if moments:
                at = next((t for t in moments if t >= since), moments[-1])
                held.append(CaseMoment(at=at, kind=kind, what=what))
        acts = [
            self.work.act(r, self.scenario.acts[r.service])
            for r in self.work.requests_for(who, self.scenario.acts)
            if self._of_leaving(r.opened, since, stay)
        ]
        if left is not None:
            ended = CaseMoment(at=left, kind="left", what="left the hospital")
        else:
            ended = CaseMoment(at=self.close, kind="open", what="in care when the period ended")
        return Case(
            who,
            fit if fit is not None else (left if left is not None else self.close),
            "" if fit is not None else "left before they were fit",
            trouble_began=CaseMoment(at=fit, kind="fit", what="fit to go") if fit else None,
            record_held=tuple(sorted(held, key=lambda m: (m.at, m.kind))),
            acts=tuple(_plain(a) for a in acts),
            ended=ended,
        )

    def _of_leaving(self, opened: float, since: float, stay: _Stay) -> bool:
        """Asked for on the way out: from a day before they were fit, or called so."""
        first = min([since, *(t for t in stay.said if t >= since - DAY)])
        return opened >= first - DAY


def _plain(act: CaseAct) -> CaseAct:
    if act.started is None and not act.outcome:
        return act.model_copy(update={"outcome": "not begun by the end of the run"})
    return act


def measure_bundle(bundle: Bundle, scenario: Scenario) -> list[Measured]:
    i = bundle.identity
    second = 0.0
    if began := i.run_spec.get("start"):
        # The run's own clock face, whatever the offset: the measured period opens at ``start``.
        local = datetime.fromisoformat(str(began))
        second = local.hour * HOUR + local.minute * 60 + local.second - i.measured_from
    return measure(
        bundle.entries(), scenario, (i.measured_from, i.measured_to), i.mechanisms, second % DAY
    )
