# SPDX-License-Identifier: Apache-2.0
"""Runs of the shipped content are byte-identical to before part 2.5 (rule 4 of
``DEVELOPMENT_PLAN_PART2_5.md`` §0): everything part 2.5 adds is off until content turns it on.

Each case runs the whole hospital for two simulated days with the documenter attached and hashes
every entry of the run log in order (what the record holds is not in the log; what the world does
because of it is), each number to ten significant figures so that the digest is the same on macOS
and Linux, whose maths libraries may round a sampled number's last bit differently. The digests
are those of ``93dbe0e``, before M1. A digest that moves means a phase changed what a shipped run
does: that is a failure until M12, which turns things on in new manifests beside the old ones and
leaves these as they are.

To take the digests again (only when a change to a shipped run is intended and explained in
``PROGRESS.md``): ``WARDSIM_REBASE_DIGESTS=1 uv run pytest content/tests/test_runs_unchanged.py``.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
DIGESTS = Path(__file__).with_name("runs_unchanged.json")
START = datetime(2027, 3, 1, tzinfo=UTC)
DAYS = 2
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)

CASES = [
    ("community-200", "plain"),
    ("community-200", "human-limits"),
    ("community-200", "shift-frictions"),
    ("community-200", "stale-record"),
    # wrong-record and gappy-record were cases too: their runs' logs had human-limits' digest
    # exactly (what the record holds is not in the log), so they pinned nothing more.
    ("community-200", "local-practice"),
    ("community-200-fast-track", "plain"),
    # Part 5's clinical demonstration (0.10.1, WardLab's request): its digest is 0.10.0's, so a
    # release that changes what a seed of it does in its first two days fails here. A change that
    # takes longer to show does not: decision 491's, to who is sent home, left it as it was.
    ("community-200-clinical", "clinical", "community-adults-clinical-demonstration"),
]
# Scenario 5's two set-ups (0.13.1): their digests are 0.13.0's. In the slow tier, over ten seconds.
SLOW = [
    ("community-200-beds", "clinical-beds", "community-adults-beds"),
    ("community-200-beds", "clinical-beds", "community-adults-beds-demonstration"),
]


def digest(
    hospital: str, behaviour: str, population: str = "community-adults", seed: int = 27
) -> tuple[str, int]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, hospital),
        library.package(PackageKind.POPULATION, population),
        library.package(PackageKind.BEHAVIOUR, behaviour),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(seed, clock_settings=NO_AGENTS, sink=sink)
    binds = {**packages[1].manifest.plugins.binds, **packages[2].manifest.plugins.binds}
    world = World(
        kernel,
        default_registry().resolve(dict(binds)),
        *packages,
        library.vocabularies(),
        calendar=RunClock(start_weekday=START.weekday(), start_ordinal=START.date().toordinal()),
        parameters=parameters,
    )
    documenter = Documenter(world, RecordView(), lambda s: START + timedelta(seconds=s))
    documenter.write_static()
    world.build()
    world.clock.set_horizon(DAYS * 86400.0)
    world.kernel.run_to_end()
    h = hashlib.sha256()
    for entry in sink.entries:
        h.update(_number(entry.sim_time).encode())
        h.update(str(entry.kind).encode())
        h.update(json.dumps(_steady(entry.payload), sort_keys=True).encode())
    return h.hexdigest(), len(sink.entries)


def _number(value: float) -> str:
    """A number to ten significant figures. macOS and Linux may round the last bit of a sampled
    number differently (their maths libraries differ), which changes nothing the run does; a
    real change to a run moves far more than the last bit."""
    return format(value, ".10g")


def _steady(value: Any) -> Any:
    if isinstance(value, float):
        return _number(value)
    if isinstance(value, dict):
        return {k: _steady(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_steady(v) for v in value]
    return value


@pytest.mark.parametrize(
    "case",
    [*CASES, *(pytest.param(c, marks=pytest.mark.slow) for c in SLOW)],
    ids=["/".join(c) for c in [*CASES, *SLOW]],
)
def test_a_shipped_run_is_byte_identical_to_before_part_2_5(case: tuple[str, ...]) -> None:
    key = "/".join(case)
    found, count = digest(*case)
    if os.environ.get("WARDSIM_REBASE_DIGESTS"):
        known = json.loads(DIGESTS.read_text()) if DIGESTS.exists() else {}
        known[key] = {"sha256": found, "entries": count}
        DIGESTS.write_text(json.dumps(known, indent=2, sort_keys=True) + "\n")
        return
    expected = json.loads(DIGESTS.read_text())[key]
    assert (found, count) == (expected["sha256"], expected["entries"])
