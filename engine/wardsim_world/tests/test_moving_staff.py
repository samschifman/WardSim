# SPDX-License-Identifier: Apache-2.0
"""Staff moved between units, absence with a reason, and the roster ahead of time (H32)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_record.base import EXT_HOME_UNIT
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Staffing

from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Person, Place, Request, World

MIN, HOUR = 60.0, 3600.0
START = datetime(2027, 3, 1, tzinfo=UTC)

WARD = {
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
PARAMETERS = [
    fixed("ta", 10),
    fixed("stay", 600),
    fixed("decide", 15, "stand_in_time"),
    fixed("walk", 5, "travel_time"),
    {
        "name": "limit",
        "kind": "staffing_limit",
        "value": {"dist": "fixed", "value": 2},
        "traces_to": [],
        "confidence": "Assumed",
    },
]


def hospital(tmp_path: Path, *, rule: str = "default", allowed: bool = True) -> dict[str, Any]:
    sink = ListSink()
    kernel = Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink,
    )
    world = bench(
        tmp_path,
        {"u": WARD},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 8},
                "staff": {"r1": {"always": 4}},
                "may_work_in": {"r1": ["u2"] if allowed else []},
            },
            {"id": "u2", "definition": "u", "places": {"nook": 8}, "staff": {"r1": {"always": 1}}},
        ],
        PARAMETERS,
        stand_ins=[{"service": "s2", "time": "param:decide"}],
        travel={"default": "param:walk"},
        kernel=kernel,
        build=False,
        plugins=default_registry().resolve({"staff_move": rule}),
    )
    # The move service and the reasons someone may be absent are the hospital's to say.
    object.__setattr__(world.hospital, "staff_move_service", "s2")
    object.__setattr__(world.hospital, "absence_reasons", {"sick": "Called in sick"})
    view = RecordView()
    Documenter(world, view, lambda s: START + timedelta(seconds=s)).write_static()
    world.build()
    install_stop(world)
    return {"world": world, "view": view, "sink": sink}


def held(world: World, unit: str) -> int:
    return sum(p.status == "held" for p in world.truth.query(Place, unit=unit))


def fill(world: World, unit: str, count: int, prefix: str) -> None:
    for i in range(count):
        world.start_case(unit, "c", "patient", f"{prefix}{i}")


def test_a_script_that_moves_two_nurses_opens_places_in_one_unit_and_shorts_the_other(
    tmp_path: Path,
) -> None:
    made = hospital(tmp_path)
    world, view, sink = made["world"], made["view"], made["sink"]
    fill(world, "u1", 6, "a")
    fill(world, "u2", 6, "b")
    run(world, HOUR)
    assert (held(world, "u1"), held(world, "u2")) == (6, 2)  # u2 has one carer: room for two
    world.apply_change({"change": "move_staff", "from": "u1", "to": "u2", "role": "r1", "count": 2})
    run(world, 2 * HOUR)
    # The second unit opens places for the two who came...
    assert held(world, "u2") == 6
    # ...and the first applies its shortfall rule: two carers for six patients, spread.
    first = world.truth.require(Staffing, "staffing/u1/r1")
    assert (first.people, first.patients, first.over) == (2, 6, 2)
    # In the truth, the log and the record.
    moved = [p for p in world.truth.query(Person, unit="u2") if p.home_unit == "u1"]
    assert len(moved) == 2 and all(p.status != "travelling" for p in moved)
    notes = [e.payload for e in sink.entries if e.payload.get("event") == "staff_move"]
    assert len(notes) == 2 and all(n["accepted"] and n["by"] == "disruption" for n in notes)
    from wardsim_record.ids import fhir_id

    role = view.get("PractitionerRole", fhir_id(f"role-{moved[0].id}"))
    assert role is not None and role["location"] == [{"reference": "Location/u2"}]
    assert {"url": EXT_HOME_UNIT, "valueReference": {"reference": "Location/u1"}} in role[
        "extension"
    ]


def test_a_move_for_a_time_ends_and_the_person_goes_home(tmp_path: Path) -> None:
    world = hospital(tmp_path)["world"]
    world.apply_change(
        {"change": "move_staff", "from": "u1", "to": "u2", "role": "r1", "count": 1, "hours": 2}
    )
    run(world, HOUR)
    assert len(world.truth.query(Person, unit="u2")) == 2
    run(world, 3 * HOUR)
    assert len(world.truth.query(Person, unit="u2")) == 1
    assert all(p.unit == p.home_unit for p in world.truth.all(Person))


def ask_for_a_move(world: World, person: str, to: str) -> str:
    return world.request_service("s2", "person", person, location=to, origin="Task/agent-ask")


def test_a_move_asked_for_by_an_agent_is_accepted_by_rule_and_logged_with_its_cause(
    tmp_path: Path,
) -> None:
    made = hospital(tmp_path)
    world, sink = made["world"], made["sink"]
    request = ask_for_a_move(world, "u1/r1/always-1", "u2")
    run(world, HOUR)
    assert world.truth.require(Person, "u1/r1/always-1").unit == "u2"
    assert world.truth.require(Request, request).outcome == "accepted"
    (note,) = [e.payload for e in sink.entries if e.payload.get("event") == "staff_move"]
    assert note["request"] == request and note["by"] == "Task/agent-ask" and note["accepted"]


def test_a_move_somewhere_a_person_may_not_work_is_refused_and_says_why(tmp_path: Path) -> None:
    made = hospital(tmp_path, allowed=False)
    world, sink = made["world"], made["sink"]
    request = ask_for_a_move(world, "u1/r1/always-1", "u2")
    run(world, HOUR)
    assert world.truth.require(Person, "u1/r1/always-1").unit == "u1"
    assert world.truth.require(Request, request).outcome == "refused:not-allowed"
    (note,) = [e.payload for e in sink.entries if e.payload.get("event") == "staff_move"]
    assert note["accepted"] is False and note["reason"] == "not-allowed"


def test_keep_cover_refuses_a_move_that_would_leave_the_unit_short(tmp_path: Path) -> None:
    made = hospital(tmp_path, rule="keep_cover")
    world = made["world"]
    fill(world, "u1", 8, "a")  # four carers, eight patients: nobody to spare
    run(world, HOUR)
    request = ask_for_a_move(world, "u1/r1/always-1", "u2")
    run(world, 2 * HOUR)
    outcome = world.truth.require(Request, request).outcome
    assert outcome in ("refused:would-leave-short", "refused:busy")


def test_an_absence_carries_its_reason_into_the_record(tmp_path: Path) -> None:
    made = hospital(tmp_path)
    world, view = made["world"], made["view"]
    run(world, HOUR)
    world.apply_change({"change": "staff_absent", "unit": "u2", "role": "r1", "reason": "sick"})
    run(world, 2 * HOUR)
    person = world.truth.require(Person, "u2/r1/always-1")
    assert (person.status, person.absence, person.absent_since) == ("absent", "sick", HOUR)
    from wardsim_record.ids import fhir_id

    role = view.get("PractitionerRole", fhir_id("role-u2/r1/always-1"))
    assert role is not None and role["active"] is False
    assert role["notAvailable"][0]["description"] == "Called in sick"
    assert role["notAvailable"][0]["during"]["start"].startswith("2027-03-01T01:00")


def test_the_roster_gives_every_persons_shifts_ahead_and_what_scripts_plan(tmp_path: Path) -> None:
    world = hospital(tmp_path)["world"]
    world.schedule_disruption(
        5 * HOUR, [{"change": "staff_absent", "unit": "u1", "role": "r1", "reason": "sick"}]
    )
    roster = world.roster(until=48 * HOUR)
    assert set(roster["people"]) == {p.id for p in world.truth.all(Person)}
    assert roster["people"]["u1/r1/always-1"]["shifts"] == [[0.0, 48 * HOUR]]
    assert roster["planned"] == [
        {"at": 5 * HOUR, "change": "staff_absent", "unit": "u1", "role": "r1", "reason": "sick"}
    ]


def test_e4_a_person_lent_for_a_time_goes_home_though_off_shift_when_it_is_up(
    tmp_path: Path,
) -> None:
    world = hospital(tmp_path)["world"]
    world.apply_change(
        {"change": "move_staff", "from": "u1", "to": "u2", "role": "r1", "count": 1, "hours": 2}
    )
    run(world, HOUR)
    (lent,) = [p for p in world.truth.query(Person, unit="u2") if p.home_unit == "u1"]
    world._set(lent, on_shift=False)  # their shift has ended before the time is up
    run(world, 3 * HOUR)
    assert world.truth.require(Person, lent.id).unit == "u1"


def test_e4_one_busy_when_the_time_is_up_goes_home_when_free_and_the_truth_says_so(
    tmp_path: Path,
) -> None:
    world = hospital(tmp_path)["world"]
    world.apply_change(
        {"change": "move_staff", "from": "u1", "to": "u2", "role": "r1", "count": 1, "hours": 1}
    )
    run(world, 30 * MIN)
    (lent,) = [p for p in world.truth.query(Person, unit="u2") if p.home_unit == "u1"]
    world._set(lent, status="on_break")  # not free when the time comes
    run(world, 61 * MIN)
    assert world.truth.require(Person, lent.id).going_home  # held in the truth, not beside it
    world._set(world.truth.require(Person, lent.id), status="free")
    world._dispatch("u2")
    run(world, 2 * HOUR)
    assert world.truth.require(Person, lent.id).unit == "u1"
