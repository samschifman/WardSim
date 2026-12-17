# SPDX-License-Identifier: Apache-2.0
"""The emergency department with staff who have human limits (phase H23)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.testing import ListSink
from wardsim_plugins.defaults import HumanLimits
from wardsim_world.testing import make_world

from wardsim_content import ContentLibrary, PackageKind
from wardsim_plugins import default_registry
from wardsim_world import StepState, World

CONTENT = Path(__file__).resolve().parents[1]
DAY = 86400.0
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR


def week(behaviour: str) -> tuple[World, dict[str, Any]]:
    library = ContentLibrary(CONTENT)
    binds = dict(library.package(B, behaviour).manifest.plugins.binds)
    sink = ListSink()
    world = make_world(
        CONTENT,
        "community-200",
        "community-adults",
        behaviour,
        seed=7,
        sink=sink,
        plugins=default_registry().resolve(binds),
    )
    world.clock.set_horizon(7 * DAY)
    world.kernel.run_to_end()
    return world, world.measures([e.to_dict() for e in sink.entries])["ed-1"]


@pytest.fixture(scope="module")
def plain() -> tuple[World, dict[str, Any]]:
    return week("plain")


@pytest.fixture(scope="module")
def human() -> tuple[World, dict[str, Any]]:
    return week("human-limits")


def ready_to_start(world: World, name: str) -> list[float]:
    return [
        s.started - s.ready_since
        for s in world.truth.all(StepState)
        if s.name == name and s.started is not None and s.ready_since is not None
    ]


def test_the_package_binds_the_second_staff_rules(human: Any) -> None:
    assert isinstance(human[0].plugins.staff_rules, HumanLimits)


def test_the_measured_waits_rise_and_by_a_plausible_amount(plain: Any, human: Any) -> None:
    def minutes(measures: dict[str, Any], name: str) -> float:
        return float(measures[name]["seconds"]["median"]) / 60.0

    for name in ("arrival-to-triage", "arrival-to-first-seen", "arrival-to-departure-discharged"):
        assert minutes(human[1], name) > minutes(plain[1], name), name
    # A ten-minute look and a few interruptions an hour add minutes to each hand-off, not hours.
    gained = minutes(human[1], "arrival-to-departure-discharged") - minutes(
        plain[1], "arrival-to-departure-discharged"
    )
    assert 5.0 < gained < 120.0, gained
