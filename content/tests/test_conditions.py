# SPDX-License-Identifier: Apache-2.0
"""The hospital given part 2.5's conditions (M12): its packages fit, they extend the shipped ones
without changing them, and in two days every mechanism they turn on is at work in the log."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from wardsim_world.harness import RunLog, occurrences

from wardsim_content import ContentLibrary, PackageKind, check_run

CONTENT = Path(__file__).resolve().parents[1]
SCRIPT = CONTENT.parent / "docs/full-hospital/findings/scripts/m12_scenarios.py"


@pytest.fixture(scope="module")
def two_days() -> RunLog:
    spec = importlib.util.spec_from_file_location("m12_scenarios", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    log: RunLog = module.run(3, 2.0)
    return log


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


@pytest.mark.parametrize(
    "event",
    [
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
    ],
)
def test_in_two_days_each_mechanism_is_at_work(two_days: RunLog, event: str) -> None:
    assert occurrences([two_days], event).occurred
