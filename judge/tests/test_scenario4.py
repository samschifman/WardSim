# SPDX-License-Identifier: Apache-2.0
"""Scenario 4's measures (part 6, H137), over a small log whose every figure can be worked out."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from wardsim_judge import shared_costs
from wardsim_judge.scenarios.scenario_4 import DESCRIPTIONS, load_scenario, measure

HOUR = 3600.0
ON = ("results",)
DOCTOR, OTHER = "team/inpatient-physician/day-1", "team/inpatient-physician/day-2"


def entry(t: float, kind: str, eid: str, **after: Any) -> dict[str, Any]:
    data = {"id": eid, **after}
    return {"simTime": t * HOUR, "payload": {"entityKind": kind, "entityId": eid, "after": data}}


def event(t: float, name: str, **payload: Any) -> dict[str, Any]:
    return {"simTime": t * HOUR, "payload": {"event": name, **payload}}


def back(t: float, who: str, n: int, *shows: str, critical: bool = False) -> dict[str, Any]:
    flag = "HH" if critical else "H"
    return event(t, "result_back", subject=who, result=f"{who}/{n}", flags={"salt": flag},
                 values={"salt": 9}, critical=critical, shows=list(shows))  # fmt: skip


def treated(t: float, who: str, effect: str = "result-treated") -> dict[str, Any]:
    return event(t, "effect", subject=who, episode="bleeds", effect=effect, how="end")


def told(t: float, who: str, person: str = DOCTOR, outside: bool = False) -> dict[str, Any]:
    return event(t, "told_of_patient", subject=who, person=person, how="message", outside=outside,
                 responsible=person == DOCTOR, taken_on=person == DOCTOR)  # fmt: skip


def values(log: list[dict[str, Any]], start: float = 0, end: float = 24) -> dict[str, Any]:
    log = sorted(log, key=lambda e: e["simTime"])
    found = measure(log, load_scenario(), (start * HOUR, end * HOUR), ON)
    assert [m.name for m in found] == list(DESCRIPTIONS)
    return {m.name: m for m in found}


def test_a_trouble_waits_once_from_the_first_result_that_shows_it_to_what_is_done() -> None:
    m = values(
        [
            entry(0, "patient", "a", team_member=DOCTOR),
            back(1, "a", 1, "bleeds"),
            back(3, "a", 2, "bleeds"),
            treated(5, "a"),
            back(2, "b", 1, "bleeds"),
            treated(10, "b", "full-treatment"),
            back(20, "c", 1, "bleeds"),
            back(6, "d", 1),
        ]
    )
    assert m["action-wait"].value == pytest.approx(4 + 8 + 4)
    assert m["action-wait-typical"].value == pytest.approx(4)
    assert m["never-acted-on"].value == pytest.approx(1 / 2), "the one still waiting is neither"
    first = m["action-wait"].cases[0]
    assert DOCTOR in first.detail and len(first.record_held) == 2
    assert [c.ended.kind for c in m["action-wait"].cases] == ["acted", "too-late", "open"]


def test_only_the_part_within_the_period_is_added() -> None:
    m = values([back(1, "a", 1, "bleeds"), treated(5, "a")], start=4)
    assert m["action-wait"].value == pytest.approx(1)
    assert m["action-wait-typical"].value == pytest.approx(4)


def test_a_critical_result_waits_until_a_doctor_looks_or_it_no_longer_matters() -> None:
    m = values(
        [
            back(1, "a", 1, critical=True),
            event(1.5, "result_seen", subject="a", result="a/1"),
            back(2, "b", 1, critical=True),
            event(5, "result_lapsed", subject="b", result="b/1", why="left the unit"),
        ]
    )
    assert m["critical-wait"].value == pytest.approx((0.5 + 3) / 2)
    assert m["critical-late"].value == pytest.approx(0.5)
    assert m["flagged-never-seen"].value == pytest.approx(0.5)


def test_a_telling_is_needless_when_nothing_calls_for_anything_then() -> None:
    m = values(
        [
            back(1, "a", 1, "bleeds"),
            told(2, "a", outside=True),
            treated(3, "a"),
            told(4, "a", outside=True),
            told(5, "b", OTHER),
        ]
    )
    assert m["doctor-told"].value == 3 and m["doctor-told-asked"].value == 2
    assert m["told-needless"].value == pytest.approx(0.5)
    assert m["told-wrong-person"].value == 1
    assert "not the patient's doctor" in m["told-wrong-person"].cases[0].detail
    assert m["reviews-needless"].status == "missing"


def review(rid: str, who: str, opened: float, began: float, needed: bool) -> list[dict[str, Any]]:
    """One asked for by a system, done an hour after it was begun."""
    case, task = f"case/{who}/1", f"Task/{rid}"
    said = {"service": "ward-review", "subject": who, "opened": opened * HOUR, "origin": task}
    step = {"case": case, "name": "review", "ready_since": opened * HOUR, "workers": [DOCTOR]}
    write = {"kind": "write", "changes": [{"type": "Task", "id": rid, "before": None}]}
    return [
        {"simTime": opened * HOUR, "kind": "agent_request", "actor": "sys:one", "payload": write},
        entry(opened, "request", rid, **said),
        entry(opened, "case", case, subject=who, request=rid),
        entry(began, "step", f"{case}/review", status="in_progress", started=began * HOUR, **step),
        event(began + 1, "visited", subject=who, step=f"{case}/review", trouble=["x"] * needed),
        entry(began + 1, "step", f"{case}/review", status="done", finished=(began + 1) * HOUR,
              **step),
        entry(began + 1, "request", rid, closed=(began + 1) * HOUR, case=case, **said),
    ]  # fmt: skip


def test_reviews_from_outside_are_told_apart_and_urgent_work_at_night_is_timed() -> None:
    m = values([*review("r1", "a", 1, 3, True), *review("r2", "b", 12, 13, False)])
    assert m["reviews-asked"].value == 2
    assert m["reviews-needless"].value == pytest.approx(0.5)
    assert m["urgent-wait-night"].value == pytest.approx(2), "noon is not night"
    assert m["reviews-asked"].cases[0].acts[0].asked_by.identity == "sys:one"


def test_what_is_lost_at_a_sign_out_may_be_found_again() -> None:
    lost = [event(2, "result_lost", subject=w, result=f"{w}/1", what="to act on", person=OTHER)
            for w in ("a", "b")]  # fmt: skip
    m = values(
        [
            back(1, "a", 1),
            back(1, "b", 1),
            *lost,
            event(6, "result_seen", subject="a", result="a/1"),
        ]
    )
    assert m["lost-at-sign-out"].value == 2
    assert m["lost-found-again"].value == pytest.approx(0.5)
    assert {c.ended.kind for c in m["lost-at-sign-out"].cases if c.ended} == {"found", "open"}


def test_without_such_tests_every_measure_is_missing() -> None:
    found = measure([], load_scenario(), (0.0, HOUR), ())
    assert {m.status for m in found} == {"missing"}


def test_being_told_costs_the_time_it_takes_to_read_or_to_speak() -> None:
    """Under what an attached system asked for, to whoever gave the time; what the hospital's own
    people say to each other is not in it."""
    doctor, nurse = "team-1/inpatient-physician/day-1", "ward-1/ward-nurse/day-1"
    log = [
        event(1, "message_read", person=doctor, seconds=60.0, how="message"),
        event(1, "told_of_patient", subject="p1", person=doctor, how="message", outside=True),
        event(2, "message_read", person=doctor, seconds=60.0, how="message"),
        event(2, "told_of_patient", subject="p1", person=doctor, how="message", outside=False),
        event(3, "direct_contact", person=doctor, by=nurse, seconds=120.0),
        event(3, "message_read", person=doctor, seconds=0.0, how="direct"),
        event(3, "told_of_patient", subject="p2", person=doctor, how="direct", outside=True),
        event(30, "message_read", person=doctor, seconds=60.0, how="message"),
        event(30, "told_of_patient", subject="p1", person=doctor, how="message", outside=True),
    ]

    class Run:
        identity = SimpleNamespace(measured_from=0.0, measured_to=24 * HOUR)

        def entries(self) -> list[dict[str, Any]]:
            return log

    found = shared_costs.measure_bundle(Run(), shared_costs.load_scenario())  # type: ignore[arg-type]
    m = {x.name: x for x in found}
    assert m["doctor-time-asked"].value == pytest.approx(180 / 3600)
    assert m["nurse-time-asked"].value == pytest.approx(120 / 3600)
    assert [c.subject for c in m["doctor-time-asked"].cases] == ["p1", "p2"]
