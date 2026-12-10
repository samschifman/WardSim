# SPDX-License-Identifier: Apache-2.0
"""Breaks, handover, staying late, and who has noticed what (H33)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_world import Case, Person, StepState, World

MIN, HOUR = 60.0, 3600.0
SHIFTS = {"day": {"start": "07:00", "end": "19:00"}, "night": {"start": "19:00", "end": "07:00"}}
UNIT = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:ta"}]}],
}


def staff_time(name: str, minutes: float) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "staff_time",
        "value": {"dist": "fixed", "value": minutes, "unit": "minutes"},
        "traces_to": [],
        "confidence": "Assumed",
    }


def setting(name: str, value: float, unit: str | None = None) -> dict[str, Any]:
    v: dict[str, Any] = {"dist": "fixed", "value": value}
    if unit:
        v["unit"] = unit
    return {"name": name, "kind": "setting", "value": v, "traces_to": [], "confidence": "Assumed"}


def unit(
    tmp_path: Path, behaviour: list[dict[str, Any]], *, rules: str = "default", ta: float = 10
) -> tuple[World, ListSink]:
    sink = ListSink()
    kernel = Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink,
    )
    world = bench(
        tmp_path,
        {"u": UNIT},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"day": 1, "night": 1}}}],
        [fixed("ta", ta)],
        shifts=SHIFTS,
        behaviour=behaviour,
        kernel=kernel,
        plugins=default_registry().resolve({"staff_rules": rules}),
    )
    install_stop(world)
    return world, sink


def test_a_handover_delays_new_work_by_its_length_and_loses_nothing(tmp_path: Path) -> None:
    plain, _ = unit(tmp_path / "plain", [])
    handing, sink = unit(tmp_path / "handover", [staff_time("handover-per-patient", 3)])
    for world in (plain, handing):
        run(world, 19 * HOUR)
        world.start_case("u1", "c", "patient", "x")
        run(world, 21 * HOUR)
    started = {
        name: w.truth.require(StepState, "case/x/1/a").started
        for name, w in (("plain", plain), ("handover", handing))
    }
    assert started["plain"] == 19 * HOUR
    assert started["handover"] == 19 * HOUR + 3 * MIN  # one patient's handover, then work
    assert all(c.status == "done" for c in handing.truth.all(Case))  # nothing lost
    notes = {e.sim_time: e.payload for e in sink.entries if e.payload.get("event") == "handover"}
    assert set(notes) == {7 * HOUR, 19 * HOUR}  # at every change of shift
    evening = notes[19 * HOUR]
    assert evening["leaving"] == "u1/r1/day-1" and evening["arriving"] == "u1/r1/night-1"


def test_a_break_takes_a_person_away_for_its_length_and_returns_them(tmp_path: Path) -> None:
    world, sink = unit(
        tmp_path,
        [
            staff_time("break-length", 20),
            setting("breaks-per-shift", 1),
            setting("break-taken-share", 1.0),
        ],
    )
    run(world, 7 * HOUR + 1)  # the day shift starts; its one break is at its middle, 13:00
    run(world, 13 * HOUR + 5 * MIN)
    assert world.truth.require(Person, "u1/r1/day-1").status == "on_break"
    world.start_case("u1", "c", "patient", "x")
    run(world, 14 * HOUR)
    assert world.truth.require(StepState, "case/x/1/a").started == 13 * HOUR + 20 * MIN
    assert world.truth.require(Person, "u1/r1/day-1").status == "free"
    assert [e.payload["person"] for e in sink.entries if e.payload.get("event") == "break"].count(
        "u1/r1/day-1"
    ) == 1


def test_a_break_not_taken_is_logged_as_missed(tmp_path: Path) -> None:
    world, sink = unit(
        tmp_path,
        [
            staff_time("break-length", 20),
            setting("breaks-per-shift", 1),
            setting("break-taken-share", 0.0),
        ],
    )
    run(world, 20 * HOUR)
    assert [e for e in sink.entries if e.payload.get("event") == "break_missed"]
    assert not [e for e in sink.entries if e.payload.get("event") == "break"]


def test_someone_busy_past_the_end_of_their_shift_is_marked_as_staying_late(tmp_path: Path) -> None:
    world, _ = unit(tmp_path, [], ta=60)
    run(world, 18 * HOUR + 30 * MIN)
    world.start_case("u1", "c", "patient", "x")
    run(world, 19 * HOUR + 1)
    day = world.truth.require(Person, "u1/r1/day-1")
    assert (day.on_shift, day.status, day.staying_late) == (False, "busy", True)
    run(world, 20 * HOUR)
    assert world.truth.require(Person, "u1/r1/day-1").staying_late is False


def test_with_human_limits_the_first_sighting_of_ready_work_is_logged(tmp_path: Path) -> None:
    world, sink = unit(
        tmp_path, [setting("board-check-interval", 30, "minutes")], rules="human_limits"
    )
    run(world, 8 * HOUR)
    world.start_case("u1", "c", "patient", "x")
    run(world, 10 * HOUR)
    (note,) = [e.payload for e in sink.entries if e.payload.get("event") == "noticed"]
    step = world.truth.require(StepState, "case/x/1/a")
    assert note["step"] == step.id and note["person"] == "u1/r1/day-1"
    assert step.ready_since <= note["at"] <= step.started
