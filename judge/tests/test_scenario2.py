# SPDX-License-Identifier: Apache-2.0
"""Scenario 2's measures agree with a hand count on a small log written by hand, its cases say what
stood in the way and who asked, and what the scenarios share is counted once by who asked for it."""

from __future__ import annotations

from typing import Any

import pytest

from wardsim_judge import shared_costs
from wardsim_judge.scenarios.scenario_2 import load_scenario, measure

HOUR, DAY = 3600.0, 86400.0
SCENARIO = load_scenario()
ON = ("clinical", "leaving")
AGENT = "system:helper"


def note(t: float, event: str, **detail: Any) -> dict[str, Any]:
    return {"simTime": t, "kind": "truth", "payload": {"event": event, **detail}}


def change(t: float, kind: str, entity: str, **after: Any) -> dict[str, Any]:
    payload = {"entityKind": kind, "entityId": entity, "after": after}
    return {"simTime": t, "kind": "truth", "payload": payload}


def write(t: float, task: str) -> dict[str, Any]:
    changes = [{"type": "Task", "id": task, "before": None}]
    return {
        "simTime": t, "seq": 7, "kind": "agent_request", "actor": AGENT,
        "payload": {"kind": "write", "changes": changes},
    }  # fmt: skip


def work(
    who: str, service: str, opened: float, began: float, done: float, by: str, origin: str = ""
) -> list[dict[str, Any]]:
    """A request, its case and its one step, done."""
    request, case = f"request/{who}/{service}", f"case/{who}/{service}"
    asked = {"service": service, "subject": who, "opened": opened, "origin": origin or None}
    step = {"case": case, "name": service, "ready_since": opened, "workers": [by]}
    return [
        change(opened, "request", request, **asked),
        change(opened, "case", case, request=request, subject=who),
        change(opened, "step", f"{case}/s", **step, status="ready"),
        change(began, "step", f"{case}/s", **step, status="in_progress", started=began),
        change(done, "step", f"{case}/s", **step, status="done", finished=done),
        change(done, "request", request, **asked, case=case, closed=done, outcome="done"),
    ]


def log() -> list[dict[str, Any]]:
    """A is fit at 10 h, waits for medicines, and leaves at 30 h (six in the evening of day two is
    not before noon). B leaves at 34 h with a sign out and half a day of care to do, never fit.
    C is fit from before the period, stops being fit at 5 h, is fit again at 40 h and still there.
    D came back. E waited five hours for a ward bed and F still waits, for three."""
    out = [
        change(0.0, "patient", "C", id="C", clinical={"fit_since": -2 * HOUR}),
        note(5 * HOUR, "no_longer_fit", subject="C", signs=["pulse"]),
        note(10 * HOUR, "fit_to_go", subject="A"),
        note(12 * HOUR, "said_fit", subject="A", signs=[], care_left=0.0),
        note(13 * HOUR, "point", point="discharge-ordered", subject="A"),
        *work("A", "discharge-medicines", 13 * HOUR, 20 * HOUR, 21 * HOUR, "p-1/pharmacist/d-1"),
        write(14 * HOUR, "ask-1"),
        *work("A", "discharge-chase", 14 * HOUR, 15 * HOUR, 15.5 * HOUR, "w-1/ward-nurse/d-1",
              origin="Task/ask-1"),
        note(30 * HOUR, "left_hospital", subject="A", signs=[], care_left=0.0, fit=True),
        note(33 * HOUR, "said_fit", subject="B", signs=["pulse"], care_left=12 * HOUR),
        note(34 * HOUR, "left_hospital", subject="B", signs=["pulse"], care_left=12 * HOUR,
             fit=False),
        note(40 * HOUR, "fit_to_go", subject="C"),
        note(41 * HOUR, "came_back", subject="D/back-1", was="D", after=2 * DAY, why="signs"),
        *work("E", "inpatient-bed-placement", 1 * HOUR, 2 * HOUR, 6 * HOUR, "b-1/bed-manager/d-1"),
        change(45 * HOUR, "request", "request/F/bed", service="inpatient-bed-placement",
               subject="F", opened=45 * HOUR),
        *work("E", "rapid-response", 20 * HOUR, 20 * HOUR, 21 * HOUR, "icu-1/icu-nurse/d"),
    ]  # fmt: skip
    out[0]["actor"] = "opening"
    return sorted(out, key=lambda e: e["simTime"])


def measured() -> dict[str, Any]:
    window = (0.0, 48 * HOUR)
    return {m.name: m for m in measure(log(), SCENARIO, window, ON)}


def test_each_measure_agrees_with_a_hand_count() -> None:
    m = measured()
    assert m["discharges"].value == 2
    assert m["fit-to-gone"].value == pytest.approx(20)  # A alone left having been fit
    assert m["fit-days"].value == pytest.approx((20 + 5 + 8) / 24)  # A; C's five hours, then eight
    assert m["left-with-signs-out"].value == m["left-with-care-to-do"].value == 0.5
    assert [c.subject for c in m["left-with-care-to-do"].cases] == ["B"]
    assert m["came-back"].value == 50 and m["came-back"].assumed
    assert m["before-noon"].value == 1.0  # 6 and 10 in the morning of the second day
    assert m["ward-bed-wait"].value == pytest.approx(5)
    assert [(c.subject, c.detail) for c in m["ward-bed-wait"].cases] == [("E", "5.0 h")]
    assert m["ward-bed-wait-long"].value == 0.5  # F has waited three hours, not yet long
    assert m["staff-time-asked"].value == pytest.approx(0.5)


def test_the_hour_of_leaving_is_read_from_the_runs_own_clock_face() -> None:
    afternoon = measure(log(), SCENARIO, (0.0, 48 * HOUR), ON, second_of_day=8 * HOUR)
    assert {m.name: m for m in afternoon}["before-noon"].value == 0.0


def test_a_case_says_when_they_were_fit_what_stood_in_the_way_and_who_asked() -> None:
    case = measured()["fit-to-gone"].cases[0]
    assert case.trouble_began.at == 10 * HOUR and case.ended.kind == "left"
    assert [(h.kind, h.at) for h in case.record_held] == [
        ("said-fit", 12 * HOUR),
        ("discharge-ordered", 13 * HOUR),
    ]
    medicines, chase = case.acts
    assert (medicines.kind, medicines.asked_by.kind) == ("discharge-medicines", "hospital")
    assert (medicines.started, medicines.finished) == (20 * HOUR, 21 * HOUR)
    assert (chase.kind, chase.asked_by.identity) == ("discharge-chase", AGENT)


def test_without_patients_who_can_be_fit_every_measure_says_why_it_is_missing() -> None:
    found = measure(log(), SCENARIO, mechanisms=("clinical",))
    assert {m.status for m in found} == {"missing"} and "leaving" in found[0].reason


def test_what_the_scenarios_share_is_counted_by_who_asked_for_it() -> None:
    entries = [
        change(0.0, "place", "w-1/bed/1", place_kind="bed", status="held"),
        *log(),
        change(24 * HOUR, "place", "w-1/bed/1", place_kind="bed", status="free"),
    ]

    class Identity:
        measured_from, measured_to = 0.0, 48 * HOUR

    class Run:
        identity = Identity()

        def entries(self) -> list[dict[str, Any]]:
            return entries

    found = shared_costs.measure_bundle(Run(), shared_costs.load_scenario())  # type: ignore[arg-type]
    values = {m.name: m.value for m in found}
    assert values["nurse-time-asked"] == pytest.approx(0.5)
    assert values["doctor-time-asked"] == values["other-time-asked"] == 0
    assert values["team-time"] == pytest.approx(1) and values["team-time-asked"] == 0
    assert values["ward-beds-held"] == pytest.approx(1)
    assert values["critical-care-beds-held"] == 0
