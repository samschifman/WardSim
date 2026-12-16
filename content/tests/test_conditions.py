# SPDX-License-Identifier: Apache-2.0
"""The hospital given part 2.5's conditions (M12): its packages fit, they extend the shipped ones
without changing them, and in two days every mechanism they turn on is at work in the log."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink
from wardsim_world.harness import RunLog, occurrences

from wardsim_content import ContentLibrary, PackageKind, check_run, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
START = datetime(2027, 3, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def two_days() -> RunLog:
    """Two days of the hospital with part 2.5's conditions on, run as M12's scenario count runs
    it (``docs/findings/scripts/m12_scenarios.py``), from test code of its own."""
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, "community-200-conditions"),
        library.package(PackageKind.POPULATION, "community-adults-conditions"),
        library.package(PackageKind.BEHAVIOUR, "conditions"),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(
        3, clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False), sink=sink
    )
    binds = {**packages[1].manifest.plugins.binds, **packages[2].manifest.plugins.binds}
    world = World(
        kernel,
        default_registry().resolve(binds),
        *packages,
        library.vocabularies(),
        calendar=RunClock(start_weekday=START.weekday(), start_ordinal=START.date().toordinal()),
        parameters=parameters,
    )
    Documenter(world, RecordView(), lambda s: START + timedelta(seconds=s)).write_static()
    world.build()
    world.clock.set_horizon(2 * 86400.0)
    kernel.run_to_end()
    return RunLog.from_sink(3, sink)


def test_the_conditions_manifest_fits_and_extends_the_shipped_packages() -> None:
    library = ContentLibrary(CONTENT)
    assert check_run(library, library.run_manifest("hospital-two-weeks-conditions")) == []
    for kind, new, old in (
        (PackageKind.HOSPITAL, "community-200-conditions", "community-200"),
        (PackageKind.POPULATION, "community-adults-conditions", "community-adults"),
        (PackageKind.BEHAVIOUR, "conditions", "shift-frictions"),
    ):
        assert library.package(kind, new).manifest.extends == old
    # The plain behaviour binds none of part 2.5's behaviours: it stays plain.
    assert library.package(PackageKind.BEHAVIOUR, "plain").manifest.plugins.binds == {}


#: What each mechanism part 2.5 turns on writes in the log when it is at work.
MECHANISMS = (
    "team_assigned",
    "taken_up",
    "team_travel",
    "team_cover",
    "observed",
    "due",
    "fact_true",
    "intended",
    "closed",
    "message_read",
    "sent",
)


def test_in_two_days_each_mechanism_is_at_work(two_days: RunLog) -> None:
    idle = [event for event in MECHANISMS if not occurrences([two_days], event).occurred]
    assert idle == []
