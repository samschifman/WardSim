# SPDX-License-Identifier: Apache-2.0
"""Replay: a run with live agents is run again exactly, with no agents attached (phase H17)."""

from __future__ import annotations

import queue
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.cli import main as cli
from wardsim_engine.control import ControlFace
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost
from wardsim_engine.replay import replay, world_log

from wardsim_kernel import BundleError, EntryKind, RunBundle
from wardsim_record import base

OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}
FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)
THINKING = 0.15  # seconds of real time the scripted agent "thinks" for, each time it wakes


def run_with_a_scripted_agent(tmp: Path) -> tuple[Path, Path, float]:
    """A day at the fixture hospital with a simple non-model agent that wakes on a timer four
    times, thinks slowly, messages a person and asks for a room to be cleaned."""
    content = tmp / "content"
    shutil.copytree(FIXTURES, content)
    manifest = content / "runs" / "fixture.yaml"
    manifest.write_text(
        manifest.read_text()
        .replace("length: 7d", "length: 1d")
        .replace("disruptions: [fixture-rush]", "")
    )
    host = EngineHost(runs_dir=tmp / "runs")
    control = ControlFace(host, content_dir=content)
    gateway = GatewayFace(host)
    woken: queue.Queue[tuple[str, float]] = queue.Queue()
    done = threading.Event()

    def on_timer(topic: str, requester: str, sim_seconds: float, _when: datetime) -> None:
        # On the engine thread: hold the clock at once, then hand over to the agent's own thread.
        host.start_work(f"thinking-{topic}", 60)
        woken.put((topic, sim_seconds))

    host.add_timer_sink(on_timer)

    def agent() -> None:
        version = 0
        while not done.is_set():
            try:
                topic, at = woken.get(timeout=0.05)
            except queue.Empty:
                continue
            time.sleep(THINKING)  # a slow agent
            version += 1
            message = {
                "resourceType": "Communication",
                "id": f"msg-{topic}",
                "status": "completed",
                "meta": {"versionId": "1"},
                "recipient": [{"reference": "Practitioner/back-1-mover-day-1"}],
                "payload": [{"contentString": f"woken at {int(at)}"}],
            }
            ask = {
                "resourceType": "Task",
                "id": f"clean-{topic}",
                "status": "requested",
                "intent": "order",
                "meta": {"versionId": "1"},
                "code": {"coding": [{"system": base.CS_SERVICE, "code": "svc-haul"}]},
                "focus": {"reference": "Location/back-1-room-2"},
            }
            for resource in (message, ask):
                about = {
                    "requestId": f"{topic}-{resource['resourceType']}",
                    "method": "PUT",
                    "path": f"/{resource['resourceType']}/{resource['id']}",
                    "caller": AGENT,
                }
                assert gateway.handle("started", about)["status"] == "ok"
                change = {
                    "type": resource["resourceType"],
                    "id": resource["id"],
                    "version": 1,
                    "before": None,
                    "after": resource,
                }
                assert gateway.handle("changed", {**about, "changes": [change]})["status"] == "ok"
                gateway.handle("finished", about)
            if topic == "wake-2":
                control.handle(
                    "timer_set", {"caller": AGENT, "at": at + 5 * 3600, "topic": "wake-late"}
                )
            host.finish_work(f"thinking-{topic}")

    created = control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})
    assert created["status"] == "ok", created
    bundle = host.bundle.path  # type: ignore[union-attr]
    for i, hour in enumerate((2, 9, 13, 16)):
        control.handle("timer_set", {"caller": AGENT, "at": hour * 3600, "topic": f"wake-{i}"})
    worker = threading.Thread(target=agent, daemon=True)
    worker.start()
    started = time.monotonic()
    control.handle("start", {"caller": OPERATOR})
    deadline = time.monotonic() + 120
    while (
        host.state.value != "COMPLETED" or host.bundle is not None
    ) and time.monotonic() < deadline:
        time.sleep(0.02)
    elapsed = time.monotonic() - started
    done.set()
    worker.join(timeout=2)
    assert host.state.value == "COMPLETED"
    return bundle, content, elapsed


@pytest.fixture(scope="module")
def original(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path, float, Path]:
    tmp = tmp_path_factory.mktemp("replay")
    bundle, content, elapsed = run_with_a_scripted_agent(tmp)
    return bundle, content, elapsed, tmp


def test_the_original_run_really_had_an_agent_acting_on_it(original: Any) -> None:
    bundle, _, _, _ = original
    entries = list(RunBundle(bundle).log())
    writes = [
        e for e in entries if e.kind is EntryKind.AGENT_REQUEST and e.payload["kind"] == "write"
    ]
    assert len(writes) == 10 and {e.actor for e in writes} == {
        "agent-7"
    }  # five wakes, two writes each
    assert len({e.sim_time for e in writes}) == 5  # at five different simulated times
    timers = [e for e in entries if e.kind is EntryKind.TIMER]
    assert [e.payload["topic"] for e in timers] == [
        "wake-0",
        "wake-1",
        "wake-2",
        "wake-3",
        "wake-late",
    ]
    holds = [
        e
        for e in entries
        if e.kind is EntryKind.CLOCK and e.payload.get("event") == "lease_started"
    ]
    assert len(holds) >= 5  # the clock held while the agent thought


def test_a_run_driven_by_a_scripted_agent_replays_to_an_identical_world_log(original: Any) -> None:
    bundle, content, _, tmp = original
    result = replay(bundle, content, tmp / "replays")
    assert result.identical, (result.first_difference, result.original, result.replayed)
    assert result.entries > 2000
    # ...and it is not vacuous: the agent's effects are in the replay, with no agent attached.
    replayed = list(RunBundle(result.bundle).log())
    writes = [
        e for e in replayed if e.kind is EntryKind.AGENT_REQUEST and e.payload["kind"] == "write"
    ]
    assert len(writes) == 10
    assert world_log(replayed) == world_log(list(RunBundle(bundle).log()))
    cleaned = [
        e
        for e in replayed
        if e.kind is EntryKind.RECORD and str(e.payload["id"]).startswith("clean-")
    ]
    assert any(e.payload["resource"]["status"] == "completed" for e in cleaned)  # the work was done


def test_a_replay_of_a_run_whose_agents_were_slow_does_not_take_the_same_time(
    original: Any,
) -> None:
    bundle, content, elapsed, tmp = original
    assert elapsed > 5 * THINKING  # the original waited for its agent five times
    result = replay(bundle, content, tmp / "replays-fast")
    assert result.identical
    holds = [
        e
        for e in RunBundle(result.bundle).log()
        if e.kind is EntryKind.CLOCK and e.payload.get("event") == "lease_started"
    ]
    assert holds == []  # nothing held the clock: there was nobody to wait for
    assert result.seconds < elapsed + 5  # and it did not get slower for the agent's thinking


def test_a_truncated_log_fails_replay_clearly_rather_than_diverging(
    original: Any, tmp_path: Path
) -> None:
    bundle, content, _, _ = original
    cut = tmp_path / "cut"
    shutil.copytree(bundle, cut)
    lines = (cut / "log.ndjson").read_text().splitlines(keepends=True)
    (cut / "log.ndjson").write_text("".join(lines[: len(lines) // 2]))
    with pytest.raises(BundleError, match="the log is truncated"):
        replay(cut, content, tmp_path / "replays")
    torn = tmp_path / "torn"
    shutil.copytree(bundle, torn)
    (torn / "log.ndjson").write_text("".join(lines[:-1]) + lines[-1][:20])
    with pytest.raises(BundleError, match="damaged"):
        replay(torn, content, tmp_path / "replays")


def test_a_replay_against_changed_content_is_refused(original: Any, tmp_path: Path) -> None:
    bundle, content, _, _ = original
    changed = tmp_path / "content"
    shutil.copytree(content, changed)
    parameters = changed / "hospitals" / "fixture-a" / "parameters.yaml"
    parameters.write_text(
        parameters.read_text().replace("value: 10, unit: minutes", "value: 11, unit: minutes")
    )
    with pytest.raises(BundleError, match="content has changed.*hospital 'fixture-a'"):
        replay(bundle, changed, tmp_path / "replays")


def test_replay_from_the_command_line(original: Any, tmp_path: Path, capsys: Any) -> None:
    bundle, content, _, _ = original
    code = cli(
        [
            "run",
            "replay",
            str(bundle),
            "--content-dir",
            str(content),
            "--runs-dir",
            str(tmp_path / "r"),
        ]
    )
    assert code == 0
    assert '"identical": true' in capsys.readouterr().out
