# SPDX-License-Identifier: Apache-2.0
"""The property two runs are compared by (H58): one seed and the same content give every arriving
patient the same id, arrival time and drawn course, whatever an agent does in one of them — because
arrivals and courses are named random draws that do not depend on the state of the hospital."""

from __future__ import annotations

import queue
import shutil
import threading
import time
from pathlib import Path
from typing import Any

from wardsim_engine.control import ControlFace
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost

from wardsim_kernel import History, RunBundle
from wardsim_record import base
from wardsim_world import Patient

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
SEED = 11


def one_day(tmp: Path, *, agent: bool) -> Path:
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
    made = control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": SEED})
    assert made["status"] == "ok", made
    assert host.bundle is not None
    bundle = host.bundle.path
    done = threading.Event()
    if agent:
        # An agent that, every few hours, asks for work on a room: it changes the hospital. It
        # works on its own thread, holding the clock while it does, as an outside agent would.
        woken: queue.Queue[float] = queue.Queue()

        def on_timer(topic: str, _requester: str, sim: float, _when: Any) -> None:
            host.start_work(f"acting-{topic}", 60)
            woken.put(sim)

        def act() -> None:
            while not done.is_set():
                try:
                    sim = woken.get(timeout=0.05)
                except queue.Empty:
                    continue
                ask = {
                    "resourceType": "Task",
                    "id": f"haul-{int(sim)}",
                    "status": "requested",
                    "intent": "order",
                    "meta": {"versionId": "1"},
                    "code": {"coding": [{"system": base.CS_SERVICE, "code": "svc-haul"}]},
                    "focus": {"reference": "Location/back-1-room-2"},
                }
                path = f"/Task/{ask['id']}"
                about = {
                    "requestId": f"r-{int(sim)}",
                    "method": "PUT",
                    "path": path,
                    "caller": AGENT,
                }
                gateway.handle("started", about)
                change = {
                    "type": "Task",
                    "id": ask["id"],
                    "version": 1,
                    "before": None,
                    "after": ask,
                }
                gateway.handle("changed", {**about, "changes": [change]})
                gateway.handle("finished", about)
                host.finish_work(f"acting-act-{int(sim // 3600)}")

        host.add_timer_sink(on_timer)
        threading.Thread(target=act, daemon=True).start()
        for hour in (1, 3, 5, 8, 11, 14, 17, 20):
            control.handle(
                "timer_set", {"caller": AGENT, "at": hour * 3600, "topic": f"act-{hour}"}
            )
    control.handle("start", {"caller": OPERATOR})
    deadline = time.monotonic() + 120
    while (
        host.state.value != "COMPLETED" or host.bundle is not None
    ) and time.monotonic() < deadline:
        time.sleep(0.02)
    done.set()
    assert host.state.value == "COMPLETED"
    return Path(bundle)


def courses(bundle: Path) -> dict[str, tuple[Any, ...]]:
    patients = History(e.to_dict() for e in RunBundle(bundle).log()).all(Patient)
    return {
        p.id: (
            p.source,
            p.ordinal,
            p.journey,
            p.acuity,
            p.arrived,
            dict(p.needs),
            dict(p.durations),
        )
        for p in patients
    }


def test_every_patient_arrives_the_same_whatever_an_agent_does(tmp_path: Path) -> None:
    plain = one_day(tmp_path / "plain", agent=False)
    acted = one_day(tmp_path / "acted", agent=True)
    # The agent really changed the hospital.
    a = [
        e.payload
        for e in RunBundle(acted).log()
        if e.kind.value == "truth" and e.payload.get("entityKind") == "request"
    ]
    p = [
        e.payload
        for e in RunBundle(plain).log()
        if e.kind.value == "truth" and e.payload.get("entityKind") == "request"
    ]
    assert len(a) > len(p)
    # And yet every patient is the same patient: id, arrival, journey and drawn course.
    mine, theirs = courses(plain), courses(acted)
    assert len(mine) > 10
    assert mine == theirs
