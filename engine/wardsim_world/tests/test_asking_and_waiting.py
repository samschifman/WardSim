# SPDX-License-Identifier: Apache-2.0
"""What asking for work, and waiting on it, does (part 6): a look nobody will take on ends and
says so; work rung about goes ahead; a patient waiting for a place elsewhere stays where they are,
is not sent home meanwhile, and comes back when it is over. An invented hospital of a ward, a
workshop with a queue, and a small unit with one place."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Case, Patient, Request

from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView

MIN, HOUR = 60.0, 3600.0


def step(name: str, **more: Any) -> dict[str, Any]:
    return {"step": name, **more}


def hospital(
    root: Path,
    *,
    decline: float | None = None,
    demand: dict[str, Any] | None = None,
    away: dict[str, Any] | None = None,
    leave: dict[str, Any] | None = None,
    listed: bool = False,
    asks: bool = False,
    stay: float = 120,
    per_day: float = 24,
) -> tuple[Any, ListSink]:
    sink = ListSink()
    asked_for = {
        "service": "s5",
        "unless_asked": True,
        "documents_as": "wanted",
        "closes_as": "had",
    }
    asking = [
        step("ask", after=["stay"], how_long="param:five", asks_for=[asked_for]),
        step("told", after=["ask"], needs=[{"service": "s5"}]),
    ]
    order = {"resource": "ServiceRequest", "id": "order-{case}"}
    ward = {
        "offers": ["s1", "s4"],
        "roles": ["r1"],
        "demand": [
            {"source": "arrival", "service": "s1", "chain": "c"},
            {
                "source": "request",
                "service": "s4",
                "chain": "look",
                "here_only": True,
                **(demand or {}),
            },
        ],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    step("stay", how_long="param:stay"),
                    *(asking if asks else []),
                    step("leave", after=["told" if asks else "stay"], who=["r1"], **(leave or {})),
                ],
            },
            {
                "chain": "look",
                "patient_comes": False,
                "steps": [step("look", who=["r1"], how_long="param:five", hastens=["s5"])],
            },
        ],
        "templates": {
            "wanted": {**order, "body": {"status": "active", "intent": "order"}},
            "had": {**order, "body": {"status": "completed"}},
        },
    }
    workshop = {
        "offers": ["s5"],
        "roles": ["r2"],
        "ordering": "urgency_first",
        "demand": [{"source": "request", "service": "s5", "chain": "work"}],
        "chains": [
            {
                "chain": "work",
                "patient_comes": False,
                "steps": [
                    *(
                        [step("listed", how_long="param:day", until_hastened=True)]
                        if listed
                        else []
                    ),
                    step(
                        "work",
                        who=["r2"],
                        how_long="param:hour",
                        **({"after": ["listed"]} if listed else {}),
                    ),
                ],
            }
        ],
    }
    small = {
        "offers": ["s6"],
        "places": [{"kind": "p1", "name": "P {n}"}],
        "demand": [{"source": "request", "service": "s6", "chain": "visit", **(away or {})}],
        "chains": [
            {
                "chain": "visit",
                "steps": [
                    step("in", where="p1", holds={"acquire": ["place:p1"]}),
                    step("be-there", after=["in"], how_long="param:visit"),
                    step("out", after=["be-there"], holds={"release": ["place:p1"]}),
                ],
            }
        ],
    }
    behaviour = [
        {
            "name": "decline-share",
            "kind": "setting",
            "keyed_by": "relation",
            "by_key": {"default": {"value": decline or 0.0}},
            "traces_to": [],
            "confidence": "Assumed",
        }
    ]
    w = bench(
        root,
        {"w": ward, "shop": workshop, "small": small},
        [
            {"id": "w1", "definition": "w", "staff": {"r1": {"always": 2}}},
            {"id": "shop1", "definition": "shop", "staff": {"r2": {"always": 1}}},
            {"id": "small1", "definition": "small", "places": {"p1": 1}},
        ],
        [
            fixed("stay", stay),
            fixed("day", 24 * 60),
            fixed("five", 5),
            fixed("hour", 60),
            fixed("visit", 180),
        ],
        services=["s1"],
        shifts={"always": {"start": "00:00", "end": "24:00"}},
        behaviour=behaviour,
        per_day=per_day,
        seed=5,
        sink=sink,
        plugins=default_registry().resolve({"deferral": "by_rate"} if decline else {}),
    )
    install_stop(w)
    return w, sink


def on_the_ward(w: Any, count: int) -> list[Patient]:
    """Run until so many patients lie on the ward, and return them, first come first."""
    while True:
        here = [p for p in w.truth.query(Patient) if p.unit == "w1" and p.status == "in_care"]
        if len(here) >= count:
            return sorted(here, key=lambda p: p.arrived)[:count]
        run(w, w.clock.now + 5 * MIN)


def events(sink: ListSink, name: str) -> list[tuple[float, dict[str, Any]]]:
    return [
        (e.sim_time, e.payload)
        for e in sink.entries
        if isinstance(e.payload, dict) and e.payload.get("event") == name
    ]


def test_a_look_everyone_has_declined_ends_refused_where_content_says_so(tmp_path: Path) -> None:
    w, sink = hospital(tmp_path, decline=1.0, demand={"ends_when_declined": True}, stay=6000)
    (patient,) = on_the_ward(w, 1)
    asked = w.request_service("s4", "patient", patient.id, origin="Task/look")
    run(w, w.clock.now + HOUR)
    request = w.truth.require(Request, asked)
    assert request.status == "done"
    assert request.outcome.startswith("refused:")
    assert len(events(sink, "declined_by_all")) == 1


def test_a_look_everyone_has_declined_waits_on_where_content_says_nothing(tmp_path: Path) -> None:
    w, sink = hospital(tmp_path, decline=1.0, stay=6000)
    (patient,) = on_the_ward(w, 1)
    asked = w.request_service("s4", "patient", patient.id, origin="Task/look")
    run(w, w.clock.now + HOUR)
    assert w.truth.require(Request, asked).status != "done"
    assert not events(sink, "declined_by_all")


def test_work_rung_about_goes_ahead_of_work_asked_for_sooner(tmp_path: Path) -> None:
    w, sink = hospital(tmp_path, stay=6000)
    patients = on_the_ward(w, 4)
    asked = {p.id: w.request_service("s5", "patient", p.id, from_unit="w1") for p in patients}
    last = patients[-1]
    w.request_service("s4", "patient", last.id)  # someone sees the last, and rings about it
    run(w, w.clock.now + 6 * HOUR)
    closed = {p: w.truth.require(Request, r).closed for p, r in asked.items()}
    order = sorted(closed, key=lambda p: closed[p])
    assert order.index(last.id) == 1, "after the one already begun, before the two that waited"
    assert [p["services"] for _, p in events(sink, "hastened")] == [["s5"]]


def test_a_patient_waits_where_they_are_until_the_place_elsewhere_is_free(tmp_path: Path) -> None:
    w, _ = hospital(tmp_path, away={"waits_for_place": True, "returns": True}, stay=6000)
    first, second = on_the_ward(w, 2)
    w.request_service("s6", "patient", first.id, from_unit="w1")
    waiting = w.request_service("s6", "patient", second.id, from_unit="w1")
    run(w, w.clock.now + HOUR)
    assert w.truth.require(Patient, first.id).unit == "small1"
    assert w.truth.require(Patient, second.id).unit == "w1", "still where they were"
    run(w, w.clock.now + 3 * HOUR)
    assert w.truth.require(Patient, first.id).unit == "w1", "back, their stay there being open"
    assert w.truth.require(Patient, second.id).unit == "small1"
    run(w, w.clock.now + 3 * HOUR)
    assert w.truth.require(Request, waiting).status == "done"


def test_nobody_is_sent_home_while_a_place_elsewhere_is_asked_for(tmp_path: Path) -> None:
    w, _ = hospital(
        tmp_path,
        away={"waits_for_place": True, "returns": True},
        leave={"not_while_asked": ["s6"]},
        stay=30,
    )
    first, second = on_the_ward(w, 2)
    asked = [w.request_service("s6", "patient", p.id, from_unit="w1") for p in (first, second)]
    run(w, w.clock.now + 12 * HOUR)
    for patient, request in zip((first, second), asked, strict=True):
        gone = w.truth.require(Patient, patient.id)
        assert gone.status == "departed"
        assert gone.departed >= w.truth.require(Request, request).closed
    assert not [c for c in w.truth.query(Case, subject=first.id) if c.status == "active"]


def test_work_on_a_list_begins_when_someone_has_rung_about_it(tmp_path: Path) -> None:
    w, _ = hospital(tmp_path, listed=True, stay=6000)
    rung, left = on_the_ward(w, 2)
    asked = {p.id: w.request_service("s5", "patient", p.id, from_unit="w1") for p in (rung, left)}
    w.request_service("s4", "patient", rung.id)
    run(w, w.clock.now + 3 * HOUR)
    assert w.truth.require(Request, asked[rung.id]).status == "done"
    assert w.truth.require(Request, asked[left.id]).status != "done", "still on the list"


def test_the_record_shows_what_a_patient_waits_for_from_asking_to_having_it(
    tmp_path: Path,
) -> None:
    w, _ = hospital(tmp_path, asks=True, per_day=4)
    view = RecordView()
    Documenter(w, view, lambda s: datetime(2027, 3, 1) + timedelta(seconds=s))
    (patient,) = on_the_ward(w, 1)
    while not view.all("ServiceRequest"):
        run(w, w.clock.now + 5 * MIN)
    (order,) = view.all("ServiceRequest")
    assert order["status"] == "active" and w.truth.require(Patient, patient.id).unit == "w1"
    run(w, w.clock.now + 1.5 * HOUR)
    was = next(r for r in view.all("ServiceRequest") if r["id"] == order["id"])
    assert was["status"] == "completed"
    assert w.truth.require(Patient, patient.id).status == "departed"


def test_what_someone_asked_for_ahead_is_not_asked_for_again(tmp_path: Path) -> None:
    w, _ = hospital(tmp_path, asks=True, per_day=4)
    (patient,) = on_the_ward(w, 1)
    ahead = w.request_service("s5", "patient", patient.id, origin="Task/ahead")
    run(w, w.clock.now + 4 * HOUR)
    mine = [r.id for r in w.truth.query(Request, subject=patient.id) if r.service == "s5"]
    assert mine == [ahead]
    gone = w.truth.require(Patient, patient.id)
    closed = w.truth.require(Request, ahead).closed
    assert closed is not None and closed < 2 * HOUR + patient.arrived, "done during the stay"
    assert gone.departed - patient.arrived < 2.5 * HOUR, "so nothing was left to wait for"


def test_one_person_asked_for_three_things_does_them_one_after_another(tmp_path: Path) -> None:
    """Part 6, H115: what several systems ask for is one person's time."""
    w, sink = hospital(tmp_path, stay=6000)
    patients = on_the_ward(w, 3)
    for patient in patients:
        w.request_service("s5", "patient", patient.id, from_unit="w1")
    run(w, w.clock.now + 6 * HOUR)
    spans: dict[str, tuple[float, float]] = {}
    for entry in sink.entries:
        after = entry.payload.get("after") if isinstance(entry.payload, dict) else None
        if after and after.get("name") == "work" and after.get("finished") is not None:
            spans[after["id"]] = (after["started"], after["finished"])
    first, second, third = sorted(spans.values())
    assert first[1] <= second[0] and second[1] <= third[0]
