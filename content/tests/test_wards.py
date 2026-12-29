# SPDX-License-Identifier: Apache-2.0
"""Wards and bed management (H41): a shipped ward short of staff holds its free beds as not
staffed. The six-week tolerance bands that were here (occupancy, length of stay, the hour of
discharge, why a patient waits for a bed) are gone (Sam, 29 December 2026; decision 396 (2)): the
judge does that job against a standard."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink
from wardsim_world.entities import Staffing

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_world import Place, RunClock, World

#: The slow tier (`make test-slow`, nightly): five days of the whole hospital.
pytestmark = pytest.mark.slow

CONTENT = Path(__file__).resolve().parents[1]
DAY = 86400.0
START = datetime(2027, 3, 1, tzinfo=UTC)
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)


def hospital(seed: int = 27) -> tuple[World, ListSink]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, "community-200"),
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


def test_a_ward_short_of_staff_holds_beds_as_not_staffed() -> None:
    world, _ = hospital(seed=31)
    world.clock.set_horizon(5 * DAY)
    world.kernel.run_to_end()
    world.apply_change(
        {"change": "staff_absent", "unit": "medical-ward-1", "role": "ward-nurse", "count": 5}
    )
    staffing = world.truth.require(Staffing, "staffing/medical-ward-1/ward-nurse")
    assert (
        staffing.people <= 2 and staffing.over > 0
    )  # those left carry the patients, over the limit
    free = [p for p in world.truth.query(Place, unit="medical-ward-1") if p.status == "free"]
    assert free and not any(p.staffed for p in free)  # free beds nobody can take a patient into
