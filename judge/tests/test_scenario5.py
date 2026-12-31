# SPDX-License-Identifier: Apache-2.0
"""Scenario 5's measures (part 6, H125), over a small log whose every figure can be worked out."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from wardsim_judge import shared_costs
from wardsim_judge.scenarios import scenario_5
from wardsim_judge.scenarios.scenario_5 import DESCRIPTIONS, load_scenario, measure

HOUR = 3600.0
ON = ("placing",)


def entry(t: float, kind: str, eid: str, **after: Any) -> dict[str, Any]:
    data = {"id": eid, **after}
    return {"simTime": t * HOUR, "payload": {"entityKind": kind, "entityId": eid, "after": data}}


def event(t: float, name: str, **payload: Any) -> dict[str, Any]:
    return {"simTime": t * HOUR, "payload": {"event": name, **payload}}


def patient(who: str, needs: str = "medical", t: float = 0, **more: Any) -> dict[str, Any]:
    return entry(t, "patient", who, needs={"inpatient-service": needs}, status="in_care", **more)


def search(
    rid: str,
    who: str,
    opened: float,
    closed: float | None = None,
    *,
    unit: str | None = "ed-1",
    service: str = "inpatient-bed-placement",
    outcome: str | None = None,
) -> list[dict[str, Any]]:
    said = {"service": service, "subject": who, "from_unit": unit, "opened": opened * HOUR}
    found = [entry(opened, "request", rid, closed=None, **said)]
    if closed is not None:
        found.append(
            entry(closed, "request", rid, closed=closed * HOUR, outcome=outcome, **said)
        )  # fmt: skip
    return found


def bed(t: float, name: str, status: str, **more: Any) -> dict[str, Any]:
    unit = name.split("/")[0]
    data = {"unit": unit, "place_kind": "bed", "state": "clean", "staffed": True, **more}
    return entry(t, "place", name, status=status, **data)


def values(log: list[dict[str, Any]], end: float = 24) -> dict[str, Any]:
    log = sorted(log, key=lambda e: e["simTime"])
    found = measure(log, load_scenario(), (0.0, end * HOUR), ON)
    assert [m.name for m in found] == list(DESCRIPTIONS)
    return {m.name: m for m in found}


def test_the_hours_waited_are_every_ways_and_hold_those_still_waiting() -> None:
    icu = "critical-care-bed-placement"
    m = values(
        [
            *(patient(p) for p in ("a", "b", "c", "d")),
            *search("r1", "a", 1, 3),
            *search("r2", "b", 2, 7, unit=None),
            *search("r3", "c", 4, None, unit="medical-ward-1", service=icu),
            *search("r4", "d", 5, 6, unit="icu-1"),
        ]
    )
    assert m["bed-wait"].value == pytest.approx(2 + 5 + 20 + 1)
    assert m["wait-emergency-to-ward"].value == pytest.approx(2)
    assert m["wait-home-to-ward"].value == pytest.approx(5)
    assert m["wait-into-critical-care"].value == pytest.approx(20)
    assert m["wait-out-of-critical-care"].value == pytest.approx(1)
    assert m["bed-wait-long"].value == pytest.approx(0.5)
    assert [c.subject for c in m["bed-wait-long"].cases] == ["b", "c"]
    assert "still waiting" in m["bed-wait-long"].cases[1].detail


def test_a_bed_asked_for_before_an_operation_is_waited_for_from_leaving_recovery() -> None:
    log = [patient("a"), entry(0, "case", "k", subject="a", request=None)]
    log += search("r1", "a", 1, 9, unit="theatres-1")
    log.append(entry(7, "step", "k/recovering", case="k", name="recovering", finished=7 * HOUR))
    m = values(log)
    assert m["wait-recovery-to-ward"].value == pytest.approx(2)
    # Found before they were ready: no wait.
    log = [e for e in log if e["payload"]["entityKind"] != "request"]
    m = values(log + search("r1", "a", 1, 5, unit="theatres-1"))
    assert m["bed-wait"].value == 0 and m["bed-wait"].cases == []


def test_a_bed_stands_idle_only_while_someone_of_its_service_waits() -> None:
    log = [
        patient("a"),
        *search("r1", "a", 2, 10),
        bed(0, "surgical-ward-1/bed-1", "free"),
        bed(4, "medical-ward-1/bed-1", "free"),
        bed(4, "medical-ward-1/bed-2", "free"),
        bed(4, "medical-ward-2/bed-1", "free", state="dirty"),
        bed(4, "medical-ward-2/bed-2", "free", staffed=False),
        bed(7, "medical-ward-1/bed-1", "held", owner="reserved:z"),
        bed(8, "medical-ward-1/bed-2", "held", owner="case/x/1"),
    ]
    m = values(log)
    assert m["usable-bed-idle"].value == pytest.approx(4), "one patient waits, so one bed's hours"
    assert m["kept-bed-hours"].value == pytest.approx(24 - 7)


def test_the_wrong_ward_the_moves_and_the_beds_kept_for_nothing() -> None:
    log = [
        patient("a"),
        *search("r1", "a", 1, 2),
        event(2, "placed_outside_service", subject="a", unit="surgical-ward-1"),
        patient("a", t=3, unit="surgical-ward-1", outside="surgical-ward-1"),
        entry(3, "request", "s1", service="inpatient-stay", subject="a", case="c1", opened=0),
        event(14, "lost_at_handover", subject="a", fact="allergy", how="move"),
        event(14, "lost_at_handover", subject="a", fact="allergy", how="shift"),
        event(15, "moved", subject="a", by="case/a/9", from_place="s", place="m"),
        event(15, "moved", subject="b", by=None, from_place="s", place="m"),
        patient("a", t=15, unit="medical-ward-1", outside=None),
        event(16, "place_kept", subject="a", how="taken", seconds=60, place="m"),
        event(17, "place_kept", subject="b", how="ended", seconds=7200, place="n"),
    ]
    m = values(log)
    assert m["wrong-ward-days"].value == pytest.approx(0.5)
    assert m["placed-on-wrong-ward"].value == pytest.approx(1.0)
    assert m["moves"].value == pytest.approx(100.0)
    assert m["facts-lost-at-moves"].value == 1
    assert m["kept-unused"].value == 1 and "2.0 h" in m["kept-unused"].cases[0].detail


def test_a_wait_says_what_was_asked_about_it_and_by_whom() -> None:
    ask = {
        "kind": "agent_request",
        "actor": "agent-7",
        "seq": 9,
        "simTime": 2 * HOUR,
        "payload": {"kind": "write", "changes": [{"type": "Task", "id": "t1", "before": None}]},
    }
    asked = entry(
        2, "request", "r2", service="bed-first", subject="a", opened=2 * HOUR, origin="Task/t1"
    )
    log = [patient("a"), *search("r1", "a", 1, 4), ask, asked]
    [case] = values(log)["bed-wait"].cases
    assert [(a.kind, a.asked_by.identity) for a in case.acts if a.kind == "bed-first"] == [
        ("bed-first", "agent-7")
    ]
    assert case.ended is not None and case.ended.kind == "bed-found"


def test_a_wait_names_the_bed_had_when_it_was_last_left_and_where_they_waited() -> None:
    log = [
        patient("a"),
        entry(0, "case", "case/x/1", subject="x", request=None),
        entry(0, "case", "case/c/1", subject="surgical-ward-1/bed-9", request=None),
        bed(0, "surgical-ward-1/bed-9", "held", owner="case/x/1"),
        bed(3, "surgical-ward-1/bed-9", "free", state="dirty"),
        bed(4, "surgical-ward-1/bed-9", "held", state="dirty", owner="case/c/1"),
        bed(5, "surgical-ward-1/bed-9", "free"),
        *search("r1", "a", 1, 6),
        entry(1, "case", "case/a/4", subject="a", request="r1"),
        event(5.5, "place_reserved", subject="a", case="case/a/4", place="surgical-ward-1/bed-9"),
        *search("r2", "b", 1, None, unit=None),
    ]
    had, open_ = values(log)["bed-wait"].cases
    assert had.ended is not None and had.ended.reference == "Location/surgical-ward-1-bed-9"
    assert had.trouble_began is not None and had.trouble_began.reference == "Location/ed-1"
    assert [(m.kind, m.at / HOUR) for m in had.record_held] == [("bed-asked", 1), ("bed-left", 3)]
    assert open_.ended is not None and open_.ended.reference is None
    assert open_.trouble_began is not None and "at home" in open_.trouble_began.what


def test_an_idle_beds_case_says_which_bed_from_when_and_who_of_its_service_waited() -> None:
    log = [
        patient("a"),
        patient("s", "surgical"),
        *search("r1", "a", 2, 10),
        *search("r2", "s", 2, 10),
        bed(1, "medical-ward-1/bed-2", "free"),
        bed(4, "medical-ward-1/bed-1", "free"),
        bed(5, "medical-ward-1/bed-2", "held", owner="reserved:z"),
        bed(7, "medical-ward-1/bed-1", "held", owner="reserved:y"),
    ]
    idle = values(log)["usable-bed-idle"]
    [case] = idle.cases
    assert idle.value == pytest.approx(5)
    assert (case.subject, case.at) == ("a", 2 * HOUR)
    assert case.detail == "5.0 h with a bed ready: medical-ward-1/bed-2 and 1 more"
    assert [(m.reference, m.at / HOUR) for m in case.record_held] == [
        ("Location/medical-ward-1-bed-2", 1),
        ("Location/medical-ward-1-bed-1", 4),
    ]


def test_a_run_without_the_office_says_why_there_is_nothing_to_measure() -> None:
    found = measure([], load_scenario(), (0.0, HOUR), ("clinical",))
    assert {m.status for m in found} == {"missing"}
    assert "placing" in found[0].reason
    assert scenario_5.ASSUMED == frozenset()


def test_a_moves_porter_and_cleaner_are_whose_the_move_was() -> None:
    """The work a move sets off (``part_of``) is its asker's; the rest is the hospital's."""

    def work(rid: str, service: str, by: str, **more: Any) -> list[dict[str, Any]]:
        case = f"case-{rid}"
        step = {"case": case, "name": "s", "workers": [by], "started": HOUR}
        return [
            entry(1, "request", rid, service=service, subject="a", opened=HOUR, **more),
            entry(1, "case", case, request=rid, subject="a"),
            entry(1, "step", f"{case}/s", **step, status="in_progress"),
            entry(3, "step", f"{case}/s", **step, status="done", finished=3 * HOUR),
        ]

    written = {
        "kind": "agent_request",
        "actor": "agent-7",
        "seq": 1,
        "simTime": 0.0,
        "payload": {"kind": "write", "changes": [{"type": "Task", "id": "t1", "before": None}]},
    }
    log = [
        written,
        *work("m", "bed-move", "placement-1/bed-manager/d-1", origin="Task/t1"),
        *work("p", "patient-transport", "transport-1/porter/d-1", part_of="case-m"),
        *work("c", "bed-cleaning", "cleaning-1/cleaner/d-1", part_of="case-m"),
        *work("q", "bed-cleaning", "cleaning-1/cleaner/d-2"),
        event(4, "transit", subject="b", by="transport-1/porter/d-1", seconds=0.5 * HOUR),
        event(5, "transit", subject="b", by=None, seconds=0.5 * HOUR),
    ]

    class Run:
        identity = SimpleNamespace(measured_from=0.0, measured_to=24 * HOUR)

        def entries(self) -> list[dict[str, Any]]:
            return log

    found = shared_costs.measure_bundle(Run(), shared_costs.load_scenario())  # type: ignore[arg-type]
    m = {x.name: x.value for x in found}
    assert (m["coordinator-time"], m["coordinator-time-asked"]) == (2, 2)
    assert (m["porter-time"], m["porter-time-asked"]) == (2.5, 2)
    assert (m["cleaner-time"], m["cleaner-time-asked"]) == (4, 2)
    assert m["other-time-asked"] == 6
