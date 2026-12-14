# SPDX-License-Identifier: Apache-2.0
"""The emergency department with a record that lags the world (phase H24)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_content.schema import Override, Value
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink
from wardsim_plugins.defaults import HumanLimits, WrittenLate

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import EntryKind, Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Place, RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
START = datetime(2027, 3, 1, tzinfo=UTC)
HOUR, DAY = 3600.0, 86400.0
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)


def department(overrides: dict[str, Override] | None = None) -> tuple[World, Documenter, ListSink]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(H, "community-200"),
        library.package(P, "community-adults"),
        library.package(B, "stale-record"),
    )
    parameters, _ = resolve_parameters(packages, overrides)
    sink = ListSink()
    kernel = Kernel(5, clock_settings=NO_AGENTS, sink=sink)
    plugins = default_registry().resolve(dict(packages[2].manifest.plugins.binds))
    vocabularies = library.vocabularies()
    calendar = RunClock()
    world = World(
        kernel, plugins, *packages, vocabularies, calendar=calendar, parameters=parameters
    )
    documenter = Documenter(world, RecordView(), lambda s: START + timedelta(seconds=s))
    documenter.write_static()
    world.build()
    return world, documenter, sink


def run_to(world: World, until: float) -> None:
    world.clock.set_horizon(until)
    world.kernel.run_to_end()


def test_the_package_extends_human_limits_and_adds_only_the_late_record() -> None:
    library = ContentLibrary(CONTENT)
    package = library.package(B, "stale-record")
    assert package.manifest.extends == "human-limits"
    assert package.manifest.plugins.binds == {
        "staff_rules": "human_limits",
        "response": "variable",
        "documentation": "written_late",
    }
    own = set(package.parameters) - set(library.package(B, "human-limits").parameters)
    assert own == {"record-lag-share", "record-lag"}
    world, _, _ = department()
    assert isinstance(world.plugins.documentation, WrittenLate)
    assert isinstance(world.plugins.staff_rules, HumanLimits)


@pytest.fixture(scope="module")
def busy_noon() -> tuple[World, Documenter, ListSink]:
    """The late morning of the second day, at a moment when a bay's entry is behind."""
    made = department()
    world, documenter, _ = made
    for step in range(200):
        run_to(world, DAY + 10 * HOUR + step * 300.0)
        if any(d["entityKind"] == "place" for d in documenter.divergence()):
            return made
    raise AssertionError("no bay's entry fell behind in sixteen hours")


def test_at_a_busy_moment_the_board_and_the_bays_disagree(busy_noon: Any) -> None:
    world, documenter, _ = busy_noon
    differences = documenter.divergence()
    bays = [d for d in differences if d["entityKind"] == "place"]
    assert bays and documenter.pending > 0
    for difference in bays:
        place = world.truth.require(Place, difference["entity"])
        shown = documenter.says(place.id)
        assert shown is not None and shown["status"] != place.status  # occupied, or not
    # Patients too: someone who has left may still be shown as here.
    assert {d["entityKind"] for d in differences} <= {"place", "patient", "person"}


def test_what_agents_can_observe_gives_no_sign_of_it(busy_noon: Any) -> None:
    _, _, sink = busy_noon
    assert all(e.visibility.value == "internal" for e in sink.entries if e.kind is EntryKind.TRUTH)
    # Someone passed over a room the record still showed dirty (H43): said, but only internally.
    passed = [e for e in sink.entries if e.payload.get("event") == "passed_over_on_record"]
    assert all(e.visibility.value == "internal" for e in passed)


def test_with_the_share_set_to_zero_the_record_is_always_true() -> None:
    zero = Override(value=Value(dist="fixed", value=0.0, unit="share"))
    world, documenter, _ = department({"record-lag-share": zero})
    for hour in (6, 12, 18, 24, 30, 36):
        run_to(world, hour * HOUR)
        assert documenter.divergence() == [] and documenter.pending == 0, hour
