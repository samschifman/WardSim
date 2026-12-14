# SPDX-License-Identifier: Apache-2.0
"""The reference hospital starts a run already busy (phase H19)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.cli import main_run
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_engine.snapshots import SnapshotStore, snapshot_hash

from wardsim_kernel import RunBundle
from wardsim_world import Case, Patient, Place

CONTENT = Path(__file__).resolve().parents[1]
OPERATOR = {"id": "sam", "role": "operator"}
DAY = 86400.0
WARM_UP = "community-200-warm-up"


@pytest.fixture(scope="module")
def made(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """The warm-up, then four weeks from its snapshot, run once for the tests below."""
    root = tmp_path_factory.mktemp("starting-full")
    runs, snapshots = root / "runs", root / "snapshots"
    arguments = ["warmup", WARM_UP, "--content-dir", str(CONTENT), "--runs-dir", str(runs)]
    assert main_run([*arguments, "--snapshots-dir", str(snapshots)]) == 0
    snapshot = SnapshotStore(snapshots).load(WARM_UP)
    host = EngineHost(runs_dir=runs)
    face = ControlFace(host, content_dir=CONTENT, snapshots_dir=snapshots)
    created = face.handle(
        "run_create", {"caller": OPERATOR, "manifest": "ed-four-weeks", "seed": 3}
    )
    assert created["status"] == "ok", created
    world = host.world
    assert world is not None and host.bundle is not None
    truth = world.truth
    at_start = {
        "now": world.clock.now,
        "held": sorted(p.id for p in truth.all(Place) if p.status == "held"),
        # A place held for a patient on their way to it is owned by the reservation (H41).
        "holders": {
            p.owner
            for p in truth.all(Place)
            if p.status == "held" and not (p.owner or "").startswith("reserved:")
        },
        "active": {c.id for c in truth.all(Case) if c.status == "active"},
        "in_building": {p.id for p in truth.all(Patient) if p.status != "departed"},
        # Places held for a patient's case, not a room being turned over or a bed cleaned.
        "patients_held": {
            c.subject
            for c in truth.all(Case)
            if c.status == "active"
            and c.subject_kind == "patient"
            and any(p.owner == c.id for p in truth.all(Place) if p.status == "held")
        },
        "measures": host.measures(),
    }
    bundle_path = host.bundle.path
    face.handle("start", {"caller": OPERATOR})
    deadline = time.monotonic() + 600
    while (
        host.state.value != "COMPLETED" or host.bundle is not None
    ) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert host.state.value == "COMPLETED"
    return {
        "snapshot": snapshot,
        "start": at_start,
        "bundle": RunBundle(bundle_path),
        "arguments": arguments,
        "root": root,
    }


def test_the_run_begins_in_a_hospital_that_is_already_in_use(made: dict[str, Any]) -> None:
    start = made["start"]
    assert start["now"] == 14 * DAY
    assert len(start["held"]) >= 3  # bays in use at midnight, before anything has happened
    # Occupancy, work in flight and who is in the building agree from the first minute.
    assert start["holders"] <= start["active"]
    assert start["patients_held"] <= start["in_building"]
    occupancy = start["measures"]["ed-1"]["spaces-in-use"]["in_use"]
    assert occupancy["max"] == len([p for p in start["held"] if "treatment-bay" in p])


def test_four_weeks_from_the_snapshot_complete_unattended(made: dict[str, Any]) -> None:
    bundle = made["bundle"]
    measures = bundle.measures["ed-1"]
    assert 28 * 95 < measures["arrivals"]["count"] < 28 * 125
    in_use = measures["spaces-in-use"]["in_use"]
    assert 5 < in_use["mean"] < 24  # averaged over the four weeks it ran, not over six
    began = bundle.provenance.started_from
    assert began is not None and began["snapshot"] == WARM_UP and began["differences"] == {}
    assert began["hash"] == snapshot_hash(made["snapshot"])
    assert began["madeFrom"]["seed"] == 20270215  # the warm-up's seed, stated in its manifest
    assert bundle.provenance.seed == 3  # this run's own


def test_deleting_the_snapshot_and_warming_up_again_reproduces_it(made: dict[str, Any]) -> None:
    again = made["root"] / "again"
    assert main_run([*made["arguments"], "--snapshots-dir", str(again)]) == 0
    assert snapshot_hash(SnapshotStore(again).load(WARM_UP)) == snapshot_hash(made["snapshot"])
