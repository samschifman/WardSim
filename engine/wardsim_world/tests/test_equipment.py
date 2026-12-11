# SPDX-License-Identifier: Apache-2.0
"""Devices of any kind: fixed or mobile, where they are, and lent between units (H34)."""

from __future__ import annotations

from pathlib import Path

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_world import Equipment, StepState, World

MIN, HOUR = 60.0, 3600.0

PUMPS = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}, {"kind": "scan-room"}],
    "equipment": [
        {"kind": "gizmo", "lend_to": ["u"], "rests": "where_used"},
        {"kind": "scanner", "mobility": "fixed", "at": "scan-room"},
    ],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "infuse", "where": "nook", "with_what": ["gizmo"], "how_long": "param:t"}
            ],
        },
        {
            "chain": "scan",
            "steps": [{"step": "scan", "with_what": ["scanner"], "how_long": "param:t"}],
        },
    ],
}


def hospital(tmp_path: Path, *, lending: str = "default") -> tuple[World, ListSink]:
    sink = ListSink()
    kernel = Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink,
    )
    world = bench(
        tmp_path,
        {"u": PUMPS},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 8, "scan-room": 1},
                "staff": {"r1": {"always": 1}},
                "equipment": {"gizmo": 3, "scanner": 1},
            },
            {
                "id": "u2",
                "definition": "u",
                "places": {"nook": 8, "scan-room": 1},
                "staff": {"r1": {"always": 1}},
                "equipment": {"gizmo": 2, "scanner": 1},
            },
        ],
        [fixed("t", 60), fixed("walk", 5, "travel_time")],
        travel={"default": "param:walk"},
        kernel=kernel,
        plugins=default_registry().resolve({"lending": lending}),
    )
    install_stop(world)
    return world, sink


def infusing(world: World, count: int) -> list[str]:
    return [world.start_case("u1", "c", "patient", f"x{i}") for i in range(count)]


def test_three_devices_and_five_patients_leave_two_waiting_on_the_kind(tmp_path: Path) -> None:
    world, _ = hospital(tmp_path)
    cases = infusing(world, 5)
    run(world, 10 * MIN)
    states = [world.truth.require(StepState, f"{c}/infuse").status for c in cases]
    assert states.count("in_progress") == 3 and states.count("ready") == 2
    # A gizmo in use is where the work is: at the patient's nook.
    held = [e for e in world.truth.query(Equipment, unit="u1") if e.status == "held"]
    assert all(e.location and "/nook-" in e.location for e in held)


def test_with_borrowing_a_device_comes_from_another_unit_after_the_fetch_and_goes_back(
    tmp_path: Path,
) -> None:
    world, sink = hospital(tmp_path, lending="borrow")
    cases = infusing(world, 5)
    run(world, 1 * MIN)
    fetching = [e for e in world.truth.query(Equipment, unit="u2") if e.status == "fetching"]
    assert len(fetching) == 2 and all(e.lent_to == "u1" for e in fetching)
    run(world, 10 * MIN)
    late = [world.truth.require(StepState, f"{c}/infuse") for c in cases]
    assert sorted(s.started for s in late if s.started is not None)[-2:] == [5 * MIN, 5 * MIN]
    borrowed = [e for e in world.truth.query(Equipment, unit="u2") if e.lent_to == "u1"]
    assert len(borrowed) == 2 and all(e.unit == "u2" for e in borrowed)  # still u2's
    run(world, 2 * HOUR)
    home = [e for e in world.truth.query(Equipment, unit="u2") if e.equipment_kind == "gizmo"]
    assert all(e.lent_to is None and e.location == "u2" and e.status == "free" for e in home)
    events = [
        e.payload["event"]
        for e in sink.entries
        if e.payload.get("event", "").startswith("equipment_")
    ]
    assert events.count("equipment_lent") == 2 and events.count("equipment_returned") == 2


def test_without_borrowing_the_unit_waits_for_its_own(tmp_path: Path) -> None:
    world, sink = hospital(tmp_path)
    cases = infusing(world, 5)
    run(world, 2 * HOUR + 1)
    starts = sorted(world.truth.require(StepState, f"{c}/infuse").started for c in cases)
    assert starts == [0, 0, 0, HOUR, HOUR]
    assert not [e for e in sink.entries if e.payload.get("event") == "equipment_lent"]


def test_a_fixed_device_is_a_place_the_patient_goes_to_and_queues_for(tmp_path: Path) -> None:
    world, _ = hospital(tmp_path)
    first = world.start_case("u1", "scan", "patient", "a")
    second = world.start_case("u1", "scan", "patient", "b")
    run(world, 10 * MIN)
    one = world.truth.require(StepState, f"{first}/scan")
    two = world.truth.require(StepState, f"{second}/scan")
    assert one.status == "in_progress" and one.place == "u1/scan-room-1"
    assert two.status == "ready"  # queueing for the scanner
    scanner = world.truth.require(Equipment, "u1/scanner-1")
    assert scanner.location == "u1/scan-room-1"
    run(world, 2 * HOUR)
    assert world.truth.require(StepState, f"{second}/scan").started == HOUR
    assert world.truth.require(Equipment, "u1/scanner-1").location == "u1/scan-room-1"
