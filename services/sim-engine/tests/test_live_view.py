# SPDX-License-Identifier: Apache-2.0
"""Watching a run in progress (H47): a client that joins mid-run gets the state now and then
every entry, and ends where the finished index says the run ended."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from wardsim_contracts.view_index import entries_after
from wardsim_engine.control import ControlFace, settings_from_manifest
from wardsim_engine.host import EngineHost
from wardsim_engine.live import SUBJECT_OBSERVER_LOG, LiveView
from wardsim_engine.observer import ObserverFace
from wardsim_kernel.view import VIEW, View, apply
from wardsim_testing import wait_until

from wardsim_content import ContentLibrary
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
    """An observer that joins once the run passes a day (A1, A7): where the run is, from the
    observer face; the latest key on disk; every entry after it from the files; then the stream,
    filling any gap from the files again."""

    def __init__(self, face: ObserverFace, bus: Bus, bundle: Path) -> None:
        self.face, self.bus, self.bundle = face, bus, bundle
        self.joined_at: int | None = None
        self.key: dict[str, Any] = {}
        self.truth: dict[str, dict[str, dict[str, Any]]] = {}
        self.pointers: dict[str, list[Any]] = {}
        self.bodies: dict[str, dict[str, Any]] = {}
        self.refused: dict[str, Any] = {}
        self.last = 0

    def _apply(self, entry: dict[str, Any], body: dict[str, Any] | None) -> None:
        apply(entry, self.truth, self.pointers, 0)
        if body is not None:
            self.bodies[str(entry["payload"]["address"])] = body
        self.last = int(entry["seq"])

    def on_entry(self, entry: LogEntry) -> None:
        if self.joined_at is not None or entry.sim_time < 86400.0:
            return
        self.joined_at = len(self.bus.sent)  # subscribed: everything published from here on
        self.refused = self.face.handle("live", {"caller": AGENT})
        answer = self.face.handle("live", {"caller": JUDGE})
        assert answer["status"] == "ok"
        self.key = {k: v for k, v in answer.items() if k != "status"}
        assert set(self.key) == {"runId", "hour", "seq", "simTime"}  # a position (A1)
        folder = self.bundle / VIEW
        index = json.loads((folder / "index.json").read_text())
        start = json.loads((folder / "keys" / f"{max(index['keys'])}.json").read_text())
        self.truth = json.loads(json.dumps(start["truth"]))
        self.pointers = json.loads(json.dumps(start["record"]))
        for address, (hour, seq, _about) in self.pointers.items():
            bodies = json.loads((folder / "record" / f"{hour}.json").read_text())
            self.bodies[address] = bodies[str(seq)]
        self.last = int(start["seq"])
        for entry, body in entries_after(folder, self.last):
            self._apply(entry, body)

    def catch_up(self) -> int:
        """Apply every streamed entry after what was read; fill gaps from the files."""
        assert self.joined_at is not None
        for subject, message in self.bus.sent[self.joined_at :]:
            assert subject == SUBJECT_OBSERVER_LOG
            entry = message["entry"]
            if int(entry["seq"]) <= self.last:
                continue
            if int(entry["seq"]) != self.last + 1:
                break  # a gap: the rest comes from the files below
            self._apply(entry, message.get("body"))
        return self.last

    def state(self) -> tuple[dict[str, Any], dict[str, Any]]:
        live = {a for a in self.pointers}
        return self.truth, {a: b for a, b in self.bodies.items() if a in live}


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
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    assert host.state.value == "COMPLETED"
    assert client.joined_at is not None and client.key["simTime"] >= 86400.0
    assert client.refused["status"] == "error" and client.refused["code"] == "forbidden"
    client.catch_up()
    for entry, body in entries_after(bundle / VIEW, client.last):
        client._apply(entry, body)
    last = client.last
    view = View(bundle / VIEW)
    assert last == view.index["span"]["lastSeq"] and "live" not in view.index
    truth, record = view.state_at(last)
    mine, bodies = client.state()
    assert {k: v for k, v in mine.items() if v} == {k: v for k, v in truth.items() if v}
    assert {tuple(a.split("/", 1)): b for a, b in bodies.items()} == record


# Moved from test_review_fixes_engine.py (the reviews of part 2, CHANGES_NEEDED §9, §10, §12)
# when the review files were dissolved into the files of their features.


def test_a_failing_bus_does_not_reach_the_run(
    tmp_path: Path, make_host: Any, wait_until: Any
) -> None:
    from wardsim_engine.live import LiveView
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_contracts import RunState
    from wardsim_record import MemoryBackend

    class Broken:
        def publish_sync(self, subject: str, data: bytes) -> None:
            raise ConnectionError("the bus is down")

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(
        FIXTURES, base.model_copy(update={"seed": 5, "length": "6h", "disruptions": ()})
    )
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = make_host(runs_dir=tmp_path, record_backend=MemoryBackend())
    live = LiveView(host, Broken())  # type: ignore[arg-type]
    host.create_run(settings)
    host.start()
    wait_until(lambda: host.state is not RunState.RUNNING, what="the run ended")
    assert host.state is RunState.COMPLETED
    assert live.dropped > 0 and live.published == 0
