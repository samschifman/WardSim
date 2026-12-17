# SPDX-License-Identifier: Apache-2.0
"""A record that is wrong, has gaps, or follows local habit — only where the truth can check it
(H38)."""

from __future__ import annotations

import functools
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_plugins.defaults import ImperfectRecord

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
START = datetime(2027, 3, 1, tzinfo=UTC)
HOUR, DAY = 3600.0, 86400.0
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)
KIND = {"wrong-record": "wrong", "gappy-record": "gap", "local-practice": "local-practice"}


@functools.cache
def department(behaviour: str) -> dict[str, Any]:
    """Two days of the department under one behaviour, run once per behaviour and read only."""
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, "community-200"),
        library.package(PackageKind.POPULATION, "community-adults"),
        library.package(PackageKind.BEHAVIOUR, behaviour),
    )
    parameters, _ = resolve_parameters(packages)
    kernel = Kernel(9, clock_settings=NO_AGENTS)
    world = World(
        kernel,
        default_registry().resolve(dict(packages[2].manifest.plugins.binds)),
        *packages,
        library.vocabularies(),
        calendar=RunClock(),
        parameters=parameters,
    )
    view = RecordView()
    documenter = Documenter(world, view, lambda s: START + timedelta(seconds=s))
    documenter.write_static()
    world.build()
    seen: list[dict[str, Any]] = []
    # Look every quarter of an hour, just before each hour's rounds among them: a gap or a wrong
    # entry lasts only until the next write about the same thing.
    world.clock.register_handler("test.look", lambda _p: seen.extend(documenter.divergence()))
    for quarter in range(1, 4 * 48):
        world.clock.schedule_event(quarter * HOUR / 4 - 1, "test.look", {})
    world.clock.set_horizon(48 * HOUR)
    kernel.run_to_end()
    return {"world": world, "view": view, "seen": seen}


@pytest.mark.parametrize("behaviour", sorted(KIND))
def test_each_behaviour_makes_differences_of_its_kind_and_no_other(behaviour: str) -> None:
    run = department(behaviour)
    assert isinstance(run["world"].plugins.documentation, ImperfectRecord)
    kinds = {d["kind"] for d in run["seen"]}
    assert kinds == {KIND[behaviour]}, kinds
    # Only what the truth can check is ever wrong: places, staff, patients' presence.
    assert {d["entityKind"] for d in run["seen"]} <= {"place", "person", "patient", "equipment"}


# Under "plain" the same is test_identity.py's
# test_every_registered_patient_has_a_name_a_birth_date_a_sex_and_a_record_number.
@pytest.mark.parametrize("behaviour", sorted(KIND))
def test_under_every_behaviour_every_patient_on_record_says_fully_who_they_are(
    behaviour: str,
) -> None:
    view: RecordView = department(behaviour)["view"]
    patients = [r for (k, _), r in view._resources.items() if k == "Patient"]
    assert patients
    for patient in patients:
        assert patient["name"][0]["family"] and patient["birthDate"] and patient["gender"]
        assert patient["identifier"][0]["value"]


def test_with_no_fault_the_record_equals_the_truth_wherever_the_truth_is_documented() -> None:
    assert department("plain")["seen"] == []
