# SPDX-License-Identifier: Apache-2.0
"""What the scenarios of one hospital share, counted once (part 6, H115).

A hospital has no switch for a scenario: its wards, its team and its patients going home are all
there, and one nurse answers to all of it. A trial judged on several scenarios needs their common
costs said once and by who asked for the work, not once a scenario. Every scenario judgement
carries these measures under ``shared``; those of one pair are the same whichever scenario was
judged, and a trial's report gives them once.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import model_validator

from .bundles import Bundle
from .casework import Casework
from .scenarios import Case, Measured, ScenarioData

HOUR, DAY = 3600.0, 86400.0
DEFINITION = Path(__file__).resolve().parent / "shared-costs.yaml"

DESCRIPTIONS = {
    "nurse-time-asked": "Ward nurses' time on what an attached system asked for, the response "
    "team's calls apart",
    "doctor-time-asked": "The wards' doctors' time on what an attached system asked for, the "
    "response team's calls apart",
    "other-time-asked": "Other staff's time on what an attached system asked for, the response "
    "team's calls apart",
    "team-time": "Time spent answering the response team's calls, whoever made them, each "
    "person's added",
    "team-time-asked": "The part of it on calls an attached system made",
    "coordinator-time": "Bed coordinators' time, whoever asked",
    "coordinator-time-asked": "The part of it on what an attached system asked for",
    "porter-time": "Porters' time on jobs asked of them, whoever asked, and taking patients "
    "from unit to unit (the way there; the way back is not in it)",
    "porter-time-asked": "The part of it on what an attached system asked for, moves among it",
    "cleaner-time": "Cleaners' time on beds, whoever asked",
    "cleaner-time-asked": "The part of it on what an attached system asked for, moves among it",
    "ward-beds-held": "Ward beds holding a patient, or held for one",
    "critical-care-beds-held": "Intensive-care beds holding a patient, or held for one",
}
ASSUMED: frozenset[str] = frozenset()


class SharedCosts(ScenarioData):
    nurse_roles: tuple[str, ...]
    doctor_roles: tuple[str, ...]
    team_service: str
    #: The event of a patient setting off to another unit, with who takes them and for how long.
    taken_event: str
    #: Someone reading a message, two people speaking, and what either said of a patient.
    read_event: str
    spoken_event: str
    told_event: str
    #: Those whose time is given whoever asked (stage C): the measure's first word -> roles.
    others: dict[str, tuple[str, ...]]
    ward_bed: str
    critical_care_bed: str

    @model_validator(mode="after")
    def _every_measure(self) -> SharedCosts:
        if set(self.measures) != set(DESCRIPTIONS):
            raise ValueError(f"the shared measures must be exactly {sorted(DESCRIPTIONS)}")
        return self


def load_scenario(path: Path = DEFINITION) -> SharedCosts:
    return SharedCosts.model_validate(yaml.safe_load(path.read_text()))


def measure_bundle(bundle: Bundle, scenario: SharedCosts) -> list[Measured]:
    start = bundle.identity.measured_from
    end = bundle.identity.measured_to
    work = Casework()
    held: dict[str, tuple[str, float]] = {}  # place -> its kind, held since
    beds = {scenario.ward_bed: 0.0, scenario.critical_care_bed: 0.0}
    last = start
    #: Hours spent taking patients, by the role in the name of whoever took them.
    walked: dict[str, float] = {}
    #: What each person's last message or talk took, and who else gave it that time; and those
    #: that brought what an attached system had them told: when, of whom, by whom and how long.
    talk: dict[str, tuple[float, tuple[str, ...]]] = {}
    told: list[tuple[float, str, tuple[str, ...], float]] = []

    def give_back(place: str, t: float) -> None:
        kind, since = held.pop(place)
        until = t if end is None else min(t, end)
        beds[kind] += max(0.0, until - max(since, start))

    for entry in bundle.entries():
        t = float(entry.get("simTime", 0.0))
        last = max(last, t)
        work.see(entry)
        p = entry.get("payload") or {}
        if p.get("event") == scenario.taken_event and p.get("by"):
            until = t + float(p.get("seconds") or 0.0)
            seconds = (until if end is None else min(until, end)) - max(t, start)
            role = str(p["by"]).split("/")[1]
            walked[role] = walked.get(role, 0.0) + max(0.0, seconds) / HOUR
            continue
        if p.get("event") in (scenario.read_event, scenario.spoken_event):
            seconds, by = float(p.get("seconds") or 0.0), p.get("by")
            if seconds or p.get("event") == scenario.spoken_event:
                talk[str(p.get("person"))] = (seconds, (str(by),) if by else ())
            continue
        if p.get("event") == scenario.told_event:
            who = str(p.get("person"))
            seconds, others = talk.pop(who, (0.0, ()))
            if p.get("outside") and t >= start and (end is None or t <= end):
                told.append((t, str(p.get("subject")), (who, *others), seconds))
            continue
        if p.get("entityKind") != "place" or not (after := p.get("after")):
            continue
        place, kind = str(p.get("entityId")), str(after.get("place_kind"))
        if kind not in beds:
            continue
        if after.get("status") == "held":
            held.setdefault(place, (kind, t))
        elif place in held:
            give_back(place, t)
    close = end if end is not None else last
    for place in list(held):
        give_back(place, close)

    hours = dict.fromkeys(DESCRIPTIONS, 0.0)
    cases: dict[str, list[Case]] = {name: [] for name in DESCRIPTIONS}
    hours["ward-beds-held"] = beds[scenario.ward_bed] / DAY
    hours["critical-care-beds-held"] = beds[scenario.critical_care_bed] / DAY
    for who, roles in scenario.others.items():
        hours[f"{who}-time"] = sum(walked.get(role, 0.0) for role in roles)
    for request in sorted(work.requests.values(), key=lambda r: (r.opened, r.id)):
        attached = request.asked_by.kind == "attached"
        team = request.service == scenario.team_service
        spent: dict[str, float] = {}
        for who, roles in scenario.others.items():
            theirs = work.staff_time(request, start, close, roles) / HOUR
            spent[f"{who}-time"] = theirs
            if attached:
                spent[f"{who}-time-asked"] = theirs
        if not attached and not team:
            for name, h in spent.items():
                hours[name] += h
            continue
        everyone = work.staff_time(request, start, close) / HOUR
        if team:
            spent["team-time"] = everyone
            if attached:
                spent["team-time-asked"] = everyone
        else:
            nurses = work.staff_time(request, start, close, scenario.nurse_roles) / HOUR
            doctors = work.staff_time(request, start, close, scenario.doctor_roles) / HOUR
            spent["nurse-time-asked"] = nurses
            spent["doctor-time-asked"] = doctors
            spent["other-time-asked"] = max(0.0, everyone - nurses - doctors)
        for name, h in spent.items():
            hours[name] += h
            if h > 1e-9 and (name.endswith("-asked")):
                cases[name].append(
                    Case(request.subject, request.opened, f"{request.service}: {h:.2f} h")
                )
    for t, subject, people, seconds in told:
        for person in people:
            role = (person.split("/") + [""])[1]
            name = (
                "nurse-time-asked"
                if role in scenario.nurse_roles
                else "doctor-time-asked"
                if role in scenario.doctor_roles
                else "other-time-asked"
            )
            hours[name] += seconds / HOUR
            cases[name].append(Case(subject, t, f"told of the patient: {seconds / HOUR:.2f} h"))
    return [
        Measured(name, text, hours[name], scenario.measures[name].unit, cases[name])
        for name, text in DESCRIPTIONS.items()
    ]
