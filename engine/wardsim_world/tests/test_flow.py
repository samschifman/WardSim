# SPDX-License-Identifier: Apache-2.0
"""Patients, demand, placement, booking and disruptions (phase H12)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.testing import make_world

from wardsim_kernel import EntryKind
from wardsim_world import Booking, Case, Patient, Person, Request, StepState, World, WorldError

FIXTURES = (
    Path(__file__).resolve().parents[2] / "wardsim_content" / "tests" / "fixtures" / "content"
)
DAY = 86400.0
WEEK = 7 * DAY


LOGS: dict[int, ListSink] = {}


def week(hospital: str, seed: int = 3, length: float = WEEK) -> World:
    sink = ListSink()
    world = make_world(FIXTURES, hospital, "fixture-pop", "fixture-plain", seed=seed, sink=sink)
    LOGS[id(world)] = sink
    world.clock.set_horizon(length)
    world.kernel.run_to_end()
    return world


def log_of(world: World) -> list[Any]:
    """The whole run log of a world made by :func:`week`."""
    return LOGS[id(world)].entries


@pytest.fixture(scope="module")
def a() -> World:
    return week("fixture-a")


@pytest.fixture(scope="module")
def b() -> World:
    return week("fixture-b")


# ========================================================== a week, unattended


def test_a_hospital_runs_for_a_simulated_week_with_nobody_attending_it(a: World) -> None:
    patients = a.truth.all(Patient)
    assert 350 < len(patients) < 500  # about sixty a day, as the population says
    departed = [p for p in patients if p.status == "departed"]
    assert len(departed) > 0.85 * len(patients)  # they arrive, are cared for, and leave
    assert all(p.departed is not None and p.departed > p.arrived for p in departed)
    assert a.clock.now == WEEK


def test_patients_arrive_on_the_curve(a: World) -> None:
    patients = a.truth.all(Patient)
    by_hour = Counter(int((p.arrived % DAY) // 3600) for p in patients)
    busy = sum(by_hour[h] for h in range(9, 18))
    quiet = sum(by_hour[h] for h in range(0, 6))
    assert busy > 4 * quiet  # the curve peaks through the day and is low overnight
    per_day = Counter(int(p.arrived // DAY) for p in patients)
    assert all(40 <= per_day[d] <= 85 for d in range(7))


def test_patients_ask_for_services_and_the_hospital_decides_which_unit_answers(a: World) -> None:
    answered = Counter(
        (r.service, r.answered_by) for r in a.truth.all(Request) if r.subject_kind == "patient"
    )
    assert set(answered) == {
        ("svc-intake", "front-1"),
        ("svc-treat", "back-1"),
        ("svc-rest", "stand-in"),
        ("svc-haul", "back-1"),
    }
    # Every patient asked for the first service of their journey; a fifth also needed to rest.
    n = len(a.truth.all(Patient))
    assert answered[("svc-intake", "front-1")] == n
    assert 0.1 * n < answered[("svc-rest", "stand-in")] < 0.3 * n


def test_contention_for_places_and_people_produces_a_queue_that_can_be_seen() -> None:
    world = make_world(FIXTURES, "fixture-a", "fixture-pop", "fixture-plain", seed=3)
    deepest = {"ready": 0}

    def watch(_applied: Any) -> None:
        ready = len(world.truth.query(StepState, unit="back-1", status="ready"))
        deepest["ready"] = max(deepest["ready"], ready)

    world.truth.subscribe(watch)
    world.clock.set_horizon(2 * DAY)
    world.kernel.run_to_end()
    assert deepest["ready"] >= 3  # work waited for a room, a kit or a person
    waits = [
        s.started - s.ready_since
        for s in world.truth.all(StepState)
        if s.name == "prepare" and s.started is not None and s.ready_since is not None
    ]
    assert max(waits) > 600 and min(waits) == 0  # some waited; some did not


def test_everything_behind_a_stand_in_is_reported_as_not_addressable(a: World) -> None:
    for request in a.truth.all(Request):
        assert request.addressable is (request.answered_by != "stand-in")
    rests = [r for r in a.truth.all(Request) if r.service == "svc-rest" and r.status == "done"]
    assert rests and all(r.case is None and r.closed > r.opened for r in rests)  # type: ignore[operator]
    waits = sorted(r.closed - r.opened for r in rests)  # type: ignore[operator]
    assert 45 * 60 < waits[len(waits) // 2] < 90 * 60  # drawn around the stand-in's parameter


def test_a_clinical_course_is_drawn_once_at_arrival_and_stored_in_full(a: World) -> None:
    changes: dict[str, set[tuple[Any, ...]]] = {}
    for entry in log_of(a):
        after = entry.payload.get("after")
        if entry.kind is EntryKind.TRUTH and entry.payload.get("entityKind") == "patient" and after:
            course = (
                after["journey"],
                after["acuity"],
                str(after["needs"]),
                str(after["durations"]),
            )
            changes.setdefault(after["id"], set()).add(course)
    assert changes and all(len(courses) == 1 for courses in changes.values())  # never redrawn
    patient = a.truth.all(Patient)[0]
    assert patient.journey == "mend" and patient.acuity in {"1", "2", "3"}
    assert patient.needs["outcome"] in {"stay", "go"} and patient.durations["treat-time"] > 0


# ============================================ one population, two hospitals


def test_the_same_population_delivers_the_same_patients_to_a_differently_shaped_hospital(
    a: World, b: World
) -> None:
    def course(p: Patient) -> tuple[Any, ...]:
        return (
            p.id,
            p.arrived,
            p.journey,
            p.acuity,
            tuple(sorted(p.needs.items())),
            tuple(sorted(p.durations.items())),
        )

    assert [course(p) for p in a.truth.all(Patient)] == [course(p) for p in b.truth.all(Patient)]
    # ...and the hospitals really are different: other units, other chains, other staff.
    assert {c.unit for c in a.truth.all(Case)} == {"front-1", "back-1"}
    assert {c.unit for c in b.truth.all(Case)} == {"hall-1", "hall-2", "nook-1"}
    assert {c.chain for c in a.truth.all(Case)}.isdisjoint({c.chain for c in b.truth.all(Case)})


def test_a_chain_that_covers_two_services_of_the_journey_is_not_asked_for_them_twice(
    b: World,
) -> None:
    services = Counter(r.service for r in b.truth.all(Request) if r.subject_kind == "patient")
    assert services["svc-treat"] == 0  # the one chain delivered receiving and mending together
    assert services["svc-intake"] == len(b.truth.all(Patient))
    assert not any(c.chain == "mend-only" for c in b.truth.all(Case))


def test_two_units_offering_the_same_service_share_the_demand(b: World) -> None:
    shares = Counter(c.unit for c in b.truth.all(Case) if c.chain == "whole")
    assert shares["hall-1"] > 0 and shares["hall-2"] > 0


def test_the_same_seed_gives_the_same_week_and_another_seed_another() -> None:
    def log(seed: int) -> list[dict[str, Any]]:
        world = week("fixture-a", seed=seed, length=DAY)
        return [e.comparable() for e in log_of(world)]

    first, again, other = log(8), log(8), log(9)
    assert first == again and len(first) > 1000
    assert first != other


def test_a_patients_identity_comes_from_the_population_never_the_hospital(a: World) -> None:
    first = a.truth.all(Patient)[0]
    assert first.id.startswith("fixture-pop/walk-in/")
    assert "front" not in first.id and "fixture-a" not in first.id
    ordinals = sorted(p.ordinal for p in a.truth.all(Patient))
    assert ordinals == list(range(len(ordinals)))


# ================================================================ disruptions


def test_a_disruption_fires_at_its_simulated_time_and_changes_the_world() -> None:
    def arrivals(disrupted: bool) -> tuple[World, Counter[int]]:
        sink = ListSink()
        world = make_world(FIXTURES, "fixture-a", "fixture-pop", "fixture-plain", seed=3, sink=sink)
        LOGS[id(world)] = sink
        if disrupted:
            world.schedule_disruption(
                2 * DAY, [{"change": "scale_source", "source": "walk-in", "factor": 3.0}]
            )
            world.schedule_disruption(
                3 * DAY, [{"change": "scale_source", "source": "walk-in", "factor": 1.0}]
            )
        world.clock.set_horizon(4 * DAY)
        world.kernel.run_to_end()
        return world, Counter(int(p.arrived // DAY) for p in world.truth.all(Patient))

    calm_world, calm = arrivals(False)
    world, rushed = arrivals(True)
    assert rushed[0] == calm[0] and rushed[1] == calm[1]  # nothing changed before it fired
    assert rushed[2] > 2 * calm[2]  # the rush, on the day it was scripted for
    fired = [e for e in log_of(world) if e.kind is EntryKind.DISRUPTION]
    assert [(e.sim_time, e.payload["factor"], e.actor) for e in fired] == [
        (2 * DAY, 3.0, "disruption"),
        (3 * DAY, 1.0, "disruption"),
    ]
    assert world.source_factor("walk-in") == 1.0 and calm_world.source_factor("walk-in") == 1.0


def test_scripted_changes_go_through_the_same_door(tmp_path: Path) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "places": [{"kind": "room", "states": ["clean", "dirty"]}],
        "equipment": [{"kind": "kit"}],
        "demand": [{"source": "request", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:ta"}]}],
    }
    instance = {
        "id": "u1",
        "definition": "u",
        "places": {"room": 1},
        "equipment": {"kit": 2},
        "staff": {"r1": {"always": 2}},
    }
    world = bench(tmp_path, {"u": unit}, [instance], [fixed("ta", 10)])
    seen: list[str] = []
    world.truth.subscribe(lambda applied: seen.append(applied.change.actor))
    world.apply_change({"change": "set_state", "unit": "u1", "place": "room", "state": "dirty"})
    world.apply_change({"change": "remove_equipment", "unit": "u1", "equipment": "kit"})
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r1", "count": 1})
    assert seen == ["disruption", "disruption", "disruption"]
    assert len(world.truth.query(Person, unit="u1", status="absent")) == 1
    with pytest.raises(WorldError, match="unknown disruption"):
        world.apply_change({"change": "earthquake"})


# ==================================================================== booking


BOOKED = {
    "offers": ["s1"],
    "roles": ["r1", "r2"],
    "places": [{"kind": "room", "bookable": True}],
    "demand": [
        {
            "source": "booking",
            "service": "s1",
            "chain": "c",
            "books": {"place": "room", "people": ["r1"], "duration": "param:slot"},
            "slot_ownership": {"owner": "r1", "release_before_start": "param:release"},
        }
    ],
    "ordering": "schedule_order",
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "ready-by-the-start",
                    "who": ["r2"],
                    "how_long": "param:ta",
                    "time_limit": {
                        "deadline": {"anchor": "booked_start", "offset": "param:grace"},
                        "otherwise": "missed",
                    },
                },
                {
                    "step": "the-work",
                    "who": ["r1", "r2"],
                    "who_binding": {"r1": "booked"},
                    "where": "room",
                    "after": ["ready-by-the-start"],
                    "how_long": "param:tb",
                },
            ],
            "paths": {"missed": {"releases_booking": True, "documents_as": "cancelled"}},
        }
    ],
}
BOOKED_PARAMS = [
    fixed("ta", 10),
    fixed("tb", 20),
    fixed("slot", 45),
    fixed("grace", 15, "deadline"),
    fixed("release", 48 * 60, "deadline"),
]


def booked(tmp_path: Path) -> World:
    world = bench(
        tmp_path,
        {"u": BOOKED},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"room": 1},
                "staff": {"r1": {"always": 2}, "r2": {"always": 1}},
            }
        ],
        BOOKED_PARAMS,
    )
    install_stop(world)
    return world


def test_a_booking_reserves_a_named_person_and_the_case_starts_at_its_time(tmp_path: Path) -> None:
    world = booked(tmp_path)
    surgeon = "u1/r1/always-2"  # not the first of the role: the booked one must be the one used
    booking = world.book("u1", "s1", "x", start=3600.0, people={"r1": surgeon}, slot_owner=surgeon)
    reserved = world.truth.require(Booking, booking)
    assert reserved.status == "booked" and reserved.duration == 45 * 60
    assert reserved.released_at == 3600.0 - 48 * 3600
    run(world, 3 * 3600)
    case = world.truth.require(Case, "case/x/1")
    assert case.started == 3600.0 and case.booking == booking and case.status == "done"
    work = world.truth.require(StepState, "case/x/1/the-work")
    assert surgeon in work.workers and "u1/r1/always-1" not in work.workers
    assert world.truth.require(Booking, booking).status == "started"


def test_a_case_not_ready_by_its_booked_start_loses_its_slot(tmp_path: Path) -> None:
    world = booked(tmp_path)
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r2"})
    booking = world.book("u1", "s1", "x", start=3600.0, people={"r1": "u1/r1/always-1"})
    run(world, 3 * 3600)
    case = world.truth.require(Case, "case/x/1")
    assert case.path == "missed" and case.finished == 3600.0 + 15 * 60  # the start, plus the grace
    assert world.truth.require(Booking, booking).status == "released"


def test_a_slot_belongs_to_its_owner_until_it_is_released(tmp_path: Path) -> None:
    world = booked(tmp_path)
    assert world.may_book("dr-a", released_at=7200.0, who="dr-a") is True
    assert world.may_book("dr-a", released_at=7200.0, who="dr-b") is False
    run(world, 7200.0)
    assert world.may_book("dr-a", released_at=7200.0, who="dr-b") is True
    assert world.may_book(None, released_at=None, who="anyone") is True
    with pytest.raises(WorldError, match="takes no bookings"):
        world.book("u1", "s2", "x", start=10.0)


# =============================================== steps for some patients only


CONDITIONAL = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "always", "who": ["r1"], "how_long": "param:ta"},
                {
                    "step": "ask-for-a-result",
                    "after": ["always"],
                    "only_if": {"level": "high"},
                    "asks_for": [{"service": "s2"}],
                },
                {
                    "step": "act-on-the-result",
                    "who": ["r1"],
                    "after": ["ask-for-a-result"],
                    "only_if": {"level": "high"},
                    "waits_for": "s2",
                    "how_long": "param:ta",
                },
                {
                    "step": "finish",
                    "who": ["r1"],
                    "after": ["act-on-the-result"],
                    "how_long": "param:ta",
                },
            ],
        }
    ],
}


def test_a_step_is_skipped_for_patients_it_is_not_for_and_waits_for_a_result_for_the_rest(
    tmp_path: Path,
) -> None:
    world = bench(
        tmp_path,
        {"u": CONDITIONAL},
        # Enough people that nobody waits for one: the timings below are then exact.
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 30}}}],
        [fixed("ta", 10), fixed("result-time", 45, "stand_in_time")],
        stand_ins=[{"service": "s2", "time": "param:result-time"}],
    )
    install_stop(world)
    patients = [world.admit("door", n) for n in range(12)]
    run(world, 6 * 3600)
    levels = {p: world.truth.require(Patient, p).acuity for p in patients}
    assert set(levels.values()) == {"high", "low"}
    for patient, level in levels.items():
        case = world.truth.require(Case, f"case/{patient}/1")
        steps = {s.name: s for s in world.steps_of(case.id)}
        asked = [r for r in world.truth.all(Request) if r.subject == patient and r.service == "s2"]
        if level == "low":
            assert not asked  # nothing was asked for
            assert steps["act-on-the-result"].started is None  # skipped, not worked
            assert case.finished == 20 * 60
        else:
            assert len(asked) == 1 and asked[0].answered_by == "stand-in"
            # It waited for the result — forty-five minutes — before acting on it.
            assert steps["act-on-the-result"].started == 10 * 60 + 45 * 60
            assert case.finished == 10 * 60 + 45 * 60 + 20 * 60
        assert case.status == "done" and all(s.status == "done" for s in steps.values())


def test_a_unit_may_take_only_some_patients_and_another_takes_the_rest(tmp_path: Path) -> None:
    def unit(levels: list[str]) -> dict[str, Any]:
        return {
            "offers": ["s1"],
            "roles": ["r1"],
            "demand": [
                {"source": "arrival", "service": "s1", "chain": "c", "only_if": {"level": levels}}
            ],
            "chains": [
                {"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:ta"}]}
            ],
        }

    world = bench(
        tmp_path,
        {"main": unit(["high"]), "quick": unit(["low"])},
        [
            {"id": "main-1", "definition": "main", "staff": {"r1": {"always": 5}}},
            {"id": "quick-1", "definition": "quick", "staff": {"r1": {"always": 5}}},
        ],
        [fixed("ta", 10)],
    )
    install_stop(world)
    patients = [world.admit("door", n) for n in range(20)]
    run(world, 3600)
    where = {world.truth.require(Patient, p).acuity: set() for p in patients}  # type: ignore[var-annotated]
    for patient in patients:
        case = world.truth.require(Case, f"case/{patient}/1")
        where[world.truth.require(Patient, patient).acuity].add(case.unit)
    assert where == {"high": {"main-1"}, "low": {"quick-1"}}
