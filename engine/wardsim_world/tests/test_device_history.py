# SPDX-License-Identifier: Apache-2.0
"""Faults, planned maintenance, cleaning, a device's history, and the record of it (H35)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_record.base import EXT_OWNING_UNIT
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_kernel import Kernel
from wardsim_record import Documenter, RecordView
from wardsim_world import Equipment

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0
START = datetime(2027, 3, 1, tzinfo=UTC)

UNIT = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}],
    "equipment": [
        {
            "kind": "widget",
            "name": "Widget {n}",
            "faults": "param:widget-faults",
            "repair": "param:widget-repair",
            "maintenance_every": "param:widget-service-every",
            "maintenance_takes": "param:widget-service",
            "cleaned": "param:widget-clean",
        }
    ],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "watch", "where": "nook", "with_what": ["widget"], "how_long": "param:t"}
            ],
        }
    ],
}


def rate(name: str, per_year: float) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "event_rate",
        "value": {"dist": "fixed", "value": per_year, "unit": "per_year"},
        "traces_to": [],
        "confidence": "Assumed",
    }


def hours(name: str, value: float, unit: str = "hours") -> dict[str, Any]:
    return {
        "name": name,
        "kind": "step_duration",
        "value": {"dist": "fixed", "value": value, "unit": unit},
        "traces_to": [],
        "confidence": "Assumed",
    }


def block(tmp_path: Path, faults_per_year: float = 365.0) -> dict[str, Any]:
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
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 4},
                "staff": {"r1": {"always": 1}},
                "equipment": {"widget": 2},
            }
        ],
        [
            fixed("t", 60),
            rate("widget-faults", faults_per_year),
            hours("widget-repair", 2),
            hours("widget-service-every", 30, "days"),
            hours("widget-service", 4),
            hours("widget-clean", 5, "minutes"),
        ],
        kernel=kernel,
        build=False,
    )
    view = RecordView()
    Documenter(world, view, lambda s: START + timedelta(seconds=s)).write_static()
    world.build()
    install_stop(world)
    return {"world": world, "view": view, "sink": sink}


def notes(sink: ListSink, event: str) -> list[dict[str, Any]]:
    return [e.payload for e in sink.entries if e.payload.get("event") == event]


def test_a_fault_takes_a_device_out_for_its_repair_and_puts_it_back(tmp_path: Path) -> None:
    made = block(tmp_path)
    world, sink = made["world"], made["sink"]
    run(world, 3 * DAY)
    out = [n for n in notes(sink, "device_out") if n["why"] == "faulty"]
    back = [n for n in notes(sink, "device_back") if n["why"] == "faulty"]
    assert out and back and out[0]["seconds"] == 2 * HOUR
    first = out[0]["equipment"]
    times = [e.sim_time for e in sink.entries if e.payload.get("equipment") == first]
    assert times  # it went out and came back at times recorded against it
    assert world.truth.require(Equipment, first).faults >= 1


def test_planned_maintenance_is_in_the_roster_before_it_happens(tmp_path: Path) -> None:
    made = block(tmp_path, faults_per_year=0.0001)
    world, sink = made["world"], made["sink"]
    planned = world.roster(until=31 * DAY)["maintenance"]
    assert {m["equipment"] for m in planned} == {"u1/widget-1", "u1/widget-2"}
    first = min(planned, key=lambda m: m["at"])
    assert not notes(sink, "device_out")  # nothing has happened yet
    run(world, first["at"] + MIN)
    (went,) = [n for n in notes(sink, "device_out") if n["equipment"] == first["equipment"]]
    assert went["why"] == "maintenance" and went["seconds"] == 4 * HOUR


def test_a_devices_whole_history_can_be_read_from_the_log_by_its_id(tmp_path: Path) -> None:
    made = block(tmp_path)
    world, sink = made["world"], made["sink"]
    for i in range(6):
        world.start_case("u1", "c", "patient", f"x{i}")
    run(world, 2 * DAY)
    device = "u1/widget-1"
    mine = [
        e
        for e in sink.entries
        if e.payload.get("entityId") == device or e.payload.get("equipment") == device
    ]
    statuses = [
        (e.payload.get("after") or {}).get("status") for e in mine if e.payload.get("entityId")
    ]
    events = {e.payload.get("event") for e in mine if e.payload.get("event")}
    assert "held" in statuses and "cleaning" in statuses  # every use, and the clean after it
    assert {"device_cleaning", "device_out", "device_back"} <= events  # and every fault
    holders = {(e.payload.get("after") or {}).get("owner") for e in mine} - {None}
    assert holders  # which cases it was with


def test_a_device_is_cleaned_after_each_use(tmp_path: Path) -> None:
    made = block(tmp_path, faults_per_year=0.0001)
    world = made["world"]
    world.start_case("u1", "c", "patient", "x")
    run(world, HOUR + 1)
    used = world.truth.require(Equipment, "u1/widget-1")
    assert used.status == "cleaning"
    run(world, HOUR + 6 * MIN)
    assert world.truth.require(Equipment, "u1/widget-1").status == "free"


def test_the_record_says_what_a_device_is_where_it_is_and_whether_it_is_usable(
    tmp_path: Path,
) -> None:
    made = block(tmp_path, faults_per_year=0.0001)
    world, view = made["world"], made["view"]
    world.start_case("u1", "c", "patient", "x")
    run(world, 10 * MIN)
    device = view.get("Device", "u1-widget-1")
    assert device is not None
    assert device["deviceName"] == [{"name": "Widget 1", "type": "user-friendly-name"}]
    assert device["location"] == {"reference": "Location/u1-nook-1"}  # with the patient
    assert {"url": EXT_OWNING_UNIT, "valueReference": {"reference": "Location/u1"}} in device[
        "extension"
    ]
    world.apply_change({"change": "device_fault", "equipment": "u1/widget-2", "hours": 3})
    run(world, 20 * MIN)
    broken = view.get("Device", "u1-widget-2")
    assert broken is not None and broken["status"] == "inactive"
    run(world, 4 * HOUR)
    mended = view.get("Device", "u1-widget-2")
    assert mended is not None and mended["status"] == "active"


# ------------------------------------------------ after the review of part 2 (E3, E15)


def outs(sink: ListSink, device: str) -> list[tuple[float, str, float]]:
    return [
        (e.sim_time, e.payload["why"], e.payload["seconds"])
        for e in sink.entries
        if e.payload.get("event") == "device_out" and e.payload.get("equipment") == device
    ]


def test_maintenance_due_during_a_repair_happens_after_it_and_keeps_its_cycle(
    tmp_path: Path,
) -> None:
    made = block(tmp_path, faults_per_year=0.0001)
    world, sink = made["world"], made["sink"]
    device = "u1/widget-1"
    due = world.truth.require(Equipment, device).maintenance_due
    assert due is not None
    run(world, due - HOUR)
    world.apply_change({"change": "device_fault", "equipment": device, "hours": 10})
    run(world, due + 15 * HOUR)
    assert [(why, s) for _, why, s in outs(sink, device)] == [
        ("faulty", 10 * HOUR),
        ("maintenance", 4 * HOUR),
    ]
    assert outs(sink, device)[1][0] == due + 9 * HOUR  # straight after the repair
    after = world.truth.require(Equipment, device)
    assert after.status == "free" and (after.maintenance_due or 0) > due + 15 * HOUR
    assert any(m["equipment"] == device for m in world.roster(until=due + 31 * DAY)["maintenance"])


def test_a_fault_during_maintenance_is_repaired_after_it_and_faults_go_on(
    tmp_path: Path,
) -> None:
    made = block(tmp_path, faults_per_year=0.0001)
    world, sink = made["world"], made["sink"]
    device = "u1/widget-1"
    due = world.truth.require(Equipment, device).maintenance_due
    assert due is not None
    run(world, due + HOUR)
    world.apply_change({"change": "device_fault", "equipment": device, "hours": 2})
    run(world, due + 7 * HOUR)
    assert [(why, s) for _, why, s in outs(sink, device)] == [
        ("maintenance", 4 * HOUR),
        ("faulty", 2 * HOUR),
    ]
    assert world.truth.require(Equipment, device).faults == 1
    assert any(
        e.kind == "equipment.fault" and e.payload.get("equipment") == device
        for e in world.clock.pending_events()
    )  # its next fault is drawn


def test_a_scripted_fault_on_a_device_in_use_keeps_its_length(tmp_path: Path) -> None:
    made = block(tmp_path, faults_per_year=0.0001)
    world, sink = made["world"], made["sink"]
    world.start_case("u1", "c", "patient", "x")
    run(world, 10 * MIN)
    device = "u1/widget-1"
    assert world.truth.require(Equipment, device).status == "held"
    world.apply_change({"change": "device_fault", "equipment": device, "hours": 8})
    run(world, 2 * HOUR)
    assert [(t, why, s) for t, why, s in outs(sink, device)] == [(HOUR, "faulty", 8 * HOUR)]


def kernel(sink: ListSink | None = None) -> Kernel:
    return Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink or ListSink(),
    )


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


def test_a_device_used_and_released_by_one_step_is_cleaned_once(tmp_path: Path) -> None:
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
