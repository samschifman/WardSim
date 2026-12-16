# SPDX-License-Identifier: Apache-2.0
"""Things in step: timetables, windows, two together; conditions on a booked slot (M7)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Booking
from wardsim_world.harness import RunLog, occurrences

from wardsim_plugins import default_registry
from wardsim_world import Case, Patient, Person, StepState, World

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0


def hours(name: str, start: str, end: str) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "hours",
        "value": {"dist": "hours", "start": start, "end": end},
        "traces_to": [],
        "confidence": "Assumed",
    }


def one_unit(
    tmp_path: Path,
    steps: list[dict[str, Any]],
    params: list[dict[str, Any]],
    *,
    timetables: list[dict[str, Any]] | None = None,
    staff: dict[str, Any] | None = None,
    extra_units: dict[str, Any] | None = None,
    extra_instances: list[dict[str, Any]] | None = None,
    sink: ListSink | None = None,
) -> Any:
    unit = {
        "offers": ["s1"],
        "roles": sorted(staff or {"r1": 1}),
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": steps}],
        "timetables": timetables or [],
    }
    world = bench(
        tmp_path,
        {"u": unit, **(extra_units or {})},
        [
            {
                "id": "u1",
                "definition": "u",
                "staff": {r: {"always": n} for r, n in (staff or {"r1": 1}).items()},
            },
            *(extra_instances or []),
        ],
        [fixed("t", 10), fixed("long", 3 * 60), *params],
        sink=sink,
    )
    install_stop(world)
    return world


def started(world: Any, subject: str, step: str) -> float | None:
    return world.truth.require(StepState, f"case/{subject}/1/{step}").started


def test_a_step_in_the_window_of_a_timetable_falls_out_of_step_when_the_timetable_moves(
    tmp_path: Path,
) -> None:
    steps = [
        {
            "step": "act",
            "who": ["r1"],
            "how_long": "param:t",
            "when_allowed": "param:own-time",
            "window": {"of": "timetable:rounds", "after": "param:long", "otherwise": "anyway"},
        }
    ]

    def run_with(rounds_at: str, root: Path) -> RunLog:
        sink = ListSink()
        world = one_unit(
            root,
            steps,
            [hours("own-time", "12:00", "12:30"), hours("rounds-time", rounds_at, "23:59")],
            timetables=[{"timetable": "rounds", "at": ["param:rounds-time"]}],
            sink=sink,
        )
        subject = world.admit("door", 0)
        run(world, DAY)
        assert started(world, subject, "act") == 12 * HOUR
        return RunLog.from_sink(0, sink)

    assert not run_with("10:00", tmp_path / "in").events("out_of_step")
    moved = run_with("08:00", tmp_path / "out").events("out_of_step")
    assert len(moved) == 1 and moved[0]["cause"] == "outside the window of timetable rounds"


def test_two_tasks_meant_together_are_done_apart_when_their_timetables_miss_each_other(
    tmp_path: Path,
) -> None:
    def pair(second_role_hours: tuple[str, str], root: Path) -> RunLog:
        steps = [
            {
                "step": "first",
                "who": ["r1"],
                "how_long": "param:t",
                "window": {"of": "timetable:mine", "after": "param:long", "otherwise": "wait"},
            },
            {
                "step": "second",
                "who": ["r2"],
                "how_long": "param:t",
                "when_allowed": "param:theirs",
                "window": {
                    "of": "step:first",
                    "after": "param:long",
                    "otherwise": "anyway",
                    "consequence": "param:harm-share",
                    "consequence_is": "came_to_harm",
                },
            },
        ]
        sink = ListSink()
        world = one_unit(
            root,
            steps,
            [
                hours("mine-time", "09:00", "23:59"),
                hours("theirs", *second_role_hours),
                {
                    "name": "harm-share",
                    "kind": "event_rate",
                    "value": {"dist": "fixed", "value": 1.0},
                    "traces_to": [],
                    "confidence": "Assumed",
                },
            ],
            timetables=[{"timetable": "mine", "at": ["param:mine-time"]}],
            staff={"r1": 1, "r2": 1},
            sink=sink,
        )
        for n in range(5):
            world.admit("door", n)
        run(world, DAY)
        return RunLog.from_sink(0, sink)

    apart = pair(("15:00", "16:00"), tmp_path / "apart")
    assert len(apart.events("out_of_step")) == 5
    assert len(apart.events("came_to_harm")) == 5  # at the rate content set: here, every time
    aligned = pair(("09:00", "11:00"), tmp_path / "aligned")
    assert not aligned.events("out_of_step") and not aligned.events("came_to_harm")


def test_a_step_for_two_waits_for_both_and_is_done_alone_when_one_does_not_come(
    tmp_path: Path,
) -> None:
    steps = [
        {"step": "busy", "who": ["r2"], "how_long": "param:long"},
        {"step": "pause", "how_long": "param:t"},
        {
            "step": "together",
            "after": ["pause"],
            "who": ["r1", "r2"],
            "how_long": "param:t",
            "together": {"within": "param:half", "otherwise": "alone"},
        },
    ]
    sink = ListSink()
    world = one_unit(tmp_path, steps, [fixed("half", 30)], staff={"r1": 1, "r2": 1}, sink=sink)
    subject = world.admit("door", 0)
    run(world, 5 * HOUR)
    state = world.truth.require(StepState, f"case/{subject}/1/together")
    log = RunLog.from_sink(0, sink)
    assert started(world, subject, "busy") == 0.0  # the second role is busy from the start
    # Ready at ten minutes; nobody of the second role free by forty: done by the first alone.
    assert state.started == 40 * MIN and len(state.workers) == 1
    assert state.workers[0].startswith("u1/r1/")
    assert log.events("done_apart")[0]["cause"] == "not all free together in time"


def prep_world(root: Path, prep_minutes: float, sink: ListSink) -> tuple[Any, str]:
    prep = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "prepare", "who": ["r1"], "how_long": "param:prep", "point": "p1"},
                    {"step": "wait", "after": ["prepare"], "how_long": "param:days"},
                ],
            }
        ],
        "facts": [{"fact": "prepared", "becomes_true": "point:p1"}],
    }
    theatre = {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "table", "bookable": True}],
        "demand": [
            {
                "source": "booking",
                "service": "s2",
                "chain": "op",
                "books": {
                    "place": "table",
                    "duration": "param:t",
                    "conditions": [{"fact": "prepared"}],
                },
            }
        ],
        "chains": [
            {
                "chain": "op",
                "patient_comes": False,
                "steps": [{"step": "operate", "who": ["r2"], "how_long": "param:t"}],
            }
        ],
    }
    world = bench(
        root,
        {"u": prep, "th": theatre},
        [
            {"id": "u1", "definition": "u", "staff": {"r1": {"always": 4}}},
            {
                "id": "th",
                "definition": "th",
                "places": {"table": 1},
                "staff": {"r2": {"always": 1}},
            },
        ],
        [fixed("t", 10), fixed("prep", prep_minutes), fixed("days", 3 * 24 * 60)],
        sink=sink,
    )
    install_stop(world)
    subject = world.admit("door", 0)
    world.book("th", "s2", subject, 2 * HOUR)
    return world, subject


def test_a_slot_whose_preparation_ran_late_is_lost_and_booked_again_one_on_time_is_kept(
    tmp_path: Path,
) -> None:
    on_time, late = ListSink(), ListSink()
    world, _ = prep_world(tmp_path / "on", 60, on_time)
    run(world, 3 * DAY)
    kept = RunLog.from_sink(0, on_time)
    assert not kept.events("slot_lost") and occurrences([kept], "documents").total == 0
    world, _ = prep_world(tmp_path / "late", 3 * 60, late)
    run(world, 3 * DAY)
    lost = RunLog.from_sink(0, late)
    events = lost.events("slot_lost")
    assert len(events) == 1 and events[0]["cause"] == "not ready: fact prepared"
    # Booked again a day later; by then it is ready, and the slot is kept.
    assert events[0]["rebooked"].endswith("/2")


def setting(name: str, value: float, kind: str = "setting") -> dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": value},
        "traces_to": [],
        "confidence": "Assumed",
    }


def test_a_checked_in_patient_whose_slot_is_lost_is_operated_on_once(
    tmp_path: Path,
) -> None:
    theatre = {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "table", "bookable": True}],
        "demand": [
            {
                "source": "booking",
                "service": "s2",
                "chain": "op",
                "books": {
                    "place": "table",
                    "duration": "param:t",
                    "conditions": [{"fact": "ready"}],
                },
            }
        ],
        "chains": [
            {
                "chain": "op",
                "steps": [
                    {
                        "step": "operate",
                        "who": ["r2"],
                        "how_long": "param:t",
                        "not_before": "booked_start",
                    }
                ],
            }
        ],
    }
    world = bench(
        tmp_path,
        {"th": theatre},
        [{"id": "th", "definition": "th", "places": {"table": 1}, "staff": {"r2": {"always": 1}}}],
        [fixed("t", 10), fixed("front", 5, "stand_in_time")],
        services=["s2"],
        stand_ins=[{"service": "s1", "time": "param:front"}],
    )
    install_stop(world)
    booking = world.book("th", "s2", "p/door/0", 2 * HOUR)
    subject = world.admit("door", 0, booking=booking)  # checked in early, not yet prepared
    run(world, 3 * HOUR)  # the slot came at two and was lost
    patient = world.truth.require(Patient, subject)
    world._set(patient, facts={"ready": {"true": world.clock.now}})  # prepared, late
    run(world, DAY + 3 * HOUR)  # the replacement slot comes, and is kept
    operations = [c for c in world.truth.all(Case) if c.chain == "op"]
    assert len(operations) == 1, [(c.id, c.booking, c.status) for c in operations]
    assert operations[0].status == "done"
    assert [b.status for b in world.truth.all(Booking) if b.status == "lost"] == ["lost"]


def test_a_booked_clinician_must_know_what_the_step_needs(tmp_path: Path) -> None:
    clinic = {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "room", "bookable": True}],
        "demand": [
            {
                "source": "booking",
                "service": "s2",
                "chain": "see",
                "books": {"place": "room", "people": ["r2"], "duration": "param:five"},
            }
        ],
        "chains": [
            {
                "chain": "see",
                "steps": [
                    {"step": "check", "who": ["r2"], "how_long": "param:five", "point": "p1"},
                    {
                        "step": "treat",
                        "who": ["r2"],
                        "who_binding": {"r2": "booked"},
                        "after": ["check"],
                        "how_long": "param:five",
                        "needs_known": {"result": "r2"},
                    },
                ],
            }
        ],
        "facts": [{"fact": "result", "becomes_true": "point:p1"}],
    }
    world = bench(
        tmp_path,
        {"c": clinic},
        [{"id": "c1", "definition": "c", "places": {"room": 1}, "staff": {"r2": {"always": 2}}}],
        [fixed("five", 5), fixed("front", 5, "stand_in_time")],
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        services=["s2"],
        stand_ins=[{"service": "s1", "time": "param:front"}],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
    )
    install_stop(world)
    people = sorted(p.id for p in world.truth.all(Person))
    booked = people[1]  # not the one who checks: the first free by id does that
    booking = world.book("c1", "s2", "p/door/0", 0.0, people={"r2": booked})
    subject = world.admit("door", 0, booking=booking)
    run(world, 2 * HOUR)
    check = world.truth.require(StepState, f"case/{subject}/1/check")
    treat = world.truth.require(StepState, f"case/{subject}/1/treat")
    assert check.workers == (people[0],)
    assert treat.workers == (booked,)
    # The booked clinician learned the result by reading it before treating.
    assert f"{subject}|result" in world.truth.require(Person, booked).knows
    assert treat.started is not None and treat.started >= (check.finished or 0) + 15 * MIN - 1


def test_a_booked_clinician_off_shift_neither_reads_nor_starts_until_back(
    tmp_path: Path,
) -> None:
    clinic = {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "room", "bookable": True}],
        "demand": [
            {
                "source": "booking",
                "service": "s2",
                "chain": "see",
                "books": {"place": "room", "people": ["r2"], "duration": "param:five"},
            }
        ],
        "chains": [
            {
                "chain": "see",
                "steps": [
                    # Checked by anyone of the role; treated by the one booked.
                    {"step": "check", "who": ["r2"], "how_long": "param:five", "point": "p1"},
                    {
                        "step": "treat",
                        "who": ["r2"],
                        "who_binding": {"r2": "booked"},
                        "after": ["check"],
                        "how_long": "param:five",
                        "needs_known": {"result": "r2"},
                    },
                ],
            }
        ],
        "facts": [{"fact": "result", "becomes_true": "point:p1", "known_by_present": False}],
    }
    sink = ListSink()
    world = bench(
        tmp_path,
        {"c": clinic},
        [
            {
                "id": "c1",
                "definition": "c",
                "places": {"room": 1},
                "staff": {"r2": {"day": 1, "always": 1}},
            }
        ],
        [fixed("five", 5), fixed("front", 5, "stand_in_time")],
        shifts={
            "always": {"start": "00:00", "end": "24:00"},
            "day": {"start": "08:00", "end": "20:00"},
        },
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        services=["s2"],
        stand_ins=[{"service": "s1", "time": "param:front"}],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
        sink=sink,
    )
    install_stop(world)
    booked = "c1/r2/day-1"
    start = 19 * HOUR + 58 * MIN  # two minutes before the booked clinician's shift ends
    booking = world.book("c1", "s2", "p/door/0", start, people={"r2": booked})
    run(world, start - MIN)
    subject = world.admit("door", 0, booking=booking)
    run(world, 2 * DAY)
    check = world.truth.require(StepState, f"case/{subject}/1/check")
    treat = world.truth.require(StepState, f"case/{subject}/1/treat")
    assert check.finished is not None and check.finished > 20 * HOUR  # after their shift
    # Back at eight the next morning; they read the result (fifteen minutes), then treat.
    assert treat.workers == (booked,)
    assert treat.started is not None and abs(treat.started - (DAY + 8 * HOUR + 15 * MIN)) < 1, (
        treat.started
    )
    log = RunLog.from_sink(0, sink)
    read = log.first("came_to_know", person=booked, subject=subject)
    assert read is not None and read["at"] >= DAY + 8 * HOUR, read  # not read from home
    assert log.first("waiting_for", why="booked_off_shift", subject=subject) is not None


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


def test_a_step_needing_two_roles_waits_until_both_are_free_at_once(tmp_path: Path) -> None:
    unit = {
        "places": [{"kind": "nook"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "busy", "who": ["r2"], "how_long": "param:t"},
                    {"step": "together", "who": ["r1", "r2"], "how_long": "param:t"},
                ],
            }
        ],
    }
    world = staffed_unit(tmp_path, unit, {"r1": {"always": 1}, "r2": {"always": 1}})
    case = world.start_case("u1", "c", "patient", "x1")
    run(world, HOUR)
    busy = world.truth.require(StepState, f"{case}/busy")
    together = world.truth.require(StepState, f"{case}/together")
    # One person of the second role: the shared step never ran while they did the other.
    assert together.started is not None and busy.started is not None
    first, second = sorted((together, busy), key=lambda s: s.started or 0.0)
    assert second.started is not None and first.finished is not None
    assert second.started >= first.finished
    assert len(together.workers) == 2
