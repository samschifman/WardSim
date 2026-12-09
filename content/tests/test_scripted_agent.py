# SPDX-License-Identifier: Apache-2.0
"""The scripted-agent test: a simple client with no model exercises the whole loop (phase H26).

It reads the record, acts on it, waits on a timer and observes the event stream, through the
faces an agent uses, against the reference hospital, with the engine running on its own thread
and the clock held whenever the client is working.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_engine.scripted_client import ScriptedClient, Tally

from wardsim_kernel import EntryKind, RunBundle
from wardsim_record import MemoryBackend

CONTENT = Path(__file__).resolve().parents[1]
OPERATOR = {"id": "sam", "role": "operator"}


def waiting_for_a_bay(encounter: dict[str, Any]) -> bool:
    """Triaged, and still shown in the unit rather than in a bay."""
    places = [str(e["location"]["reference"]) for e in encounter.get("location", [])]
    return encounter.get("status") == "triaged" and not any("treatment-bay" in p for p in places)


@pytest.fixture(scope="module")
def day(tmp_path_factory: pytest.TempPathFactory) -> tuple[Tally, RunBundle, EngineHost]:
    runs = tmp_path_factory.mktemp("scripted") / "runs"
    host = EngineHost(runs_dir=runs, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=CONTENT)
    made = control.handle(
        "run_create",
        {"caller": OPERATOR, "manifest": "ed-two-weeks-human-limits", "seed": 7},
    )
    assert made["status"] == "ok", made
    assert host.clock is not None and host.bundle is not None
    host.clock.set_horizon(2 * 86400.0)  # two simulated days of the fortnight are enough here
    bundle_path = host.bundle.path
    client = ScriptedClient(
        host,
        control,
        role="emergency-nurse",
        place_kind="treatment-bay",
        is_waiting=waiting_for_a_bay,
        every_seconds=600.0,
    )
    client.start()
    control.handle("start", {"caller": OPERATOR})
    deadline = time.monotonic() + 300
    while (
        host.state.value != "COMPLETED" or host.bundle is not None
    ) and time.monotonic() < deadline:
        time.sleep(0.05)
    client.stop()
    assert host.state.value == "COMPLETED"
    return client.tally, RunBundle(bundle_path), host


def test_it_goes_round_the_loop_read_act_wait_observe(day: Any) -> None:
    tally, _, _ = day
    assert tally.failures == []
    assert tally.wakes >= 280  # every ten simulated minutes for two days
    assert tally.reads >= 3 * tally.wakes  # read
    assert tally.questions == tally.wakes  # act: a question each round
    assert tally.replies > 0.8 * tally.questions  # observe: the answers came back on the stream
    assert tally.placements_made > 0  # act: at least one patient was given a bay by the client
    assert tally.placements_made <= tally.placements_tried
    assert tally.events_seen > 1000


def test_the_clock_was_held_while_it_worked_and_the_run_still_finished(day: Any) -> None:
    _, bundle, _ = day
    clock = [e.payload["event"] for e in bundle.log() if e.kind is EntryKind.CLOCK]
    assert "hold" in " ".join(clock) or any("lease" in c or "work" in c for c in clock), set(clock)
    timers = [e for e in bundle.log() if e.kind is EntryKind.TIMER]
    assert len(timers) >= 280
    measures = bundle.measures["ed-1"]
    assert measures["arrivals"]["count"] > 150


def test_what_the_client_did_is_in_the_log_and_what_it_saw_was_only_observable(day: Any) -> None:
    _, bundle, _ = day
    requests = [e for e in bundle.log() if e.kind is EntryKind.AGENT_REQUEST]
    writes = [e for e in requests if e.payload["kind"] == "write"]
    reads = [e for e in requests if e.payload["kind"] == "read"]
    assert len(writes) >= 280 and len(reads) >= 3 * 280
    assert {e.actor for e in requests} == {"scripted-client"}
    assert all(e.visibility.value == "internal" for e in requests)  # other agents do not see it
    placed = [e for e in bundle.log() if e.payload.get("event") == "place_assigned"]
    assert any(e.payload["by"] == "scripted-client" for e in placed)
