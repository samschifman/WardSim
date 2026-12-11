# SPDX-License-Identifier: Apache-2.0
"""Defects found by the reviews of part 2 (CHANGES_NEEDED §9 and §10), each with a test that
failed before its fix. Invented names only."""

from __future__ import annotations

from pathlib import Path

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_kernel import Kernel
from wardsim_world import Patient, Request, World

MIN = 60.0
HOUR = 3600.0


def kernel(sink: ListSink | None = None) -> Kernel:
    return Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink or ListSink(),
    )


# --------------------------------------------------------------- E1: escorts freed any way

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


def test_e1_an_escort_back_from_absence_takes_the_patient_waiting(tmp_path: Path) -> None:
    world = moving(tmp_path)
    world.apply_change({"change": "staff_absent", "unit": "p1", "role": "r3"})
    patient = world.admit("door", 0)
    run(world, 30 * MIN)
    assert [r.subject for r in world.truth.query(Request, status="awaiting_escort")] == [patient]
    world.apply_change({"change": "staff_return", "unit": "p1", "role": "r3"})
    run(world, 31 * MIN)
    assert world.truth.require(Patient, patient).transit_by == "p1/r3/always-1"


# ------------------------------------------------- E2, E13: closing and opening a unit


def closed(world: World) -> bool:
    from wardsim_world.entities import Closure

    return world.truth.get(Closure, "closure/f1") is not None


def test_e2_opening_a_unit_ends_a_closure_that_had_an_end(tmp_path: Path) -> None:
    world = moving(tmp_path)
    world.apply_change({"change": "close_unit", "unit": "f1", "hours": 2})
    run(world, 1 * HOUR)
    assert closed(world)
    world.apply_change({"change": "open_unit", "unit": "f1"})
    assert not closed(world)


def test_e2_an_earlier_closures_end_does_not_open_a_later_closure_with_none(
    tmp_path: Path,
) -> None:
    world = moving(tmp_path)
    world.apply_change({"change": "close_unit", "unit": "f1", "hours": 1})
    run(world, 30 * MIN)
    world.apply_change({"change": "close_unit", "unit": "f1"})  # closed again, no end
    run(world, 2 * HOUR)
    assert closed(world)


def test_e13_a_timed_closure_opens_by_itself_at_its_end(tmp_path: Path) -> None:
    world = moving(tmp_path)
    world.apply_change({"change": "close_unit", "unit": "f1", "hours": 1})
    run(world, 59 * MIN)
    assert closed(world)
    run(world, 61 * MIN)
    assert not closed(world)


def test_e13_nobody_new_takes_a_place_while_closed_and_does_once_open(tmp_path: Path) -> None:
    from wardsim_world import Case, StepState

    world = moving(tmp_path)
    world.apply_change({"change": "close_unit", "unit": "f1"})
    world.admit("door", 0)
    run(world, 2 * HOUR)
    far = next(c for c in world.truth.all(Case) if c.unit == "f1")
    assert not far.held  # no nook held or taken in a closed unit
    assert world.truth.require(StepState, f"{far.id}/b").started is None
    world.apply_change({"change": "open_unit", "unit": "f1"})
    run(world, 2 * HOUR + 1)
    assert world.truth.require(StepState, f"{far.id}/b").started == 2 * HOUR


# ----------------------------------------- E5: a thing used and released by a step is freed once

HELD = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}],
    "equipment": [{"kind": "gizmo", "name": "Gizmo {n}", "cleaned": "param:clean"}],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "start",
                    "who": ["r1"],
                    "with_what": ["gizmo"],
                    "how_long": "param:t",
                    "holds": {"acquire": ["equipment:gizmo"]},
                },
                {
                    "step": "stop",
                    "who": ["r1"],
                    "after": ["start"],
                    "with_what": ["gizmo"],
                    "how_long": "param:t",
                    "holds": {"release": ["equipment:gizmo"]},
                },
            ],
        }
    ],
}


def test_e5_a_device_used_and_released_by_one_step_is_cleaned_once(tmp_path: Path) -> None:
    sink = ListSink()
    world = bench(
        tmp_path,
        {"u": HELD},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 1},
                "staff": {"r1": {"always": 1}},
                "equipment": {"gizmo": 1},
            }
        ],
        [fixed("t", 10), fixed("clean", 5)],
        kernel=kernel(sink),
    )
    install_stop(world)
    world.start_case("u1", "c", "patient", "x")
    run(world, HOUR)
    cleanings = [e for e in sink.entries if e.payload.get("event") == "device_cleaning"]
    assert len(cleanings) == 1


# ------------------------------------- E6: an interrupted step lets go of its place and devices

USING = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}],
    "equipment": [{"kind": "gizmo", "name": "Gizmo {n}"}],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "a",
                    "who": ["r1"],
                    "where": "nook",
                    "with_what": ["gizmo"],
                    "how_long": "param:t",
                }
            ],
        }
    ],
}


def test_e6_an_interrupted_step_leaves_no_place_or_device_held_for_ever(tmp_path: Path) -> None:
    from wardsim_world import Equipment, Place

    world = bench(
        tmp_path,
        {"u": USING},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 2},
                "staff": {"r1": {"always": 1}},
                "equipment": {"gizmo": 2},
            }
        ],
        [fixed("t", 10)],
        kernel=kernel(),
    )
    install_stop(world)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 4 * MIN)
    assert world.interrupt(f"{case}/a") is True
    run(world, HOUR)
    assert all(p.status == "free" for p in world.truth.query(Place, unit="u1"))
    assert all(e.status == "free" for e in world.truth.query(Equipment, unit="u1"))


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


def test_e6_an_interrupted_step_that_reserves_restarts_and_keeps_its_reservation(
    tmp_path: Path,
) -> None:
    from wardsim_world import Case, Place, StepState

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
        services=["s1"],
    )
    install_stop(world)
    patient = world.admit("door", 0)
    run(world, 4 * MIN)
    case = next(c for c in world.truth.all(Case) if c.unit == "n1")
    assert world.interrupt(f"{case.id}/find") is True
    run(world, 9 * MIN)  # restarted, still with the one place it reserved
    reserved = [p for p in world.truth.query(Place, unit="f1") if p.status == "held"]
    assert len(reserved) == 1 and world.truth.require(Patient, patient).reserved == reserved[0].id
    run(world, HOUR)
    assert world.truth.require(StepState, f"{case.id}/find").finished == 10 * MIN


# ---------------------------------- E7: the same seed gives the same log in any process

HASHED = r"""
import hashlib, json, sys
from pathlib import Path
from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
sys.path.insert(0, sys.argv[2])
from test_review_fixes import kernel

unit = {
    "offers": ["s1"], "roles": ["r1"],
    "places": [{"kind": "nook"}, {"kind": "chair"}, {"kind": "trolley"}],
    "caseload": [{"role": "r1", "limit": "param:limit", "places": ["trolley", "nook", "chair"]}],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [{"chain": "c", "steps": [
        {"step": "a", "who": ["r1"], "where": "nook", "how_long": "param:t",
         "holds": {"acquire": ["place:nook"]}},
        {"step": "b", "who": ["r1"], "after": ["a"], "how_long": "param:t",
         "holds": {"release": ["place:nook"]}}]}],
}
limit = {"name": "limit", "kind": "staffing_limit", "value": {"dist": "fixed", "value": 2},
         "traces_to": [], "confidence": "Assumed"}
sink = ListSink()
world = bench(Path(sys.argv[1]), {"u": unit},
              [{"id": "u1", "definition": "u", "places": {"nook": 3, "chair": 3, "trolley": 3},
                "staff": {"r1": {"always": 2}}}],
              [fixed("t", 25), limit], per_day=60, kernel=kernel(sink))
install_stop(world)
run(world, 86400)
digest = hashlib.sha256()
for e in sink.entries:
    digest.update(json.dumps([e.seq, e.payload], sort_keys=True, default=str).encode())
print(len(sink.entries), digest.hexdigest())
"""


def test_e7_the_log_does_not_depend_on_the_processes_hash_seed(tmp_path: Path) -> None:
    import os
    import subprocess
    import sys

    script = tmp_path / "hashed.py"
    script.write_text(HASHED)
    here = str(Path(__file__).parent)
    outs = []
    for seed in ("1", "2", "3"):
        out = subprocess.run(
            [sys.executable, str(script), str(tmp_path / seed), here],
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=True,
        )
        outs.append(out.stdout.strip())
    assert len(set(outs)) == 1, outs


# ------------------------------------- E8: carers once a case has let go of its caseload place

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
LIMIT = {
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
        [fixed("t", 10), fixed("wait", 60), fixed("walk", 5, "travel_time"), LIMIT],
        travel={"default": "param:walk"},
        kernel=kernel(),
    )
    install_stop(world)
    return world


def test_e8_a_case_that_let_go_of_its_place_has_no_carer_left_over(tmp_path: Path) -> None:
    from wardsim_world import Case

    world = leaving(tmp_path)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 30 * MIN)  # admitted and left the nook; waiting
    assert world.truth.require(Case, case).carers == {}


def test_e8_work_after_the_place_is_not_held_for_a_carer_who_has_been_moved(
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


def test_e8_a_case_with_no_place_left_is_not_let_into_a_closed_unit_by_an_old_carer(
    tmp_path: Path,
) -> None:
    from wardsim_world import Case

    world = leaving(tmp_path)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 30 * MIN)
    world.apply_change({"change": "close_unit", "unit": "u1"})
    stale = world.truth.require(Case, case)
    assert not world._room_for(stale, "u1", "nook")


# ------------------------------------------- E9: a reservation outlives a patient who leaves


def test_e9_a_patient_who_leaves_with_a_place_reserved_lets_it_go(tmp_path: Path) -> None:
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


# ----------------------------------- E10: two trips asked for at once by one step, with escorts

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


def test_e10_two_trips_at_once_go_one_after_the_other_and_no_escort_is_lost(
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


# ------------------------------- E12: a wait is noted once a spell, and a snapshot keeps the notes

QUALIFIED = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "a", "who": ["r1"], "requires": {"r1": ["q2"]}, "how_long": "param:t"},
                {
                    "step": "b",
                    "who": ["r1"],
                    "after": ["a"],
                    "requires": {"r1": ["q2"]},
                    "how_long": "param:t",
                },
            ],
        }
    ],
}


def qualified(tmp_path: Path, sink: ListSink) -> World:
    world = bench(
        tmp_path,
        {"u": QUALIFIED},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}}}],
        [fixed("t", 10)],
        kernel=kernel(sink),
    )
    install_stop(world)
    return world


def test_e12_a_cause_met_again_after_work_has_moved_on_is_noted_again(tmp_path: Path) -> None:
    from wardsim_world import Person

    sink = ListSink()
    world = qualified(tmp_path, sink)
    person = world.truth.query(Person, unit="u1")[0]
    world.start_case("u1", "c", "patient", "x")
    run(world, 5 * MIN)
    world._set(world.truth.require(Person, person.id), qualifications=("q2",))
    world._dispatch("u1")
    run(world, 6 * MIN)
    world._set(world.truth.require(Person, person.id), qualifications=())
    run(world, HOUR)
    waits = [
        e
        for e in sink.entries
        if e.payload.get("event") == "waiting_for" and e.payload.get("why") == "qualification"
    ]
    assert [w.payload["step"] for w in waits] == ["a", "b"]


def test_e12_what_has_been_noted_is_in_a_snapshot(tmp_path: Path) -> None:
    sink = ListSink()
    world = qualified(tmp_path, sink)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 5 * MIN)
    notes = world.kernel.snapshot()["parts"]["world_notes"]
    assert notes["waits"] == {case: ["qualification"]}
    world._load_notes({"waits": {}, "noticed": [], "misled": []})
    world._load_notes(notes)
    assert world._noted_waits == {case: {"qualification"}}


# ------------------------------------------------- E13: a booking source fills its sessions

BOOKED = {
    "offers": ["s2"],
    "roles": ["r1"],
    "places": [{"kind": "room"}],
    "demand": [
        {
            "source": "booking",
            "service": "s2",
            "chain": "visit",
            "books": {
                "place": "room",
                "duration": "param:slot",
                "sessions": ["param:session"],
            },
        }
    ],
    "chains": [
        {
            "chain": "visit",
            "steps": [
                {"step": "arrive", "point": "p1"},
                {
                    "step": "see",
                    "after": ["arrive"],
                    "who": ["r1"],
                    "where": "room",
                    "how_long": "param:t",
                },
            ],
        }
    ],
}
SESSION = {
    "name": "session",
    "kind": "hours",
    "value": {
        "dist": "hours",
        "days": ["mon", "tue", "wed", "thu", "fri"],
        "start": "08:00",
        "end": "10:00",
    },
    "traces_to": [],
    "confidence": "Assumed",
}


def booked(tmp_path: Path, sink: ListSink) -> World:
    world = bench(
        tmp_path,
        {"u": BOOKED},
        [
            {
                "id": "c1",
                "definition": "u",
                "places": {"room": 2},
                "staff": {"r1": {"always": 2}},
            }
        ],
        [fixed("slot", 30), fixed("t", 20), fixed("decide", 5, "stand_in_time"), SESSION],
        stand_ins=[{"service": "s1", "time": "param:decide"}],
        kernel=kernel(sink),
        services=["s2"],
        sources=[{"source": "planned", "kind": "booking", "service": "s2", "journeys": ["j"]}],
    )
    install_stop(world)
    return world


def test_e13_a_booking_source_fills_each_session_slot_after_slot_a_day_ahead(
    tmp_path: Path,
) -> None:
    from wardsim_world import Booking

    sink = ListSink()
    world = booked(tmp_path, sink)
    run(world, 2 * 24 * HOUR)
    bookings = sorted(world.truth.all(Booking), key=lambda b: (b.start, b.id))
    # Two rooms, a two-hour session, half-hour slots: eight a weekday, starting the second day.
    starts = sorted({b.start % (24 * HOUR) / HOUR for b in bookings})
    assert starts == [8.0, 8.5, 9.0, 9.5]
    by_day: dict[int, int] = {}
    for b in bookings:
        by_day[int(b.start // (24 * HOUR))] = by_day.get(int(b.start // (24 * HOUR)), 0) + 1
    assert by_day.get(1) == 8
    seen = [
        e
        for e in sink.entries
        if e.payload.get("event") == "point" and e.payload.get("point") == "p1"
    ]
    assert len(seen) >= 8  # each came, and was seen in their slot


def test_e13_a_step_that_reserves_waits_while_nothing_is_free_and_logs_why(
    tmp_path: Path,
) -> None:
    from wardsim_world import Case, Place, StepState

    sink = ListSink()
    world = bench(
        tmp_path,
        RESERVING,
        [
            {"id": "n1", "definition": "near", "staff": {"r1": {"always": 1}}},
            {
                "id": "f1",
                "definition": "far",
                "places": {"nook": 1},
                "staff": {"r2": {"always": 1}},
            },
        ],
        [fixed("ta", 10), fixed("tb", 20)],
        kernel=kernel(sink),
        services=["s1"],
    )
    install_stop(world)
    (only,) = world.truth.query(Place, unit="f1")
    world._set(only, status="held", owner="someone-else")
    world.admit("door", 0)
    run(world, HOUR)
    case = next(c for c in world.truth.all(Case) if c.unit == "n1")
    assert world.truth.require(StepState, f"{case.id}/find").started is None
    whys = [e.payload.get("why") for e in sink.entries if e.payload.get("event") == "waiting_for"]
    assert "no_place_free" in whys
    world._free(only.id)
    world._dispatch("n1")
    run(world, 2 * HOUR)
    assert world.truth.require(StepState, f"{case.id}/find").finished is not None
