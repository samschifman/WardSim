# SPDX-License-Identifier: Apache-2.0
"""What the engine already does for the capabilities of part 2.5, tried on invented hospitals
before the audit says anything is missing (``findings/M1-audit.md``). Each test pins today's
behaviour, which every later phase keeps while its new capability is off."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_world import Person, StepState, World

MIN, HOUR = 60.0, 3600.0


def one_unit(tmp_path: Path, unit: dict[str, Any], staff: dict[str, Any], **kw: Any) -> World:
    world = bench(
        tmp_path,
        {"u": {"offers": ["s1"], "roles": sorted(staff), **unit}},
        [{"id": "u1", "definition": "u", "places": {"nook": 2}, "staff": staff}],
        [fixed("t", 10), fixed("w", 30, "stand_in_time")],
        **kw,
    )
    install_stop(world)
    return world


def test_g9_a_step_needing_two_roles_waits_until_both_are_free_at_once(tmp_path: Path) -> None:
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
    world = one_unit(tmp_path, unit, {"r1": {"always": 1}, "r2": {"always": 1}})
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


def test_g6_a_message_to_someone_off_shift_waits_in_their_inbox_until_they_return(
    tmp_path: Path,
) -> None:
    unit = {"places": [{"kind": "nook"}], "chains": [{"chain": "c", "steps": [{"step": "a"}]}]}
    world = one_unit(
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


def test_g5_a_step_waits_for_every_request_of_one_named_service(tmp_path: Path) -> None:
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
    world = one_unit(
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


def test_g14_a_step_can_be_allowed_only_on_some_days_and_hours_and_since_m10_a_shift_too(
    tmp_path: Path,
) -> None:
    unit = {
        "places": [{"kind": "nook"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "when_allowed": "param:open"}]}],
    }
    hours = {
        "name": "open",
        "kind": "hours",
        "value": {"dist": "hours", "days": ["tue"], "start": "09:00", "end": "17:00"},
        "traces_to": [],
        "confidence": "Assumed",
    }
    world = bench(
        tmp_path,
        {"u": {"offers": ["s1"], "roles": ["r1"], **unit}},
        [{"id": "u1", "definition": "u", "places": {"nook": 1}, "staff": {"r1": {"always": 1}}}],
        [hours],
    )
    install_stop(world)
    case = world.start_case("u1", "c", "patient", "x1")
    run(world, 3 * 24 * HOUR)
    # Second zero is a Monday at midnight: the step waits for Tuesday at nine.
    assert world.truth.require(StepState, f"{case}/a").started == 24 * HOUR + 9 * HOUR
    # At M1 a shift had only a start and an end, the same every day; M10 gave it days.
    assert set(type(world.hospital.shifts["always"]).model_fields) == {"start", "end", "days"}
    assert world.hospital.shifts["always"].days == ()
