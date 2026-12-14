# SPDX-License-Identifier: Apache-2.0
"""The operating suite and the outpatient clinic (H43): units that run to a booking. Lists are
filled a day ahead; patients come early, late or not at all; cases start late and run over."""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import History, Kernel
from wardsim_plugins import default_registry
from wardsim_record import base
from wardsim_world import Booking, Case, Place, RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
DAY, HOUR = 86400.0, 3600.0
START = datetime(2027, 3, 1, tzinfo=UTC)
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)


def hospital(name: str = "community-200", seed: int = 27) -> tuple[World, ListSink]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, name),
        library.package(PackageKind.POPULATION, "community-adults"),
        library.package(PackageKind.BEHAVIOUR, "plain"),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(seed, clock_settings=NO_AGENTS, sink=sink)
    world = World(
        kernel,
        default_registry().resolve(),
        *packages,
        library.vocabularies(),
        calendar=RunClock(start_weekday=START.weekday(), start_ordinal=START.date().toordinal()),
        parameters=parameters,
    )
    world.build()
    return world, sink


@pytest.fixture(scope="module")
def ten_days() -> dict[str, Any]:
    world, sink = hospital()
    world.clock.set_horizon(10 * DAY)
    world.kernel.run_to_end()
    return {"world": world, "sink": sink}


WEEKS = 2


@pytest.fixture(scope="module")
def run() -> tuple[World, ListSink, dict[float, int]]:
    world, sink = hospital(seed=7)
    seats: dict[float, int] = {}

    def look(payload: dict[str, Any]) -> None:
        seats[float(payload["at"])] = sum(
            1
            for p in world.truth.query(Place, unit="clinic-1")
            if p.place_kind == "waiting-seat" and p.status != "free"
        )

    world.clock.register_handler("test.seats", look)
    for hour in range(6, 23):  # the second Monday, hour by hour
        at = 7 * DAY + hour * HOUR
        world.clock.schedule_event(at, "test.seats", {"at": hour})
    world.clock.set_horizon(WEEKS * 7 * DAY)
    world.kernel.run_to_end()
    return world, sink, seats


def _theatre_days(world: World, sink: ListSink) -> dict[int, list[tuple[float, float, float]]]:
    """Per day: (booked start, into the room, out of it) for each operation."""
    history = History(sink.entries)
    bookings = {b.id: b for b in history.all(Booking)}
    points: dict[str, dict[str, float]] = defaultdict(dict)
    for e in sink.entries:
        if e.payload.get("event") == "point":
            points[str(e.payload.get("case"))][str(e.payload.get("point"))] = e.sim_time
    days: dict[int, list[tuple[float, float, float]]] = defaultdict(list)
    for case in history.all(Case):
        times = points[case.id]
        if case.unit == "theatres-1" and case.booking and "out-of-theatre" in times:
            start = bookings[case.booking].start
            days[int(start // DAY)].append((start, times["in-theatre"], times["out-of-theatre"]))
    return days


def test_a_weeks_list_runs_with_late_starts_and_overruns(
    run: tuple[World, ListSink, dict[float, int]],
) -> None:
    world, sink, _ = run
    days = _theatre_days(world, sink)
    assert len(days) == 2 * 5  # weekdays only
    first = [
        (into - start) / 60
        for cases in days.values()
        for start, into, _ in cases
        if world.calendar.second_of_day(start) < 7.75 * HOUR
    ]
    assert len(first) >= 30
    on_time = sum(m <= 5 for m in first) / len(first)
    # late_start_minutes (R1): half at or before the slot and half late by an exponential of mean
    # 9.8 minutes: 70% within 5 minutes, mean +4.9 (C8: narrowed from 0.35-0.8 and 0-20).
    assert 0.6 <= on_time <= 0.8
    assert 2.5 <= statistics.mean(first) <= 8
    assert max(first) > 15  # some start well late
    # The latest room runs past the end of the session on some days (59% in the row).
    over = [
        max(world.calendar.second_of_day(out) for *_, out in cases) > 15.5 * HOUR
        for cases in days.values()
    ]
    assert any(over)


def test_a_cancelled_case_frees_its_slot(run: tuple[World, ListSink, dict[float, int]]) -> None:
    world, sink, _ = run
    bookings = History(sink.entries).all(Booking)
    cancelled = [b for b in bookings if b.service == "elective-surgery" and b.status == "cancelled"]
    assert cancelled  # 3% of about 120 cases
    cases = History(sink.entries).all(Case)
    for booking in cancelled:
        assert booking.case is None
        assert not any(c.booking == booking.id for c in cases)
    said = [e for e in sink.entries if e.payload.get("event") == "booking_cancelled"]
    assert {e.payload["booking"] for e in said} >= {b.id for b in cancelled}


def test_patients_who_do_not_come_are_marked_and_those_who_come_late_are_seen(
    run: tuple[World, ListSink, dict[float, int]],
) -> None:
    _, sink, _ = run
    clinic = [b for b in History(sink.entries).all(Booking) if b.service == "outpatient-visit"]
    missed = sum(b.status == "not_attended" for b in clinic) / len(clinic)
    assert 0.03 < missed < 0.12  # no_show_rate 7%
    late = {
        e.payload["booking"] for e in sink.entries if e.payload.get("event") == "booking_awaited"
    }
    assert late and all(b.status == "started" for b in clinic if b.id in late)


def test_the_outpatient_waiting_room_fills_and_empties_with_the_session(
    run: tuple[World, ListSink, dict[float, int]],
) -> None:
    *_, seats = run
    assert seats[6] == 0 and seats[22] == 0  # before and after
    assert max(seats[h] for h in range(8, 17)) > 0  # in session
    assert seats[12] <= max(seats[10], seats[15])  # thins over lunch


def test_a_booking_is_written_as_an_appointment() -> None:
    data = {
        "id": "booking/p/1",
        "unit": "theatres-1",
        "service": "elective-surgery",
        "subject": "p",
        "start": 3600.0,
        "duration": 1800.0,
        "status": "booked",
    }
    (booked,) = base.entity("booking", data, {})
    assert booked["resourceType"] == "Appointment" and booked["status"] == "booked"
    assert len(booked["participant"]) == 1  # the patient is not in the record yet
    (arrived,) = base.entity("booking", data | {"status": "started"}, {})
    assert arrived["status"] == "arrived"
    assert arrived["participant"][1]["actor"]["reference"].startswith("Patient/")
    for status, said in (("not_attended", "noshow"), ("cancelled", "cancelled")):
        assert base.entity("booking", data | {"status": status}, {})[0]["status"] == said
