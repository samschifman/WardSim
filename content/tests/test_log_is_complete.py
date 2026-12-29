# SPDX-License-Identifier: Apache-2.0
"""The log is complete enough to build an index from (H37): proved before the hospital is built on
it. At fifty random moments of three days of the reference hospital, the truth and the record
rebuilt from the log alone equal what the engine held at that moment.

Three days, not the two weeks this once ran: every kind of entry the two weeks wrote (its kind,
the entity's kind, the change, the event and the status it left) is written on the first day, so
the other eleven days rebuilt nothing new."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.history import rough_state_at
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import History, Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, MemoryBackend, RecordView, RecordWriter
from wardsim_world import Patient, RunClock, World

CONTENT = Path(__file__).resolve().parents[1]

#: The slow tier: three days of the reference hospital, rebuilt at fifty moments (`make test-slow`,
#: nightly). Moved here from the engine's tests, which name no real content.
pytestmark = pytest.mark.slow
START = datetime(2027, 3, 1, tzinfo=UTC)
DAY = 86400.0
DAYS = 3


@pytest.fixture(scope="module")
def three_days() -> dict[str, Any]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, "community-200"),
        library.package(PackageKind.POPULATION, "community-adults"),
        library.package(PackageKind.BEHAVIOUR, "stale-record"),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(
        13, clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False), sink=sink
    )
    world = World(
        kernel,
        default_registry().resolve(dict(packages[2].manifest.plugins.binds)),
        *packages,
        library.vocabularies(),
        calendar=RunClock(),
        parameters=parameters,
    )
    view = RecordView()
    Documenter(world, view, lambda s: START + timedelta(seconds=s)).write_static()
    writer = RecordWriter(view, MemoryBackend(), kernel.recorder)
    kernel.clock.add_settle_hook(writer.flush)
    world.build()
    writer.flush(0.0)
    moments = sorted(random.Random(37).uniform(0.0, DAYS * DAY) for _ in range(50))
    taken: list[dict[str, Any]] = []

    def capture(sim_time: float) -> bool:
        # After the record writer's hook: the instant is settled and its record is in the log.
        while moments and sim_time >= moments[0]:
            moments.pop(0)
            taken.append(
                {
                    "seq": kernel.recorder.last_seq,
                    "truth": world.truth.dump()["entities"],
                    "record": {(r["resourceType"], r["id"]): r for r in view.all()},
                }
            )
        return False

    kernel.clock.add_settle_hook(capture)
    world.clock.set_horizon(DAYS * DAY)
    kernel.run_to_end()
    return {"sink": sink, "taken": taken}


def test_at_fifty_moments_the_log_alone_rebuilds_the_truth_and_the_record(
    three_days: dict[str, Any],
) -> None:
    entries = [e.to_dict() for e in three_days["sink"].entries]
    assert len(three_days["taken"]) >= 45
    for moment in three_days["taken"]:
        truth, record = rough_state_at(entries, moment["seq"])
        held = {kind: {e["id"]: e for e in rows} for kind, rows in moment["truth"].items()}
        assert {k: v for k, v in truth.items() if v} == held
        assert record == moment["record"]


def test_from_the_log_alone_one_patient_s_whole_story_can_be_told(
    three_days: dict[str, Any],
) -> None:
    """Every place, person, device, request and conversation a patient was part of, by reading
    what each entry says it involves — nothing else."""
    entries = three_days["sink"].entries
    everyone = History(entries)
    patient = next(
        p
        for p in everyone.all(Patient)
        if p.status == "departed" and p.needs.get("needs-lab") == "yes"
    )
    mine = [e for e in entries if (e.payload.get("involves") or {}).get("subject") == patient.id]
    places = {p for e in mine for p in e.payload["involves"].get("places", [])}
    people = {p for e in mine for p in e.payload["involves"].get("people", [])}
    requests = {e.payload["entityId"] for e in mine if e.payload.get("entityKind") == "request"}
    assert any("treatment-bay" in p for p in places) and any("triage-room" in p for p in places)
    assert any("emergency-nurse" in p for p in people) and any("physician" in p for p in people)
    assert requests  # the tests they were sent for
    assert {e.payload.get("entityKind") for e in mine} >= {"patient", "case", "step", "request"}
