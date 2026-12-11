# SPDX-License-Identifier: Apache-2.0
"""Dues that lapse; things in force until ended; things that travel (part 2.5, M8)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.harness import RunLog, occurrences, trial

from wardsim_plugins import default_registry
from wardsim_world import StepState

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0

WARD = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [{"chain": "c", "steps": [{"step": "stay", "how_long": "param:stay"}]}],
    "dues": [
        {
            "due": "look",
            "who": "r1",
            "every": "param:hourly",
            "how_long": "param:five",
            "visibility": 3,
        },
        {
            "due": "turn",
            "who": "r1",
            "every": "param:two-hourly",
            "how_long": "param:ten",
            "visibility": 1,
            "consequence": "param:harm",
            "consequence_is": "came_to_harm",
        },
    ],
}


def ward(root: Path, seed: int, nurses: int, upkeep: str, sink: ListSink) -> Any:
    return bench(
        root,
        {"u": WARD},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": nurses}}}],
        [
            fixed("stay", 12 * 60),
            fixed("hourly", 60),
            fixed("two-hourly", 120),
            fixed("five", 5),
            fixed("ten", 10),
            {
                "name": "harm",
                "kind": "event_rate",
                "value": {"dist": "fixed", "value": 0.1},
                "traces_to": [],
                "confidence": "Assumed",
            },
        ],
        behaviour=[
            {
                "name": "due-lapse-load",
                "kind": "setting",
                "value": {"dist": "fixed", "value": 0.5},
                "traces_to": [],
                "confidence": "Assumed",
            }
        ],
        per_day=40,
        seed=seed,
        sink=sink,
        plugins=default_registry().resolve({"upkeep": upkeep}),
    )


def ward_logs(tmp_path: Path, nurses: int, upkeep: str = "least_visible") -> list[RunLog]:
    def make(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        return ward(root, seed, nurses, upkeep, sink), sink

    return trial(make, seeds=range(3), until=2 * DAY, root=tmp_path)


def test_with_too_few_staff_dues_lapse_least_visible_first_and_not_when_staffed(
    tmp_path: Path,
) -> None:
    short = ward_logs(tmp_path / "short", nurses=1)
    lapsed = occurrences(short, "due_lapsed")
    assert lapsed.runs_with == 3
    by_due = Counter(e["due"] for log in short for e in log.events("due_lapsed"))
    assert by_due["turn"] > by_due["look"], by_due
    assert all(e["load"] > 0.5 for log in short for e in log.events("due_lapsed"))
    # A lapse raises nothing for staff: no step, no message, only the log's entry.
    assert occurrences(short, "came_to_harm").occurred  # drawn at the rate content set
    staffed = ward_logs(tmp_path / "staffed", nurses=8)
    assert not occurrences(staffed, "due_lapsed").occurred
    # With the plain behaviour nothing lapses, however short the staff.
    plain = ward_logs(tmp_path / "plain", nurses=1, upkeep="default")
    assert not occurrences(plain, "due_lapsed").occurred


def pump_world(root: Path, sink: ListSink, *, past_need: bool) -> Any:
    steps: list[dict[str, Any]] = [
        {
            "step": "start",
            "who": ["r1"],
            "with_what": ["pump"],
            "how_long": "param:t",
            "holds": {"acquire": ["equipment:pump"]},
        },
        {"step": "course", "after": ["start"], "how_long": "param:hour"},
        {
            "step": "stop",
            "who": ["r1"],
            "after": ["course"],
            "how_long": "param:t",
            **(
                {"need_ends": ["equipment:pump"]}
                if past_need
                else {"holds": {"release": ["equipment:pump"]}}
            ),
        },
    ]
    if past_need:
        steps.append(
            {
                "step": "review",
                "who": ["r1"],
                "after": ["stop"],
                "how_long": "param:t",
                "holds": {"release": ["equipment:pump"]},
                "window": {"of": "timetable:rounds", "after": "param:t", "otherwise": "wait"},
            }
        )
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "equipment": [{"kind": "pump"}],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": steps}],
        "timetables": [{"timetable": "rounds", "at": ["param:round-time"]}],
    }
    world = bench(
        root,
        {"u": unit},
        [{"id": "u1", "definition": "u", "equipment": {"pump": 1}, "staff": {"r1": {"always": 2}}}],
        [
            fixed("t", 5),
            fixed("hour", 60),
            {
                "name": "round-time",
                "kind": "hours",
                "value": {"dist": "hours", "start": "09:00", "end": "10:00"},
                "traces_to": [],
                "confidence": "Assumed",
            },
        ],
        sink=sink,
    )
    install_stop(world)
    return world


def test_a_thing_in_force_stays_after_its_need_until_reviewed_and_the_next_patient_waits(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    world = pump_world(tmp_path / "a", sink, past_need=True)
    first = world.admit("door", 0)
    second = world.admit("door", 1)
    run(world, DAY)
    log = RunLog.from_sink(0, sink)
    ended = log.first("need_ended", subject=first)
    held = log.first("held_past_need")
    assert ended is not None and held is not None
    assert abs(held["seconds"] - (9 * HOUR + 5 * MIN - ended["at"])) < 1  # until the round
    link = log.first("waiting_for", subject=second, why="held_past_need")
    assert link is not None and link["thing"] == "u1/pump-1" and link["held_for"] == first
    assert world.truth.require(StepState, f"case/{second}/1/start").started >= held["at"]
    # Released at the step that ends the need: nothing outstays it.
    plain = ListSink()
    world = pump_world(tmp_path / "b", plain, past_need=False)
    world.admit("door", 0)
    world.admit("door", 1)
    run(world, DAY)
    assert not RunLog.from_sink(0, plain).events("held_past_need")


def travel_world(root: Path, sink: ListSink, follows: float) -> Any:
    first = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "take-in", "who": ["r1"], "how_long": "param:t", "gives": ["bag"]}
                ],
            }
        ],
    }
    second = {
        "offers": ["s2"],
        "roles": ["r1"],
        "demand": [{"source": "request", "service": "s2", "chain": "d"}],
        "chains": [
            {
                "chain": "d",
                "steps": [
                    {"step": "use", "who": ["r1"], "how_long": "param:t", "needs_things": ["bag"]}
                ],
            }
        ],
    }
    world = bench(
        root,
        {"a": first, "b": second},
        [
            {"id": "ua", "definition": "a", "staff": {"r1": {"always": 1}}},
            {"id": "ub", "definition": "b", "staff": {"r1": {"always": 1}}},
        ],
        [fixed("t", 5)],
        behaviour=[
            fixed("thing-follow-delay", 45, "setting"),
            {
                "name": "thing-follows-share",
                "kind": "setting",
                "value": {"dist": "fixed", "value": follows},
                "traces_to": [],
                "confidence": "Assumed",
            },
        ],
        services=["s1", "s2"],
        sink=sink,
        plugins=default_registry().resolve({"upkeep": "least_visible"}),
    )
    install_stop(world)
    return world


def test_after_a_move_a_step_needing_the_patients_things_waits_by_the_rule(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    world = travel_world(tmp_path / "asked", sink, follows=0.0)
    subject = world.admit("door", 0)
    run(world, 3 * HOUR)
    log = RunLog.from_sink(0, sink)
    assert log.first("thing_left_behind", subject=subject)["how"] == "asked"
    asked = log.first("thing_asked_for", subject=subject)
    assert asked is not None
    use = world.truth.require(StepState, f"case/{subject}/2/use")
    assert use.started == asked["at"] + 45 * MIN
    sink = ListSink()
    world = travel_world(tmp_path / "now", sink, follows=1.0)
    subject = world.admit("door", 0)
    run(world, 3 * HOUR)
    assert world.truth.require(StepState, f"case/{subject}/2/use").started == 5 * MIN
