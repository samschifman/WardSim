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
    "places": [{"kind": "bed"}],
    "equipment": [
        {
            "kind": "monitor",
            "name": "Monitor {n}",
            "faults": "param:monitor-faults",
            "repair": "param:monitor-repair",
            "maintenance_every": "param:monitor-service-every",
            "maintenance_takes": "param:monitor-service",
            "cleaned": "param:monitor-clean",
        }
    ],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "watch", "where": "bed", "with_what": ["monitor"], "how_long": "param:t"}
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


def ward(tmp_path: Path, faults_per_year: float = 365.0) -> dict[str, Any]:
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
                "places": {"bed": 4},
                "staff": {"r1": {"always": 1}},
                "equipment": {"monitor": 2},
            }
        ],
        [
            fixed("t", 60),
            rate("monitor-faults", faults_per_year),
            hours("monitor-repair", 2),
            hours("monitor-service-every", 30, "days"),
            hours("monitor-service", 4),
            hours("monitor-clean", 5, "minutes"),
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
    made = ward(tmp_path)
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
    made = ward(tmp_path, faults_per_year=0.0001)
    world, sink = made["world"], made["sink"]
    planned = world.roster(until=31 * DAY)["maintenance"]
    assert {m["equipment"] for m in planned} == {"u1/monitor-1", "u1/monitor-2"}
    first = min(planned, key=lambda m: m["at"])
    assert not notes(sink, "device_out")  # nothing has happened yet
    run(world, first["at"] + MIN)
    (went,) = [n for n in notes(sink, "device_out") if n["equipment"] == first["equipment"]]
    assert went["why"] == "maintenance" and went["seconds"] == 4 * HOUR


def test_a_devices_whole_history_can_be_read_from_the_log_by_its_id(tmp_path: Path) -> None:
    made = ward(tmp_path)
    world, sink = made["world"], made["sink"]
    for i in range(6):
        world.start_case("u1", "c", "patient", f"x{i}")
    run(world, 2 * DAY)
    device = "u1/monitor-1"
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
    made = ward(tmp_path, faults_per_year=0.0001)
    world = made["world"]
    world.start_case("u1", "c", "patient", "x")
    run(world, HOUR + 1)
    used = world.truth.require(Equipment, "u1/monitor-1")
    assert used.status == "cleaning"
    run(world, HOUR + 6 * MIN)
    assert world.truth.require(Equipment, "u1/monitor-1").status == "free"


def test_the_record_says_what_a_device_is_where_it_is_and_whether_it_is_usable(
    tmp_path: Path,
) -> None:
    made = ward(tmp_path, faults_per_year=0.0001)
    world, view = made["world"], made["view"]
    world.start_case("u1", "c", "patient", "x")
    run(world, 10 * MIN)
    device = view.get("Device", "u1-monitor-1")
    assert device is not None
    assert device["deviceName"] == [{"name": "Monitor 1", "type": "user-friendly-name"}]
    assert device["location"] == {"reference": "Location/u1-bed-1"}  # with the patient
    assert {"url": EXT_OWNING_UNIT, "valueReference": {"reference": "Location/u1"}} in device[
        "extension"
    ]
    world.apply_change({"change": "device_fault", "equipment": "u1/monitor-2", "hours": 3})
    run(world, 20 * MIN)
    broken = view.get("Device", "u1-monitor-2")
    assert broken is not None and broken["status"] == "inactive"
    run(world, 4 * HOUR)
    mended = view.get("Device", "u1-monitor-2")
    assert mended is not None and mended["status"] == "active"
