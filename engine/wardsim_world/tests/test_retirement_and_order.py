# SPDX-License-Identifier: Apache-2.0
"""Finished things leave memory; a need is known only once found; a wait can span steps (H27)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Tally
from wardsim_world.world import E_WAIT, RETIRE

from wardsim_kernel import History, Kernel
from wardsim_world import Case, Patient, Request, StepState, World

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)

TWO_STEPS = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "a", "who": ["r1"], "how_long": "param:ta", "point": "p1"},
                {"step": "b", "who": ["r1"], "after": ["a"], "how_long": "param:tb"},
            ],
        }
    ],
}


def two_steps(tmp_path: Path, *, retire: bool, sink: ListSink | None = None, **kw: Any) -> World:
    kernel = Kernel(1, clock_settings=NO_AGENTS, wall=FakeWall(), sink=sink)
    world = bench(
        tmp_path,
        {"u": TWO_STEPS},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}}}],
        [fixed("ta", 10), fixed("tb", 20)],
        kernel=kernel,
        retire=retire,
        **kw,
    )
    install_stop(world)
    return world


# ================================================================== retirement


def test_a_departed_patient_leaves_memory_with_everything_of_theirs(tmp_path: Path) -> None:
    sink = ListSink()
    world = two_steps(tmp_path, retire=True, sink=sink, per_day=48)
    run(world, 2 * DAY)
    everyone = History(sink.entries)
    departed = [p for p in everyone.all(Patient) if p.status == "departed"]
    assert len(departed) > 50
    for patient in departed:
        assert world.truth.get(Patient, patient.id) is None
        assert world.truth.query(Case, subject=patient.id) == []
        assert world.truth.query(Request, subject=patient.id) == []
    # Nothing finished is left behind; what is in memory is what is under way.
    assert all(c.status == "active" for c in world.truth.all(Case))
    assert {s.case for s in world.truth.all(StepState)} <= {c.id for c in world.truth.all(Case)}
    # The log says when each thing left, and who did it: retirement, not the world.
    removals = [
        e for e in sink.entries if e.payload.get("change") == "remove" and e.actor == RETIRE
    ]
    assert {e.payload["entityKind"] for e in removals} >= {"patient", "case", "step", "request"}
    # ...and still holds every version of everything, so nothing is lost.
    assert everyone.was_removed(departed[0])
    assert everyone.get(Case, f"case/{departed[0].id}/1") is not None


def test_the_truth_store_does_not_grow_as_a_run_goes_on(tmp_path: Path) -> None:
    sink = ListSink()
    world = two_steps(tmp_path, retire=True, sink=sink, per_day=24)
    sizes = []
    for day in range(1, 7):
        run(world, day * DAY)
        sizes.append(len(world.truth))
    assert len(History(sink.entries).all(Patient)) > 100
    # Those in the building and what they hold, not everyone who ever came: no growing pile.
    assert max(sizes) < 60 and sizes[-1] < 3 * max(sizes[0], 10), sizes


def test_without_retirement_everything_stays_which_small_test_worlds_rely_on(
    tmp_path: Path,
) -> None:
    world = two_steps(tmp_path, retire=False, per_day=48)
    run(world, DAY)
    assert sum(p.status == "departed" for p in world.truth.all(Patient)) > 20


def test_a_subject_with_a_retired_case_starts_another_and_gets_a_new_id(tmp_path: Path) -> None:
    world = two_steps(tmp_path, retire=True)
    first = world.start_case("u1", "c", "place", "thing-1")
    run(world, HOUR)
    assert first == "case/thing-1/1"
    assert world.truth.get(Case, first) is None  # finished and retired
    tally = world.truth.get(Tally, "tally/thing-1")
    assert tally is not None and tally.high == {"case": 1}
    second = world.start_case("u1", "c", "place", "thing-1")
    assert second == "case/thing-1/2"  # not the retired one's id
    run(world, 2 * HOUR)
    third = world.start_case("u1", "c", "place", "thing-1")
    assert third == "case/thing-1/3"


def test_retiring_is_the_same_in_every_run_of_one_seed(tmp_path: Path) -> None:
    logs = []
    for name in ("one", "two"):
        sink = ListSink()
        world = two_steps(tmp_path / name, retire=True, sink=sink, per_day=48)
        run(world, DAY)
        logs.append([e.comparable() for e in sink.entries])
    assert logs[0] == logs[1]


# ========================================================== a need found by a step

ORDERED = {
    "offers": ["s1"],
    "roles": ["r1"],
    "ordering": "urgency_first",
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "look", "who": ["r1"], "how_long": "param:ta", "finds": ["level"]},
                {"step": "care", "who": ["r1"], "after": ["look"], "how_long": "param:tb"},
            ],
        }
    ],
}


def ordered(tmp_path: Path, *, finds: bool) -> World:
    definition: dict[str, Any] = {**ORDERED}
    if not finds:
        steps = [dict(s) for s in ORDERED["chains"][0]["steps"]]  # type: ignore[index]
        steps[0].pop("finds")
        definition["chains"] = [{"chain": "c", "steps": steps}]
    world = bench(
        tmp_path,
        {"u": definition},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}}}],
        [fixed("ta", 10), fixed("tb", 30)],
    )
    install_stop(world)
    return world


def arrive(world: World, count: int) -> list[str]:
    """``count`` patients, a minute apart, while the one member of staff is busy."""
    ids = []
    for ordinal in range(count):
        run(world, ordinal * MIN)
        ids.append(world.admit("door", ordinal))
    return ids


def test_until_a_step_finds_the_acuity_patients_are_looked_at_in_the_order_they_came(
    tmp_path: Path,
) -> None:
    world = ordered(tmp_path, finds=True)
    ids = arrive(world, 8)
    run(world, 10 * HOUR)
    looks = sorted(ids, key=lambda p: world.truth.require(StepState, f"case/{p}/1/look").started)
    assert looks == ids  # first come, first looked at, whatever their level turns out to be
    # Nobody's care starts while someone is still waiting to be looked at.
    last_look = max(world.truth.require(StepState, f"case/{p}/1/look").started for p in ids)
    first_care = min(world.truth.require(StepState, f"case/{p}/1/care").started for p in ids)
    assert first_care >= last_look
    # And once found, the level orders the queue.
    assert all(world.truth.require(Patient, p).found == ("level",) for p in ids)


def test_a_need_no_step_finds_is_known_from_arrival_as_before(tmp_path: Path) -> None:
    world = ordered(tmp_path, finds=False)
    ids = arrive(world, 8)
    run(world, 10 * HOUR)
    levels = {p: world.truth.require(Patient, p).acuity for p in ids}
    assert set(levels.values()) == {"high", "low"}  # the seed gives both
    looks = sorted(
        ids[1:], key=lambda p: world.truth.require(StepState, f"case/{p}/1/look").started
    )
    # Those waiting when the first look ended are taken high level first.
    assert [levels[p] for p in looks][:2] == ["high", "high"]


def test_a_step_may_name_its_own_ordering(tmp_path: Path) -> None:
    steps = [dict(s) for s in ORDERED["chains"][0]["steps"]]  # type: ignore[index]
    steps[0].pop("finds")
    steps[0]["ordering"] = "first_come"
    world = bench(
        tmp_path,
        {"u": {**ORDERED, "chains": [{"chain": "c", "steps": steps}]}},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}}}],
        [fixed("ta", 10), fixed("tb", 30)],
    )
    install_stop(world)
    ids = arrive(world, 6)
    run(world, 10 * HOUR)
    looks = sorted(ids, key=lambda p: world.truth.require(StepState, f"case/{p}/1/look").started)
    assert looks == ids  # first come at the look, though the unit sees the sickest first


# ================================================================ a wait that spans steps

ANCHORED = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "room"}],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "a", "who": ["r1"], "how_long": "param:ta", "points": {"start": "p1"}},
                {
                    "step": "b",
                    "who": ["r1"],
                    "where": "room",
                    "after": ["a"],
                    "how_long": "param:tb",
                },
            ],
            "paths": {"gave-up": {"point": "p3"}},
        }
    ],
}


def anchored(tmp_path: Path, time_limit: dict[str, Any]) -> World:
    steps = [dict(s) for s in ANCHORED["chains"][0]["steps"]]  # type: ignore[index]
    steps[1]["time_limit"] = time_limit
    world = bench(
        tmp_path,
        {"u": {**ANCHORED, "chains": [{**ANCHORED["chains"][0], "steps": steps}]}},  # type: ignore[index]
        # No room at all: step b can never start, so only its time limit ends the wait.
        [{"id": "u1", "definition": "u", "places": {"room": 0}, "staff": {"r1": {"always": 1}}}],
        [fixed("ta", 10), fixed("tb", 5), fixed("limit", 30)],
    )
    install_stop(world)
    return world


@pytest.mark.parametrize(("anchor", "ends"), [("ready", 40 * MIN), ("point:p1", 30 * MIN)])
def test_a_deadline_can_be_measured_from_a_named_point(
    tmp_path: Path, anchor: str, ends: float
) -> None:
    world = anchored(
        tmp_path,
        {"deadline": {"anchor": anchor, "offset": "param:limit"}, "otherwise": "gave-up"},
    )
    case = world.start_case("u1", "c", "patient", world.admit("door", 0))
    run(world, 2 * HOUR)
    done = world.truth.require(Case, case)
    # Ready at ten minutes; thirty from then, or thirty from the point reached at the start.
    assert done.path == "gave-up" and done.finished == ends


@pytest.mark.parametrize(("hazard_from", "first_look"), [(None, 70 * MIN), ("point:p1", 60 * MIN)])
def test_a_hazards_hours_can_be_counted_from_a_named_point(
    tmp_path: Path, hazard_from: str | None, first_look: float
) -> None:
    limit: dict[str, Any] = {"hazard": "need:patience", "otherwise": "gave-up"}
    if hazard_from:
        limit["hazard_from"] = hazard_from
    world = anchored(tmp_path, limit)
    world.start_case("u1", "c", "patient", world.admit("door", 0))
    run(world, 15 * MIN)
    looks = [e for e in world.clock.pending_events() if e.kind == E_WAIT]
    assert [e.time for e in looks] == [first_look]
    assert looks[0].payload["hour"] == 1


def test_a_named_point_a_wait_counts_from_must_be_in_the_vocabulary(tmp_path: Path) -> None:
    from wardsim_content import ContentError

    with pytest.raises((ContentError, ValueError)):
        anchored(
            tmp_path,
            {
                "deadline": {"anchor": "point:nowhere", "offset": "param:limit"},
                "otherwise": "gave-up",
            },
        )


def kernel(sink: ListSink | None = None) -> Kernel:
    return Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink or ListSink(),
    )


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


def test_a_cause_met_again_after_work_has_moved_on_is_noted_again(tmp_path: Path) -> None:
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


def test_what_has_been_noted_is_in_a_snapshot(tmp_path: Path) -> None:
    sink = ListSink()
    world = qualified(tmp_path, sink)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 5 * MIN)
    notes = world.kernel.snapshot()["parts"]["world_notes"]
    assert notes["waits"] == {case: ["qualification"]}
    world._load_notes({"waits": {}, "noticed": [], "misled": []})
    world._load_notes(notes)
    assert world._noted_waits == {case: {"qualification"}}
