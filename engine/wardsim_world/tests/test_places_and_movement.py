# SPDX-License-Identifier: Apache-2.0
"""A patient between units is somewhere, and waiting has a place (H36). Invented names only."""

from __future__ import annotations

from pathlib import Path

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_kernel import Kernel
from wardsim_world import Case, Patient, Person, Place, Request, StepState, World

MIN = 60.0

UNITS = {
    "near": {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:ta"}]}],
    },
    "far": {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "nook"}],
        "demand": [{"source": "request", "service": "s2", "chain": "c2"}],
        "chains": [
            {
                "chain": "c2",
                "steps": [{"step": "b", "who": ["r2"], "where": "nook", "how_long": "param:tb"}],
            }
        ],
    },
    "movers": {"roles": ["r3"]},
}


def hospital(tmp_path: Path, movers: int = 1) -> tuple[World, ListSink]:
    sink = ListSink()
    kernel = Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink,
    )
    world = bench(
        tmp_path,
        UNITS,
        [
            {"id": "n1", "definition": "near", "staff": {"r1": {"always": 2}}},
            {
                "id": "f1",
                "definition": "far",
                "places": {"nook": 4},
                "staff": {"r2": {"always": 2}},
            },
            {"id": "p1", "definition": "movers", "staff": {"r3": {"always": movers}}},
        ],
        [fixed("ta", 10), fixed("tb", 20), fixed("walk", 7, "travel_time")],
        travel={"default": "param:walk", "escort": {"unit": "p1", "role": "r3"}},
        kernel=kernel,
        services=["s1", "s2"],
    )
    install_stop(world)
    return world, sink


def test_a_patient_moving_between_units_is_in_neither_and_with_whoever_moves_them(
    tmp_path: Path,
) -> None:
    world, sink = hospital(tmp_path)
    patient = world.admit("door", 0)
    run(world, 10 * MIN + 1)
    on_the_way = world.truth.require(Patient, patient)
    assert on_the_way.unit is None  # in neither unit
    assert (on_the_way.transit_from, on_the_way.transit_to, on_the_way.transit_by) == (
        "n1",
        "f1",
        "p1/r3/always-1",
    )
    assert world.truth.require(Person, "p1/r3/always-1").status == "busy"
    # A place is held for them there; none of their work there has begun.
    far = next(c for c in world.truth.all(Case) if c.unit == "f1")
    assert len(far.held) == 1 and world.truth.require(Place, far.held[0]).owner == far.id
    assert all(s.status == "waiting" for s in world.steps_of(far.id))
    run(world, 18 * MIN)
    arrived = world.truth.require(Patient, patient)
    assert arrived.unit == "f1" and arrived.transit_to is None
    assert world.truth.require(StepState, f"{far.id}/b").started == 17 * MIN
    run(world, 40 * MIN)
    assert world.truth.require(Person, "p1/r3/always-1").status == "free"  # walked back
    transit = [e.payload for e in sink.entries if e.payload.get("event") == "transit"]
    assert transit and transit[0]["by"] == "p1/r3/always-1"


def test_with_one_porter_the_second_patient_waits_for_them_to_come_back(tmp_path: Path) -> None:
    world, sink = hospital(tmp_path)
    first, second = world.admit("door", 0), world.admit("door", 1)
    run(world, 12 * MIN)
    assert world.truth.require(Patient, first).transit_by == "p1/r3/always-1"
    waiting = world.truth.query(Request, status="awaiting_escort")
    assert [r.subject for r in waiting] == [second]
    assert world.truth.require(Patient, second).unit == "n1"  # still where they were
    run(world, 30 * MIN)
    # The mover took the first (10 min), walked there and back (7 + 7): the second goes at 24.
    note = [
        e
        for e in sink.entries
        if e.payload.get("event") == "transit" and e.payload["subject"] == second
    ]
    assert note and note[0].sim_time == 24 * MIN


SEATED = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [
        {"kind": "room"},
        {"kind": "chair", "waiting": True},
        {"kind": "corridor", "waiting": True},
    ],
    "waiting": ["chair", "corridor"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [{"step": "see", "who": ["r1"], "where": "room", "how_long": "param:ta"}],
        }
    ],
}


def test_a_waiting_area_of_ten_holds_ten_and_the_eleventh_waits_where_content_says(
    tmp_path: Path,
) -> None:
    world = bench(
        tmp_path,
        {"u": SEATED},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"room": 1, "chair": 10, "corridor": 1},
                "staff": {"r1": {"always": 1}},
            }
        ],
        [fixed("ta", 30)],
    )
    install_stop(world)
    for i in range(13):
        world.admit("door", i)
    run(world, 1 * MIN)
    places = world.truth.query(Place, unit="u1")
    chairs = [p for p in places if p.place_kind == "chair" and p.status == "held"]
    corridor = [p for p in places if p.place_kind == "corridor" and p.status == "held"]
    assert len(chairs) == 10 and len(corridor) == 1  # one is seen; ten sit; one in the corridor
    unseated = [
        c
        for c in world.truth.query(Case, unit="u1", status="active")
        if c.seat is None and not any(s.status == "in_progress" for s in world.steps_of(c.id))
    ]
    assert len(unseated) == 1  # the last stands
    run(world, 31 * MIN)
    # The first is done, the next goes in: their chair is taken by the one in the corridor's turn.
    chairs = [
        p
        for p in world.truth.query(Place, unit="u1")
        if p.place_kind == "chair" and p.status == "held"
    ]
    assert len(chairs) == 10


def test_a_unit_with_no_waiting_area_behaves_as_before(tmp_path: Path) -> None:
    plain = {**SEATED, "places": [{"kind": "room"}], "waiting": []}
    world = bench(
        tmp_path,
        {"u": plain},
        [{"id": "u1", "definition": "u", "places": {"room": 1}, "staff": {"r1": {"always": 1}}}],
        [fixed("ta", 30)],
    )
    install_stop(world)
    for i in range(3):
        world.admit("door", i)
    run(world, 2 * 60 * MIN)
    assert all(c.seat is None for c in world.truth.all(Case))
    assert sum(c.status == "done" for c in world.truth.all(Case)) == 3


HOUR = 3600.0


def kernel(sink: ListSink | None = None) -> Kernel:
    return Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink or ListSink(),
    )


MOVING = {
    "near": {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:ta"}]}],
    },
    "far": {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "nook"}],
        "demand": [{"source": "request", "service": "s2", "chain": "c2"}],
        "chains": [
            {
                "chain": "c2",
                "steps": [{"step": "b", "who": ["r2"], "where": "nook", "how_long": "param:tb"}],
            }
        ],
    },
    "movers": {"roles": ["r3"]},
}


RESERVING = {
    "near": {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "find",
                        "who": ["r1"],
                        "reserves": {"service": "s2", "kind": "nook"},
                        "how_long": "param:ta",
                    }
                ],
            }
        ],
    },
    "far": MOVING["far"],
}


def moving(tmp_path: Path) -> World:
    world = bench(
        tmp_path,
        MOVING,
        [
            {"id": "n1", "definition": "near", "staff": {"r1": {"always": 2}}},
            {
                "id": "f1",
                "definition": "far",
                "places": {"nook": 4},
                "staff": {"r2": {"always": 2}},
            },
            {"id": "p1", "definition": "movers", "staff": {"r3": {"always": 1}}},
        ],
        [fixed("ta", 10), fixed("tb", 20), fixed("walk", 7, "travel_time")],
        travel={"default": "param:walk", "escort": {"unit": "p1", "role": "r3"}},
        kernel=kernel(),
        services=["s1", "s2"],
    )
    install_stop(world)
    return world


def test_an_escort_back_from_absence_takes_the_patient_waiting(tmp_path: Path) -> None:
    world = moving(tmp_path)
    world.apply_change({"change": "staff_absent", "unit": "p1", "role": "r3"})
    patient = world.admit("door", 0)
    run(world, 30 * MIN)
    assert [r.subject for r in world.truth.query(Request, status="awaiting_escort")] == [patient]
    world.apply_change({"change": "staff_return", "unit": "p1", "role": "r3"})
    run(world, 31 * MIN)
    assert world.truth.require(Patient, patient).transit_by == "p1/r3/always-1"


def test_a_patient_who_leaves_with_a_place_reserved_lets_it_go(tmp_path: Path) -> None:
    from wardsim_world import Place

    world = bench(
        tmp_path,
        RESERVING,
        [
            {"id": "n1", "definition": "near", "staff": {"r1": {"always": 1}}},
            {
                "id": "f1",
                "definition": "far",
                "places": {"nook": 2},
                "staff": {"r2": {"always": 1}},
            },
        ],
        [fixed("ta", 10), fixed("tb", 20)],
        kernel=kernel(),
        services=["s1"],  # their journey never asks for the service the place was held for
    )
    install_stop(world)
    patient = world.admit("door", 0)
    run(world, 2 * HOUR)
    assert world.truth.get(Patient, patient) is None or (
        world.truth.require(Patient, patient).status == "departed"
    )
    assert all(p.status == "free" for p in world.truth.query(Place, unit="f1"))


TWO_TRIPS = {
    "near": {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "a",
                        "who": ["r1"],
                        "how_long": "param:ta",
                        "asks_for": [{"service": "s2"}, {"service": "s3"}],
                    }
                ],
            }
        ],
    },
    "far": MOVING["far"],
    "other": {
        "offers": ["s3"],
        "roles": ["r2"],
        "demand": [{"source": "request", "service": "s3", "chain": "c3"}],
        "chains": [
            {"chain": "c3", "steps": [{"step": "d", "who": ["r2"], "how_long": "param:tb"}]}
        ],
    },
    "movers": {"roles": ["r3"]},
}


def test_two_trips_at_once_go_one_after_the_other_and_no_escort_is_lost(
    tmp_path: Path,
) -> None:
    from wardsim_world import Person

    world = bench(
        tmp_path,
        TWO_TRIPS,
        [
            {"id": "n1", "definition": "near", "staff": {"r1": {"always": 1}}},
            {
                "id": "f1",
                "definition": "far",
                "places": {"nook": 2},
                "staff": {"r2": {"always": 1}},
            },
            {"id": "o1", "definition": "other", "staff": {"r2": {"always": 1}}},
            {"id": "p1", "definition": "movers", "staff": {"r3": {"always": 2}}},
        ],
        [fixed("ta", 10), fixed("tb", 20), fixed("walk", 7, "travel_time")],
        travel={"default": "param:walk", "escort": {"unit": "p1", "role": "r3"}},
        kernel=kernel(),
        services=["s1"],
    )
    install_stop(world)
    patient = world.admit("door", 0)
    run(world, 12 * HOUR)
    assert all(p.status == "free" for p in world.truth.query(Person, unit="p1"))
    seen = world.truth.get(Patient, patient)
    assert seen is None or seen.transit_to is None
