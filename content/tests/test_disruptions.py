# SPDX-License-Identifier: Apache-2.0
"""The disruptions library (H44): things that go wrong, scripted, named and described."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_content.offsets import resolve_offset
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import EntryKind, Kernel
from wardsim_plugins import default_registry
from wardsim_world import RunClock, World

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


LIBRARY = (
    "sick-call",
    "surge",
    "scanner-fault",
    "planned-maintenance",
    "staff-moved",
    "ward-closed",
)
KNOWN = {
    "scale_source", "set_state", "staff_absent", "staff_return", "move_staff", "device_fault",
    "device_maintenance", "remove_equipment", "close_unit", "open_unit",
}  # fmt: skip


def lay(world: World, name: str) -> None:
    script = ContentLibrary(CONTENT).disruption(name)
    for event in script.events:
        world.schedule_disruption(
            resolve_offset(event.at, START, script.parameters),
            [dict(c) for c in event.changes],
            name=event.name or script.disruption,
            description=event.description or script.description,
        )


def test_every_script_in_the_library_is_named_described_and_uses_known_changes() -> None:
    library = ContentLibrary(CONTENT)
    found = sorted(p.stem for p in (CONTENT / "disruptions").glob("*.yaml"))
    assert found == sorted(LIBRARY)
    for name in LIBRARY:
        script = library.disruption(name)
        assert script.disruption == name and script.description
        for event in script.events:
            assert event.name and event.description
            assert {c["change"] for c in event.changes} <= KNOWN


@pytest.fixture(scope="module")
def disrupted() -> tuple[World, ListSink]:
    world, sink = hospital(seed=44)
    for name in LIBRARY:
        lay(world, name)
    world.clock.set_horizon(9 * DAY)
    world.kernel.run_to_end()
    return world, sink


def test_each_disruption_happens_and_the_log_names_it(disrupted: tuple[World, ListSink]) -> None:
    _, sink = disrupted
    named = Counter(e.payload.get("name") for e in sink.entries if e.kind is EntryKind.DISRUPTION)
    for title in (
        "Two nurses off sick", "Nurses back", "Surge begins", "Surge ends", "CT scanner fails",
        "X-ray maintenance", "Nurses moved", "Ward closed",
    ):  # fmt: skip
        assert named[title] == 1, (title, named)


def test_a_closed_ward_takes_nobody_new_and_opens_again(disrupted: tuple[World, ListSink]) -> None:
    _, sink = disrupted
    closed, opened = 5 * DAY + 8 * HOUR, 8 * DAY + 8 * HOUR
    admitted = [
        e.sim_time
        for e in sink.entries
        if e.payload.get("event") == "point"
        and e.payload.get("point") == "admitted-to-ward"
        and e.payload.get("unit") == "medical-ward-3"
    ]
    # Anyone whose bed was already held before it closed may still arrive in the first hours.
    assert not [t for t in admitted if closed + 4 * HOUR < t < opened]
    assert [t for t in admitted if t < closed] and [t for t in admitted if t > opened]
    assert any(e.payload.get("event") == "unit_opened" for e in sink.entries)
