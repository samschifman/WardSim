# SPDX-License-Identifier: Apache-2.0
"""Imaging, the laboratory and transport (H42): a result is late for a reason, and a patient
between units is being moved by someone."""

from __future__ import annotations

import statistics
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import History, Kernel
from wardsim_plugins import default_registry
from wardsim_world import Request, RunClock, World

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


def test_no_patient_is_in_transit_without_a_porter(ten_days: dict[str, Any]) -> None:
    transits = [e.payload for e in ten_days["sink"].entries if e.payload.get("event") == "transit"]
    assert len(transits) > 100
    assert all(t["by"] and "/porter/" in t["by"] for t in transits)


def test_turnarounds_are_recorded_beside_the_registers_figures(ten_days: dict[str, Any]) -> None:
    """Not fitted to them: the register's figures come from busier departments. What the run
    produces is reported in PROGRESS beside lab_turnaround_by_test and imaging_turnaround_ct_ed."""
    by: dict[str, list[float]] = {}
    for request in History(ten_days["sink"].entries).all(Request):
        if request.closed is not None and request.opened > 2 * DAY:
            by.setdefault(request.service, []).append((request.closed - request.opened) / 60)
    # Within the register's own ranges (C8): lab_turnaround_by_test gives 15-60 minutes by test
    # from receipt; imaging_turnaround_ct_ed an IQR of 57-182 minutes from order. A run outside
    # them fails here, and is reported, not tuned.
    assert 15 <= statistics.median(by["laboratory-test"]) <= 60
    assert 57 <= statistics.median(by["imaging-ct"]) <= 182


def test_with_the_scanners_out_of_service_ct_requests_wait_and_the_log_says_why() -> None:
    from wardsim_world import Patient

    world, sink = hospital(seed=29)
    down = 2 * DAY + 9 * HOUR  # a busy morning
    world.schedule_disruption(
        down,
        [
            {"change": "device_fault", "equipment": f"imaging-1/ct-scanner-{n}", "hours": 8}
            for n in (1, 2)
        ],
        name="Both CT scanners down",
    )
    asked: list[str] = []
    seen: dict[str, set[str]] = {}

    def ask(_payload: dict[str, Any]) -> None:
        # Three CTs asked for while both are down, for patients in the department.
        here = [p for p in world.truth.all(Patient) if p.unit == "ed-1"]
        for patient in here[:3]:
            asked.append(
                world.request_service("imaging-ct", "patient", patient.id, from_unit="ed-1")
            )

    def look(_payload: dict[str, Any]) -> None:
        seen["waiting"] = {r.id for r in world.truth.query(Request, status="answered")}

    world.clock.register_handler("test.ask", ask)
    world.clock.register_handler("test.look", look)
    world.clock.schedule_event(down + 60, "test.ask", {})
    world.clock.schedule_event(down + 8 * HOUR - 60, "test.look", {})
    world.clock.set_horizon(down + 14 * HOUR)
    world.kernel.run_to_end()
    assert len(asked) == 3 and set(asked) <= seen["waiting"]  # waited while both were down
    why = Counter(
        e.payload["why"]
        for e in sink.entries
        if e.payload.get("event") == "waiting_for"
        and e.payload.get("kind") == "ct-scanner"
        and e.sim_time >= down
    )
    assert why["device_out_of_service"] >= 1
    done = {r.id: r.status for r in History(sink.entries).all(Request) if r.id in asked}
    assert set(done.values()) == {"done"}  # back in service, the queue clears


def test_the_simpler_hospital_with_stand_ins_still_runs() -> None:
    world, sink = hospital("community-200-stand-ins")
    world.clock.set_horizon(2 * DAY)
    world.kernel.run_to_end()
    answered = Counter(
        (e.payload["after"]["service"], e.payload["after"]["answered_by"])
        for e in sink.entries
        if e.payload.get("entityKind") == "request"
        and (e.payload.get("after") or {}).get("status") == "done"
    )
    assert answered[("laboratory-test", "stand-in")] > 20
    assert answered[("imaging-ct", "stand-in")] > 5
