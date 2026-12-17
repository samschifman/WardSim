# SPDX-License-Identifier: Apache-2.0
"""Caseloads, places nobody can staff, the shortfall rules, and qualifications (H31)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Staffing

from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_world import Case, Person, Place, Request, StepState, World

MIN, HOUR = 60.0, 3600.0

WARD = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}],
    "caseload": [{"role": "r1", "limit": "param:limit", "places": ["nook"], "cover_service": "s3"}],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "admit",
                    "who": ["r1"],
                    "where": "nook",
                    "how_long": "param:ta",
                    "holds": {"acquire": ["place:nook"]},
                },
                {"step": "stay", "after": ["admit"], "how_long": "param:stay"},
                {
                    "step": "leave",
                    "who": ["r1"],
                    "after": ["stay"],
                    "how_long": "param:ta",
                    "holds": {"release": ["place:nook"]},
                },
            ],
        }
    ],
}
LIMIT = {
    "name": "limit",
    "kind": "staffing_limit",
    "value": {"dist": "fixed", "value": 2},
    "traces_to": [],
    "confidence": "Assumed",
}


def block(
    tmp_path: Path, *, staff: int = 3, nooks: int = 10, rule: str = "default", **unit: Any
) -> World:
    world = bench(
        tmp_path,
        {"u": {**WARD, **unit}},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": nooks},
                "staff": {"r1": {"always": staff}},
            }
        ],
        [fixed("ta", 10), fixed("stay", 600), fixed("cover", 30, "stand_in_time"), LIMIT],
        stand_ins=[{"service": "s3", "time": "param:cover"}],
        plugins=default_registry().resolve({"shortfall": rule}),
    )
    install_stop(world)
    return world


def staffing(world: World) -> Staffing:
    return world.truth.require(Staffing, "staffing/u1/r1")


def admit(world: World, count: int) -> list[str]:
    return [world.start_case("u1", "c", "patient", f"x{i}") for i in range(count)]


def test_ten_beds_and_staff_for_six_fill_six_and_hold_four_as_not_staffed(tmp_path: Path) -> None:
    world = block(tmp_path)
    admit(world, 10)
    run(world, HOUR)
    nooks = world.truth.query(Place, unit="u1")
    assert sum(b.status == "held" for b in nooks) == 6
    free = [b for b in nooks if b.status == "free"]
    assert len(free) == 4 and not any(b.staffed for b in free)
    record = staffing(world)
    assert (record.people, record.patients, record.not_staffed, record.over) == (3, 6, 4, 0)
    # Each carer is responsible for two and busy with at most one.
    for person in world.truth.query(Person, unit="u1"):
        assert len(person.responsible) == 2
    # The four waiting say why.
    assert all(
        world.truth.require(StepState, f"case/x{i}/1/admit").status in ("ready", "queued")
        for i in range(6, 10)
    )


def test_adding_a_person_opens_places_with_no_other_change(tmp_path: Path) -> None:
    world = block(tmp_path, staff=4)
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r1"})
    admit(world, 10)
    run(world, HOUR)
    assert sum(b.status == "held" for b in world.truth.query(Place, unit="u1")) == 6
    world.apply_change({"change": "staff_return", "unit": "u1", "role": "r1"})
    run(world, 2 * HOUR)
    assert sum(b.status == "held" for b in world.truth.query(Place, unit="u1")) == 8
    assert staffing(world).not_staffed == 2


def full_then_one_absent(tmp_path: Path, rule: str) -> World:
    world = block(tmp_path, nooks=6, rule=rule)
    admit(world, 6)
    run(world, HOUR)
    assert staffing(world).patients == 6
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r1"})
    return world


def test_spread_shares_the_patients_and_some_go_over_their_limit(tmp_path: Path) -> None:
    world = full_then_one_absent(tmp_path, "default")
    record = staffing(world)
    assert (record.people, record.patients, record.over, record.uncovered) == (2, 6, 2, 0)
    cases = world.truth.query(Case, unit="u1", status="active")
    assert all(c.carers.get("r1") for c in cases)  # nobody loses a carer
    run(world, 12 * HOUR)
    assert all(c.status == "done" for c in world.truth.all(Case))


def test_uncovered_leaves_patients_past_the_limit_with_nobody_and_their_work_waits(
    tmp_path: Path,
) -> None:
    world = full_then_one_absent(tmp_path, "uncovered")
    record = staffing(world)
    assert (record.over, record.uncovered) == (0, 2)
    nobody = [c for c in world.truth.query(Case, unit="u1", status="active") if not c.carers]
    assert len(nobody) == 2
    covered = [c for c in world.truth.query(Case, unit="u1", status="active") if c.carers]
    run(world, 14 * HOUR)
    assert all(c.status == "done" for c in world.truth.all(Case))
    # Their leaving needs a carer, and nobody was theirs: it began only once a covered patient
    # had left and someone had room.
    first_room = min(world.truth.require(StepState, f"{c.id}/leave").finished or 0 for c in covered)
    for case in nobody:
        started = world.truth.require(StepState, f"{case.id}/leave").started
        assert started is not None and started >= first_room


def test_call_in_shares_the_patients_and_asks_for_cover(tmp_path: Path) -> None:

    world = full_then_one_absent(tmp_path, "call_in")
    record = staffing(world)
    assert record.over == 2 and record.cover_request is not None
    asked = world.truth.require(Request, record.cover_request)
    assert asked.service == "s3" and asked.subject == "u1"


def test_a_step_that_requires_a_qualification_waits_for_someone_who_has_it(
    tmp_path: Path,
) -> None:
    steps = [dict(s) for s in WARD["chains"][0]["steps"]]  # type: ignore[index]
    steps[0]["requires"] = {"r1": ["q1"]}
    unit = {"caseload": [], "chains": [{"chain": "c", "steps": steps}]}
    nobody = block(tmp_path / "none", **unit)
    case = nobody.start_case("u1", "c", "patient", "x0")
    run(nobody, HOUR)
    assert nobody.truth.require(StepState, f"{case}/admit").status == "ready"
    # One of the three holds it: the step goes ahead with them.
    world = bench(
        tmp_path / "one",
        {"u": {**WARD, **unit}},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 10},
                "staff": {"r1": {"always": 3}},
                "qualified": {"q1": {"r1": {"always": 1}}},
            }
        ],
        [fixed("ta", 10), fixed("stay", 600), LIMIT],
    )
    install_stop(world)
    case = world.start_case("u1", "c", "patient", "x0")
    run(world, HOUR)
    admit_step = world.truth.require(StepState, f"{case}/admit")
    assert admit_step.status == "done" and admit_step.workers == ("u1/r1/always-1",)
    assert world.truth.require(Person, "u1/r1/always-1").qualifications == ("q1",)


def test_the_wait_for_a_qualification_names_its_cause(tmp_path: Path) -> None:
    from wardsim_kernel.clock import ClockSettings
    from wardsim_kernel.testing import FakeWall

    from wardsim_kernel import Kernel

    steps = [dict(s) for s in WARD["chains"][0]["steps"]]  # type: ignore[index]
    steps[0]["requires"] = {"r1": ["q1"]}
    sink = ListSink()
    kernel = Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink,
    )
    world = bench(
        tmp_path,
        {"u": {**WARD, "caseload": [], "chains": [{"chain": "c", "steps": steps}]}},
        [{"id": "u1", "definition": "u", "places": {"nook": 10}, "staff": {"r1": {"always": 3}}}],
        [fixed("ta", 10), fixed("stay", 600), LIMIT],
        kernel=kernel,
    )
    install_stop(world)
    world.start_case("u1", "c", "patient", "x0")
    run(world, HOUR)
    notes = [e.payload for e in sink.entries if e.payload.get("event") == "waiting_for"]
    assert notes and notes[0]["why"] == "qualification" and notes[0]["needs"] == ["q1"]


@pytest.mark.parametrize("rule", ["default", "uncovered", "call_in"])
def test_staff_rules_and_measures_work_with_caseloads_on(tmp_path: Path, rule: str) -> None:
    world = block(tmp_path, rule=rule)
    admit(world, 10)
    run(world, 30 * HOUR)
    measures = world.measures([], [])  # no log entries given: the form computes, empty
    assert "u1" in measures


def kernel(sink: ListSink | None = None) -> Kernel:
    return Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink or ListSink(),
    )


LEAVING = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}],
    "caseload": [{"role": "r1", "limit": "param:limit", "places": ["nook"]}],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "admit",
                    "who": ["r1"],
                    "where": "nook",
                    "how_long": "param:t",
                    "holds": {"acquire": ["place:nook"]},
                },
                {
                    "step": "leave",
                    "who": ["r1"],
                    "after": ["admit"],
                    "how_long": "param:t",
                    "holds": {"release": ["place:nook"]},
                },
                {"step": "wait", "after": ["leave"], "how_long": "param:wait"},
                {"step": "after", "who": ["r1"], "after": ["wait"], "how_long": "param:t"},
            ],
        }
    ],
}
CARER_LIMIT = {
    "name": "limit",
    "kind": "staffing_limit",
    "value": {"dist": "fixed", "value": 2},
    "traces_to": [],
    "confidence": "Assumed",
}


def leaving(tmp_path: Path) -> World:
    world = bench(
        tmp_path,
        {"u": LEAVING},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 4},
                "staff": {"r1": {"always": 2}},
                "may_work_in": {"r1": ["u2"]},
            },
            {"id": "u2", "definition": "u", "places": {"nook": 4}, "staff": {"r1": {"always": 1}}},
        ],
        [fixed("t", 10), fixed("wait", 60), fixed("walk", 5, "travel_time"), CARER_LIMIT],
        travel={"default": "param:walk"},
        kernel=kernel(),
    )
    install_stop(world)
    return world


def test_a_case_that_let_go_of_its_place_has_no_carer_left_over(tmp_path: Path) -> None:
    from wardsim_world import Case

    world = leaving(tmp_path)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 30 * MIN)  # admitted and left the nook; waiting
    assert world.truth.require(Case, case).carers == {}


def test_work_after_the_place_is_not_held_for_a_carer_who_has_been_moved(
    tmp_path: Path,
) -> None:
    from wardsim_world import Case, Person, StepState

    world = leaving(tmp_path)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 5 * MIN)
    carer = world.truth.require(Case, case).carers["r1"]
    run(world, 30 * MIN)
    accepted, _ = world.move_staff(carer, "u2")
    assert accepted and world.truth.require(Person, carer).unit == "u2"
    run(world, 3 * HOUR)
    assert world.truth.require(StepState, f"{case}/after").finished is not None


def test_a_case_with_no_place_left_is_not_let_into_a_closed_unit_by_an_old_carer(
    tmp_path: Path,
) -> None:
    from wardsim_world import Case

    world = leaving(tmp_path)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 30 * MIN)
    world.apply_change({"change": "close_unit", "unit": "u1"})
    stale = world.truth.require(Case, case)
    assert not world._room_for(stale, "u1", "nook")
