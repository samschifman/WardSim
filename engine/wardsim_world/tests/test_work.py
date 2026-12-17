# SPDX-License-Identifier: Apache-2.0
"""Work: steps, chains and cases; places, equipment and people (phases H9 to H11)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import pytest
from wardsim_content.bpmn import chain_to_bpmn
from wardsim_kernel.testing import FakeWall
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.testing import NO_AGENTS

from wardsim_kernel import Kernel
from wardsim_world import Case, Equipment, Person, Place, StepState, World

MIN, HOUR = 60.0, 3600.0

FORK_JOIN = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "a", "who": ["r1"], "how_long": "param:ta", "point": "p1"},
                {"step": "b", "who": ["r1"], "after": ["a"], "how_long": "param:tb"},
                {"step": "c", "who": ["r1"], "after": ["a"], "how_long": "param:tc"},
                {
                    "step": "d",
                    "who": ["r1"],
                    "after": ["b", "c"],
                    "how_long": "param:td",
                    "point": "p2",
                },
            ],
        }
    ],
}
TIMES = [fixed("ta", 10), fixed("tb", 20), fixed("tc", 30), fixed("td", 5)]


def fork_join(tmp_path: Path, staff: int, **kw: Any) -> World:
    world = bench(
        tmp_path,
        {"u": FORK_JOIN},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": staff}}}],
        TIMES,
        **kw,
    )
    install_stop(world)
    return world


def times(world: World, case: str) -> dict[str, tuple[float, float]]:
    def at(value: float | None) -> float:
        return -1.0 if value is None else value

    return {s.name: (at(s.started), at(s.finished)) for s in world.steps_of(case)}


# ================================================================ H9: the chain


def test_a_fork_and_join_run_to_completion_in_the_right_order(tmp_path: Path) -> None:
    world = fork_join(tmp_path, staff=2)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 3600)
    t = times(world, case)
    assert t["a"] == (0, 10 * MIN)
    assert t["b"] == (10 * MIN, 30 * MIN) and t["c"] == (10 * MIN, 40 * MIN)  # side by side
    assert t["d"] == (40 * MIN, 45 * MIN)  # only after both
    done = world.truth.require(Case, case)
    assert done.status == "done" and done.finished == 45 * MIN and done.path is None


def test_the_total_is_not_a_parameter_it_falls_out_of_how_busy_people_are(tmp_path: Path) -> None:
    two = fork_join(tmp_path / "two", staff=2)
    one = fork_join(tmp_path / "one", staff=1)
    for world in (two, one):
        world.start_case("u1", "c", "patient", "x")
        run(world, 7200)
    quick = two.truth.require(Case, "case/x/1").finished
    slow = one.truth.require(Case, "case/x/1").finished
    assert quick == 45 * MIN and slow == 65 * MIN  # the same chain, the same durations
    assert not two.params.has("total") and not two.params.has("case-duration")
    # ...and a second case in the same unit waits for the same people.
    busy = fork_join(tmp_path / "busy", staff=1)
    busy.start_case("u1", "c", "patient", "x")
    busy.start_case("u1", "c", "patient", "y")
    run(busy, 4 * 3600)
    assert busy.truth.require(Case, "case/y/1").finished == 130 * MIN


def test_every_step_moves_through_the_states_in_order(tmp_path: Path) -> None:
    world = fork_join(tmp_path, staff=1)
    seen: dict[str, list[str]] = {}
    world.truth.subscribe(
        lambda a: (
            seen.setdefault(a.after.name, []).append(a.after.status)
            if isinstance(a.after, StepState)
            else None
        )
    )
    world.start_case("u1", "c", "patient", "x")
    run(world, 7200)
    for name in "abcd":
        states = [s for i, s in enumerate(seen[name]) if i == 0 or s != seen[name][i - 1]]
        assert states == ["waiting", "ready", "queued", "in_progress", "done"], name


LIMITED = {
    "offers": ["s1"],
    "roles": ["r1", "r2"],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "first", "who": ["r1"], "how_long": "param:ta"},
                {
                    "step": "needs-r2",
                    "who": ["r2"],
                    "after": ["first"],
                    "how_long": "param:tb",
                    "time_limit": {
                        "deadline": {"anchor": "ready", "offset": "param:limit"},
                        "otherwise": "gave-up",
                    },
                },
                {"step": "last", "who": ["r1"], "after": ["needs-r2"], "how_long": "param:ta"},
            ],
            "paths": {"gave-up": {"point": "p3", "documents_as": "left-early"}},
        }
    ],
}


def limited(tmp_path: Path) -> World:
    world = bench(
        tmp_path,
        {"u": LIMITED},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}, "r2": {"always": 1}}}],
        [fixed("ta", 10), fixed("tb", 20), fixed("limit", 60, "deadline")],
    )
    install_stop(world)
    return world


def test_a_step_whose_time_limit_passes_takes_its_alternative_path(tmp_path: Path) -> None:
    world = limited(tmp_path)
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r2"})
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 4 * 3600)
    ended = world.truth.require(Case, case)
    assert ended.status == "done" and ended.path == "gave-up"
    assert ended.finished == 10 * MIN + 60 * MIN  # ready at 10 minutes, limit an hour later
    states = {s.name: s.status for s in world.steps_of(case)}
    assert states == {"first": "done", "needs-r2": "cancelled", "last": "cancelled"}
    notes = [
        {k: v for k, v in e.payload.items() if k != "involves"}  # what it involves: H37
        for e in world.kernel.recorder.tail()
        if e.payload.get("event")
    ]
    assert {"event": "time_limit_passed", "step": f"{case}/needs-r2", "path": "gave-up"} in notes
    assert any(n["event"] == "point" and n["point"] == "p3" for n in notes)


def test_a_step_that_starts_in_time_never_takes_the_path(tmp_path: Path) -> None:
    world = limited(tmp_path)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 4 * 3600)
    ended = world.truth.require(Case, case)
    assert ended.path is None and ended.finished == 40 * MIN


def test_an_interrupted_step_resumes_without_losing_its_place_or_its_progress(
    tmp_path: Path,
) -> None:
    world = fork_join(tmp_path, staff=1)
    first = world.start_case("u1", "c", "patient", "x")
    run(world, 4 * MIN)  # "a" of x is four minutes into its ten
    assert world.interrupt(f"{first}/a") is True
    state = world.truth.require(StepState, f"{first}/a")
    # Nobody else wanted the person, so it was picked straight back up — still first in line.
    assert state.status == "in_progress" and state.started == 0.0
    world.start_case("u1", "c", "patient", "y")  # a later arrival does not jump ahead
    run(world, 3600)
    assert world.truth.require(StepState, f"{first}/a").finished == 10 * MIN  # 4 done + 6 left
    assert world.truth.require(StepState, "case/y/1/a").started >= 10 * MIN  # type: ignore[operator]
    assert world.interrupt(f"{first}/a") is False  # it is done; nothing to interrupt


def test_a_step_marked_not_interruptible_cannot_be_interrupted(tmp_path: Path) -> None:
    unit = json.loads(json.dumps(FORK_JOIN))
    unit["chains"][0]["steps"][0]["interruptible"] = False
    world = bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}}}],
        TIMES,
    )
    install_stop(world)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 2 * MIN)
    assert world.interrupt(f"{case}/a") is False


def test_a_snapshot_taken_mid_case_reloads_and_finishes_the_same(tmp_path: Path) -> None:
    whole = fork_join(tmp_path / "whole", staff=1, seed=5)
    whole.start_case("u1", "c", "patient", "x")
    whole.start_case("u1", "c", "patient", "y")
    run(whole, 4 * 3600)
    expected = whole.truth.dump()["entities"]

    first = fork_join(tmp_path / "first", staff=1, seed=5)
    first.start_case("u1", "c", "patient", "x")
    first.start_case("u1", "c", "patient", "y")
    run(first, 25 * MIN)  # mid-case: some steps done, one in progress, some waiting
    statuses = {s.status for s in first.truth.all(StepState)}
    assert {"done", "in_progress", "waiting"} <= statuses
    snapshot = json.loads(json.dumps(first.kernel.snapshot()))

    kernel = Kernel.from_snapshot(snapshot, clock_settings=NO_AGENTS, wall=FakeWall())
    resumed = fork_join(tmp_path / "second", staff=1, seed=5, build=False, kernel=kernel)
    kernel.restore(snapshot)
    assert resumed.clock.now == 25 * MIN
    run(resumed, 4 * 3600)
    assert resumed.truth.dump()["entities"] == expected


def test_a_chain_exports_as_a_bpmn_diagram(tmp_path: Path) -> None:
    world = fork_join(tmp_path, staff=1)
    xml = chain_to_bpmn(world.chain("u1", "c"))
    root = ET.fromstring(xml)
    ns = {
        "b": "http://www.omg.org/spec/BPMN/20100524/MODEL",
        "di": "http://www.omg.org/spec/BPMN/20100524/DI",
    }
    tasks = {t.get("id") for t in root.findall(".//b:task", ns)}
    assert tasks == {"step_a", "step_b", "step_c", "step_d"}
    gateways = {g.get("id") for g in root.findall(".//b:parallelGateway", ns)}
    assert gateways == {"fork_a", "join_d"}  # the fork after a, the join before d
    flows = {
        (f.get("sourceRef"), f.get("targetRef")) for f in root.findall(".//b:sequenceFlow", ns)
    }
    assert {
        ("start", "step_a"),
        ("step_a", "fork_a"),
        ("fork_a", "step_b"),
        ("fork_a", "step_c"),
    } <= flows
    assert {
        ("step_b", "join_d"),
        ("step_c", "join_d"),
        ("join_d", "step_d"),
        ("step_d", "end"),
    } <= flows
    shapes = root.findall(".//di:BPMNShape", ns)
    assert len(shapes) == len(tasks) + len(gateways) + 2  # every node is laid out for a viewer
    limited_xml = chain_to_bpmn(limited(tmp_path / "l").chain("u1", "c"))
    assert 'name="gave-up"' in limited_xml


# ================================================= H10: places and equipment


ROOMY = {
    "offers": ["s1", "s2"],
    "roles": ["r1"],
    "places": [{"kind": "room", "states": ["clean", "dirty"]}],
    "equipment": [{"kind": "kit"}],
    "demand": [
        {"source": "request", "service": "s1", "chain": "c"},
        {"source": "request", "service": "s2", "chain": "tidy"},
    ],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "settle",
                    "who": ["r1"],
                    "where": {"kind": "room", "state": "clean"},
                    "how_long": "param:ta",
                    "holds": {"acquire": ["place:room"]},
                },
                {
                    "step": "use",
                    "who": ["r1"],
                    "with_what": ["kit"],
                    "after": ["settle"],
                    "how_long": "param:tb",
                },
                {
                    "step": "go",
                    "after": ["use"],
                    "holds": {"release": ["place:room"]},
                    "sets": [{"place": "room", "state": "dirty"}],
                    "asks_for": [{"service": "s2"}],
                },
            ],
        },
        {
            "chain": "tidy",
            "for": "place",
            "steps": [
                {
                    "step": "clean",
                    "who": ["r1"],
                    "where": {"kind": "room", "state": "dirty"},
                    "how_long": "param:td",
                    "sets": [{"place": "room", "state": "clean"}],
                }
            ],
        },
    ],
}


def roomy(tmp_path: Path, rooms: int = 1, kits: int = 1, staff: int = 2) -> World:
    world = bench(
        tmp_path,
        {"u": ROOMY},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"room": rooms},
                "equipment": {"kit": kits},
                "staff": {"r1": {"always": staff}},
            }
        ],
        TIMES,
    )
    install_stop(world)
    return world


def test_a_step_waits_for_its_place_and_its_equipment_and_occupies_both(tmp_path: Path) -> None:
    world = roomy(tmp_path, rooms=2, kits=1, staff=2)
    a = world.start_case("u1", "c", "patient", "x")
    b = world.start_case("u1", "c", "patient", "y")
    run(world, 15 * MIN)  # both settled into a room each; one is using the only kit
    using = [s for s in world.truth.all(StepState) if s.name == "use"]
    assert sorted(s.status for s in using) == ["in_progress", "ready"]
    kit = world.truth.require(Equipment, "u1/kit-1")
    assert kit.status == "held" and kit.owner == a
    assert all(p.status == "held" for p in world.truth.all(Place))  # both rooms kept across steps
    run(world, 4 * 3600)
    ta, tb = times(world, a), times(world, b)
    assert ta["use"] == (10 * MIN, 30 * MIN)
    assert tb["use"] == (30 * MIN, 50 * MIN)  # waited for the kit, not for a person
    assert world.truth.require(Equipment, "u1/kit-1").status == "free"


def test_capacity_is_honoured_and_a_room_is_held_across_steps(tmp_path: Path) -> None:
    world = roomy(tmp_path, rooms=1, kits=2, staff=2)
    a = world.start_case("u1", "c", "patient", "x")
    b = world.start_case("u1", "c", "patient", "y")
    run(world, 20 * MIN)
    room = world.truth.require(Place, "u1/room-1")
    assert room.owner == a and room.status == "held"  # still x's, between its steps
    assert world.truth.require(StepState, f"{b}/settle").status == "ready"  # y waits for the room
    run(world, 4 * 3600)
    # x leaves at 30 minutes, the room is then cleaned for 5 before y can settle.
    assert times(world, b)["settle"] == (35 * MIN, 45 * MIN)


def test_a_place_must_be_in_the_state_a_step_requires_and_work_changes_it(tmp_path: Path) -> None:
    world = roomy(tmp_path, rooms=1, kits=1, staff=1)
    states: list[tuple[float, str]] = []
    world.truth.subscribe(
        lambda a: (
            states.append((a.sim_time, a.after.state))
            if isinstance(a.after, Place) and (a.before is None or a.before.state != a.after.state)
            else None
        )
    )
    world.start_case("u1", "c", "patient", "x")
    run(world, 4 * 3600)
    assert states == [(30 * MIN, "dirty"), (35 * MIN, "clean")]
    tidy = next(c for c in world.truth.all(Case) if c.chain == "tidy")
    assert tidy.subject_kind == "place" and tidy.subject == "u1/room-1" and tidy.status == "done"


TWO_UNITS = {
    "near": {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "request", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "a",
                        "who": ["r1"],
                        "how_long": "param:ta",
                        "asks_for": [{"service": "s2"}],
                    }
                ],
            }
        ],
    },
    "far": {
        "offers": ["s2"],
        "roles": ["r2"],
        "demand": [{"source": "request", "service": "s2", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r2"], "how_long": "param:tb"}]}],
    },
}


def test_travel_time_appears_when_a_patient_moves_between_units(tmp_path: Path) -> None:
    world = bench(
        tmp_path,
        TWO_UNITS,
        [
            {"id": "n1", "definition": "near", "staff": {"r1": {"always": 1}}},
            {"id": "f1", "definition": "far", "staff": {"r2": {"always": 1}}},
        ],
        [*TIMES, fixed("walk", 7, "travel_time")],
        travel={"default": "param:walk"},
    )
    install_stop(world)
    world.start_case("n1", "c", "patient", "x")
    run(world, 3600)
    far = next(c for c in world.truth.all(Case) if c.unit == "f1")
    assert far.started == 10 * MIN + 7 * MIN  # asked at ten minutes, seven minutes' walk away
    assert far.finished == 37 * MIN


# ============================================================== H11: people


def shifted(tmp_path: Path, **kw: Any) -> World:
    world = bench(
        tmp_path,
        {"u": LIMITED},
        [
            {
                "id": "u1",
                "definition": "u",
                "staff": {"r1": {"day": 1, "night": 1}, "r2": {"day": 1}},
            }
        ],
        [fixed("ta", 10), fixed("tb", 20), fixed("limit", 48 * 60, "deadline")],
        shifts={
            "day": {"start": "08:00", "end": "20:00"},
            "night": {"start": "20:00", "end": "08:00"},
        },
        **kw,
    )
    install_stop(world)
    return world


def test_a_person_takes_work_in_their_role_and_only_while_on_shift(tmp_path: Path) -> None:
    world = shifted(tmp_path)  # the run starts at midnight: night staff only
    people = {p.id: p for p in world.truth.all(Person)}
    assert people["u1/r1/night-1"].on_shift and not people["u1/r1/day-1"].on_shift
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 2 * 3600)
    first = world.truth.require(StepState, f"{case}/first")
    assert first.workers == ("u1/r1/night-1",) and first.finished == 10 * MIN
    # The next step needs r2, and the only r2 works days: the work waits, visibly.
    waiting = world.truth.require(StepState, f"{case}/needs-r2")
    assert waiting.status == "ready" and waiting.ready_since == 10 * MIN and waiting.workers == ()
    run(world, 9 * 3600)
    done = world.truth.require(StepState, f"{case}/needs-r2")
    assert done.started == 8 * 3600 and done.workers == ("u1/r2/day-1",)  # picked up at 08:00
    # Nobody did work outside their role.
    for step in world.steps_of(case):
        role = next(s for s in LIMITED["chains"][0]["steps"] if s["step"] == step.name)["who"][0]  # type: ignore[index]
        assert all(f"/{role}/" in worker for worker in step.workers)


def test_an_absence_leaves_work_unclaimed_and_visible_as_such(tmp_path: Path) -> None:
    world = limited(tmp_path)
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r2"})
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 30 * MIN)
    step = world.truth.require(StepState, f"{case}/needs-r2")
    assert step.status == "ready" and step.workers == ()
    assert [p.status for p in world.truth.query(Person, unit="u1") if "r2" in p.roles] == ["absent"]
    world.apply_change({"change": "staff_return", "unit": "u1", "role": "r2"})
    assert world.truth.require(StepState, f"{case}/needs-r2").status == "in_progress"


def test_a_persons_location_is_the_place_of_their_step_otherwise_the_unit(tmp_path: Path) -> None:
    world = roomy(tmp_path, staff=1)
    assert world.location_of("u1/r1/always-1") == "u1"
    world.start_case("u1", "c", "patient", "x")
    run(world, 5 * MIN)
    assert world.location_of("u1/r1/always-1") == "u1/room-1"


def test_each_person_gets_the_same_variation_in_two_runs_from_one_seed(tmp_path: Path) -> None:
    setting = {
        "name": "person-variation",
        "kind": "setting",
        "value": {"dist": "fixed", "value": 0.2},
        "traces_to": [],
        "confidence": "Assumed",
    }

    def variations(where: str, seed: int) -> dict[str, float]:
        world = shifted(tmp_path / where, behaviour=[setting], seed=seed)
        return {p.id: p.variation for p in world.truth.all(Person)}

    a, b, other = variations("a", 4), variations("b", 4), variations("c", 5)
    assert a == b and a != other
    assert len(set(a.values())) == len(a) and all(0.4 < v < 2.5 for v in a.values())
    plain = shifted(tmp_path / "plain")
    assert {p.variation for p in plain.truth.all(Person)} == {1.0}  # no setting: everyone alike


def test_everyone_is_an_individual(tmp_path: Path) -> None:
    world = shifted(tmp_path)
    people = world.truth.all(Person)
    assert [p.id for p in people] == ["u1/r1/day-1", "u1/r1/night-1", "u1/r2/day-1"]
    assert all(p.roles and p.shift and p.status == "free" and p.inbox == () for p in people)


def test_a_world_refuses_content_that_does_not_fit(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="nobody in role"):
        bench(tmp_path, {"u": FORK_JOIN}, [{"id": "u1", "definition": "u"}], TIMES)


def staffed_unit(tmp_path: Path, unit: dict[str, Any], staff: dict[str, Any], **kw: Any) -> World:
    world = bench(
        tmp_path,
        {"u": {"offers": ["s1"], "roles": sorted(staff), **unit}},
        [{"id": "u1", "definition": "u", "places": {"nook": 2}, "staff": staff}],
        [fixed("t", 10), fixed("w", 30, "stand_in_time")],
        **kw,
    )
    install_stop(world)
    return world


def test_a_message_to_someone_off_shift_waits_in_their_inbox_until_they_return(
    tmp_path: Path,
) -> None:
    unit = {"places": [{"kind": "nook"}], "chains": [{"chain": "c", "steps": [{"step": "a"}]}]}
    world = staffed_unit(
        tmp_path,
        unit,
        {"r1": {"night": 1}},
        shifts={"night": {"start": "20:00", "end": "08:00"}},
    )
    person = world.truth.query(Person, unit="u1")[0]
    world.clock.schedule_event(9 * HOUR, "test.stop", {})
    run(world, 9 * HOUR)  # second zero is midnight: at nine they have gone home
    person = world.truth.require(Person, person.id)
    assert not person.on_shift
    world.deliver_message(person.id, "m1", sender="agent", purpose="ask_fact", text="hello")
    run(world, 19 * HOUR)
    assert world.truth.require(Person, person.id).inbox == ("m1",)
    run(world, 21 * HOUR)  # back at eight in the evening: they get to it
    assert world.truth.require(Person, person.id).inbox == ()


def test_a_step_waits_for_every_request_of_one_named_service(tmp_path: Path) -> None:
    unit = {
        "places": [{"kind": "nook"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "ask", "asks_for": [{"service": "s3"}]},
                    {"step": "finish", "after": ["ask"], "waits_for": "s3"},
                ],
            }
        ],
    }
    world = staffed_unit(
        tmp_path,
        unit,
        {"r1": {"always": 1}},
        stand_ins=[{"service": "s3", "time": "param:w"}],
    )
    case = world.start_case("u1", "c", "patient", "x1")
    run(world, 10 * MIN)
    assert world.truth.require(StepState, f"{case}/finish").started is None
    run(world, HOUR)
    assert world.truth.require(StepState, f"{case}/finish").finished == 30 * MIN
