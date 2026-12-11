# SPDX-License-Identifier: Apache-2.0
"""Watching a run in progress (H47): a client that joins mid-run gets the state now and then
every entry, and ends where the finished index says the run ended."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any

from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_engine.live import SUBJECT_OBSERVER_LOG, LiveView
from wardsim_engine.observer import ObserverFace
from wardsim_kernel.view import VIEW, View, apply

from wardsim_kernel import LogEntry

OPERATOR = {"id": "sam", "role": "operator"}
JUDGE = {"id": "judge", "role": "observer"}
AGENT = {"id": "agent-7", "role": "agent"}
FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)


class Bus:
    def __init__(self) -> None:
        self.sent: list[tuple[str, dict[str, Any]]] = []

    def publish_sync(self, subject: str, data: bytes) -> None:
        self.sent.append((subject, json.loads(data)))


class Client:
    """An observer that joins once the run passes a day: subscribe first, then the state now."""

    def __init__(self, face: ObserverFace, bus: Bus, bundle: Path) -> None:
        self.face, self.bus, self.bundle = face, bus, bundle
        self.joined_at: int | None = None
        self.key: dict[str, Any] = {}
        self.truth: dict[str, dict[str, dict[str, Any]]] = {}
        self.bodies: dict[str, dict[str, Any]] = {}
        self.refused: dict[str, Any] = {}

    def on_entry(self, entry: LogEntry) -> None:
        if self.joined_at is not None or entry.sim_time < 86400.0:
            return
        self.joined_at = len(self.bus.sent)  # subscribed: everything published from here on
        self.refused = self.face.handle("live", {"caller": AGENT})
        answer = self.face.handle("live", {"caller": JUDGE})
        assert answer["status"] == "ok"
        self.key = answer["key"]
        self.truth = json.loads(json.dumps(self.key["truth"]))
        for address, (hour, seq) in self.key["record"].items():
            pending = self.key["pending"].get(str(seq))
            if pending is None:  # an hour already closed: its bodies are on disk now
                bodies = json.loads((self.bundle / VIEW / "record" / f"{hour}.json").read_text())
                pending = bodies[str(seq)]
            self.bodies[address] = pending

    def catch_up(self) -> int:
        """Apply every streamed entry after the state's. Returns the last seq applied."""
        assert self.joined_at is not None
        last = int(self.key["seq"])
        pointers: dict[str, list[int]] = {}
        for subject, message in self.bus.sent[self.joined_at :]:
            assert subject == SUBJECT_OBSERVER_LOG
            entry = message["entry"]
            if int(entry["seq"]) <= last:
                continue
            apply(entry, self.truth, pointers, 0)
            if "body" in message:
                self.bodies[str(entry["payload"]["address"])] = message["body"]
            last = int(entry["seq"])
        return last


def test_a_client_joining_mid_run_ends_where_the_finished_index_does(tmp_path: Path) -> None:
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    manifest = content / "runs" / "fixture.yaml"
    manifest.write_text(
        manifest.read_text()
        .replace("length: 7d", "length: 2d")
        .replace("disruptions: [fixture-rush]", "")
    )
    host = EngineHost(runs_dir=tmp_path / "runs")
    bus = Bus()
    face = ObserverFace(host, live=LiveView(host, bus))
    control = ControlFace(host, content_dir=content)
    assert (
        control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})["status"] == "ok"
    )
    assert host.bundle is not None
    bundle = host.bundle.path
    client = Client(face, bus, bundle)
    assert host.kernel is not None
    host.kernel.recorder.subscribe(client.on_entry)
    # Mid-run, the partial index is already on disk and marked live.
    control.handle("start", {"caller": OPERATOR})
    deadline = time.monotonic() + 120
    while (
        host.state.value != "COMPLETED" or host.bundle is not None
    ) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert host.state.value == "COMPLETED"
    assert client.joined_at is not None and client.key["simTime"] >= 86400.0
    assert client.refused["status"] == "error" and client.refused["code"] == "forbidden"
    last = client.catch_up()
    view = View(bundle / VIEW)
    assert last == view.index["span"]["lastSeq"] and "live" not in view.index
    truth, record = view.state_at(last)
    assert {k: v for k, v in client.truth.items() if v} == {k: v for k, v in truth.items() if v}
    assert {tuple(a.split("/", 1)): b for a, b in client.bodies.items()} == record


def test_the_partial_index_is_written_as_each_hour_closes(tmp_path: Path) -> None:
    from wardsim_kernel.view import LiveBuilder

    source = (
        Path(__file__).resolve().parents[3] / "engine/wardsim_kernel/tests/fixtures/view-bundle"
    )
    bundle = tmp_path / "b"
    bundle.mkdir()
    live = LiveBuilder(bundle, "run-x")
    entries = [json.loads(line) for line in (source / "log.ndjson").read_text().splitlines()]
    for entry in entries:
        live.take(entry)
        if entry["simTime"] >= 3 * 3600:
            break
    index = json.loads((bundle / VIEW / "index.json").read_text())
    assert index["live"] is True and [h[0] for h in index["hours"]] == [0, 1, 2]
    assert (
        live.now()["seq"] == entries[[e["simTime"] >= 3 * 3600 for e in entries].index(True)]["seq"]
    )
