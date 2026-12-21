# SPDX-License-Identifier: Apache-2.0
"""The control face of the hospital engine (phase H3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
from wardsim_engine.control import ControlFace, settings_from_manifest, start_control_subscriber
from wardsim_engine.host import EngineHost, RunSettings
from wardsim_testing import wait_until

from wardsim_content import ContentLibrary
from wardsim_kernel import ClockSettings
from wardsim_record import MemoryBackend

OPERATOR = {"id": "sam", "role": "operator"}
FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"
AGENT = {"id": "agent-7", "role": "agent"}

FAST = {"tailSeconds": 0.05, "maxHoldSeconds": 5.0}


@pytest.fixture()
def face() -> Any:
    host = EngineHost()
    face = ControlFace(host)
    yield face
    if host.clock is not None:
        host.clock.stop()


def call(
    face: ControlFace, action: str, caller: dict[str, str] | None = OPERATOR, **body: Any
) -> Any:
    if caller is not None:
        body["caller"] = caller
    return face.handle(action, body)


def wait_for(condition: Any, timeout: float = 120.0) -> bool:
    """A wait for a state; the timeout is a ceiling, and reaching it fails the test."""
    return bool(wait_until(condition, timeout))


def running(face: ControlFace, length: float = 10_000.0) -> None:
    assert call(face, "run_create", lengthSeconds=length, clock=FAST)["status"] == "ok"
    assert call(face, "start")["status"] == "ok"


# ---------------------------------------------------------------- the acceptance


def test_a_lease_stops_the_clock_and_ending_it_lets_it_move_after_the_tail(
    face: ControlFace,
) -> None:
    call(face, "run_create", lengthSeconds=3600.0, clock=FAST)
    # Work starts before the run does, as it would if an agent were mid-thought at the start.
    assert call(face, "work_start", AGENT, id="thinking-1", ttlSeconds=30)["status"] == "ok"
    call(face, "start")

    reading = call(face, "clock_read", AGENT)
    held = wait_until(
        lambda: (r := call(face, "clock_read", AGENT))["clockState"] == "holding" and r
    )
    assert held["holding"] is True and held["inFlight"] == 1
    assert held["simSeconds"] == reading["simSeconds"]  # it refused to advance
    assert held["runState"] == "RUNNING"  # holding is not a run state

    assert call(face, "work_finish", AGENT, id="thinking-1")["known"] is True
    assert wait_for(lambda: call(face, "clock_read", AGENT)["runState"] == "COMPLETED")
    done = call(face, "clock_read", AGENT)
    assert done["simSeconds"] == 3600.0 and done["holding"] is False


def test_reading_the_clock_reports_holding_truthfully_in_every_state(face: ControlFace) -> None:
    assert call(face, "clock_read", AGENT)["holding"] is False  # no run
    call(face, "run_create", clock=FAST)
    assert call(face, "clock_read", AGENT)["holding"] is False  # created, not started
    call(face, "start")
    assert wait_for(lambda: call(face, "clock_read", AGENT)["clockState"] == "jumping")
    assert call(face, "clock_read", AGENT)["holding"] is False
    call(face, "work_start", AGENT, id="w")
    assert wait_for(lambda: call(face, "clock_read", AGENT)["clockState"] == "holding")
    assert call(face, "clock_read", AGENT)["holding"] is True
    call(face, "pause")
    assert wait_for(lambda: call(face, "clock_read", AGENT)["clockState"] == "paused")
    assert call(face, "clock_read", AGENT)["holding"] is False
    assert call(face, "clock_read", AGENT)["runState"] == "PAUSED"
    call(face, "resume")
    assert wait_for(lambda: call(face, "clock_read", AGENT)["holding"] is True)
    call(face, "work_finish", AGENT, id="w")
    assert wait_for(lambda: call(face, "clock_read", AGENT)["clockState"] in ("tail", "jumping"))


# ------------------------------------------------------------------ who may call


@pytest.mark.parametrize(
    "action", ["run_create", "start", "pause", "resume", "stop", "reset", "set_factor", "settings"]
)
def test_only_the_operator_may_drive_the_run(face: ControlFace, action: str) -> None:
    reply = call(face, action, AGENT)
    assert reply["status"] == "error" and reply["code"] == "forbidden"
    assert face.host.state.value == "IDLE"


def test_an_agent_cannot_start_stop_or_reset_a_run_that_exists(face: ControlFace) -> None:
    running(face)
    for action in ("stop", "reset", "pause"):
        assert call(face, action, AGENT)["code"] == "forbidden"
    assert face.host.state.value == "RUNNING"


@pytest.mark.parametrize("action", ["work_start", "work_finish", "timer_set", "clock_read"])
def test_every_call_needs_an_identity(face: ControlFace, action: str) -> None:
    reply = call(face, action, None, id="x", at=10, topic="t")
    assert reply["status"] == "error" and reply["code"] == "identity_required"


def test_there_is_no_call_that_moves_the_clock(face: ControlFace) -> None:
    running(face)
    assert call(face, "step")["code"] == "not_supported"
    assert call(face, "step", AGENT)["code"] == "not_supported"
    for invented in ("advance", "set_time", "jump"):
        assert call(face, invented, AGENT)["code"] == "unknown_action"


def test_every_call_is_recorded_with_who_made_it(face: ControlFace) -> None:
    running(face)
    call(face, "work_start", AGENT, id="w")
    call(face, "stop", AGENT)
    recorded = [(c["action"], c["caller"], c["status"]) for c in face.calls]
    assert ("work_start", "agent-7", "ok") in recorded
    assert ("stop", "agent-7", "error") in recorded
    assert ("start", "sam", "ok") in recorded
    assert all(c["wallTime"] > 0 for c in face.calls)


# ----------------------------------------------------------------------- timers


def test_a_timer_publishes_at_its_simulated_time_and_is_not_work_in_flight(
    face: ControlFace,
) -> None:
    fired: list[tuple[str, str, float]] = []
    face.host.add_timer_sink(lambda topic, who, secs, _when: fired.append((topic, who, secs)))
    call(face, "run_create", lengthSeconds=7200.0, clock=FAST)
    reply = call(face, "timer_set", AGENT, at=1800, topic="agents.bed-manager")
    assert reply["status"] == "ok" and reply["firesAtSeconds"] == 1800
    assert call(face, "clock_read", AGENT)["inFlight"] == 0
    call(face, "start")
    assert wait_for(lambda: bool(fired))
    assert fired == [("agents.bed-manager", "agent-7", 1800.0)]


def test_a_timer_can_be_set_by_calendar_time(face: ControlFace) -> None:
    host = face.host
    host.create_run(RunSettings(length_seconds=86400.0, clock=ClockSettings(tail_seconds=0.05)))
    reply = call(face, "timer_set", AGENT, at="2027-03-01T14:30:00+00:00", topic="t")
    assert reply["firesAtSeconds"] == 14.5 * 3600
    assert reply["firesAt"].startswith("2027-03-01T14:30:00")


# -------------------------------------------------------------------- lifecycle


def test_the_run_lifecycle(face: ControlFace) -> None:
    assert call(face, "pause")["code"] == "lifecycle"  # nothing to pause
    created = call(face, "run_create", clock=FAST)
    assert created["runId"].startswith("run-")
    assert face.query("state") == {"state": "SEEDING", "runId": created["runId"]}
    assert call(face, "run_create")["code"] == "lifecycle"  # one run at a time
    assert call(face, "start")["runId"] == created["runId"]
    assert call(face, "pause")["status"] == "ok"
    assert call(face, "resume")["status"] == "ok"
    assert call(face, "resume")["code"] == "lifecycle"
    assert call(face, "stop")["status"] == "ok"
    assert face.host.state.value == "STOPPED"
    assert call(face, "work_start", AGENT, id="late")["code"] == "lifecycle"
    assert call(face, "reset")["status"] == "ok"
    assert face.query("state") == {"state": "IDLE", "runId": None}
    assert call(face, "reset")["code"] == "lifecycle"


def test_start_with_no_run_creates_one_so_the_existing_ui_still_works(face: ControlFace) -> None:
    assert call(face, "start")["runId"]
    assert face.host.state.value == "RUNNING"
    assert call(face, "set_factor", factor=60)["status"] == "ok"
    assert face.query("clock")["factor"] == 60.0
    assert call(face, "set_factor", factor=0)["status"] == "ok"
    assert face.query("clock")["factor"] == 0.0


def test_a_bad_request_is_an_error_not_a_crash(face: ControlFace) -> None:
    running(face)
    assert call(face, "work_start", AGENT)["code"] == "bad_request"  # no id
    assert call(face, "work_start", AGENT, id="w", ttlSeconds=-1)["code"] == "bad_request"
    assert call(face, "timer_set", AGENT, at="not a time", topic="t")["code"] == "bad_request"


# ------------------------------------------------------------- over the message bus


class FakeBridge:
    def __init__(self) -> None:
        self.handlers: dict[str, Any] = {}
        self.published: list[tuple[str, dict[str, Any]]] = []

    def subscribe(self, subject: str, handler: Any) -> None:
        self.handlers[subject] = handler

    def publish(self, subject: str, data: bytes) -> None:
        self.published.append((subject, json.loads(data)))

    def close(self) -> None:
        pass

    def request(self, subject: str, body: dict[str, Any] | None = None) -> Any:
        prefix = subject.rsplit(".", 1)[0] + ".*"
        return json.loads(self.handlers[prefix](subject, json.dumps(body or {}).encode(), "reply"))


def test_the_face_answers_on_the_existing_control_subjects(face: ControlFace) -> None:
    bridge = FakeBridge()
    start_control_subscriber(bridge, face)
    assert set(bridge.handlers) == {"wardsim.ctrl.*", "wardsim.query.*"}
    created = bridge.request(
        "wardsim.ctrl.run_create", {"caller": OPERATOR, "lengthSeconds": 600, "clock": FAST}
    )
    assert created["status"] == "ok"
    assert bridge.request("wardsim.query.state")["state"] == "SEEDING"
    timer = bridge.request(
        "wardsim.ctrl.timer_set", {"caller": AGENT, "at": 60, "topic": "wake.me"}
    )
    assert timer["status"] == "ok"
    assert bridge.request("wardsim.ctrl.start", {"caller": OPERATOR})["status"] == "ok"
    assert bridge.handlers["wardsim.ctrl.*"]("wardsim.ctrl.start", b"not json", None) is not None
    retired = bridge.request("wardsim.ctrl.select_scenario", {"caller": OPERATOR})
    assert retired["code"] == "not_supported"


def test_the_open_events_query_shows_only_what_is_observable() -> None:
    """Any caller may read recent events, so the truth must not be among them (the wall)."""
    host = EngineHost()
    face = ControlFace(host, content_dir=FIXTURES)
    try:
        created = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 3})
        assert created["status"] == "ok", created
        everything = host.log_tail(0, 100000)
        assert {e["visibility"] for e in everything} >= {"internal", "observable"}
        events = face.query("events", {"since": 0, "limit": 100000})["events"]
        assert events and {e["visibility"] for e in events} == {"observable"}
        assert {e["kind"] for e in events} <= {"record", "timer"}
    finally:
        if host.clock is not None:
            host.clock.stop()


def test_run_manifests_can_be_listed_and_a_retired_call_is_answered_not_supported() -> None:
    face = ControlFace(EngineHost(), content_dir=FIXTURES)
    listed = face.query("manifests")["manifests"]
    fixture = next(m for m in listed if m["run"] == "fixture")
    assert fixture["description"]
    # The configurations it can run on (part 3, H64).
    assert fixture["configurations"] == ["fixture-tuned"]
    assert listed[0]["description"]
    refused = face.handle("select_scenario", {"caller": OPERATOR, "scenario": "x"})
    assert refused["status"] == "error" and refused["code"] == "not_supported"


def test_the_manifest_list_is_worked_out_once_until_the_content_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CHANGES_NEEDED 30.13: each query parsed every package again, past the API's time to wait.
    The list is kept until a content file is added or changed."""
    import shutil

    from wardsim_engine import control

    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    face = ControlFace(EngineHost(), content_dir=content)
    worked = []
    real = control.configurations_for
    monkeypatch.setattr(control, "configurations_for", lambda d, m: worked.append(m) or real(d, m))
    first = face.query("manifests")
    asked = len(worked)
    assert asked > 0
    assert face.query("manifests") == first and len(worked) == asked
    (content / "runs" / "another.yaml").write_text((content / "runs" / "fixture.yaml").read_text())
    again = face.query("manifests")["manifests"]
    assert len(worked) > asked and any(m["run"] == "another" for m in again)


def test_a_run_that_cannot_be_created_leaves_the_engine_idle() -> None:
    """Found on the first run against a real FHIR server: the opening write was refused and the
    engine was left in SEEDING, refusing every later request."""

    class Refuses:
        def write(self, bundles: Any) -> None:
            raise RuntimeError("the record server said no")

    host = EngineHost(record_backend=Refuses())
    face = ControlFace(host, content_dir=FIXTURES)
    with pytest.raises(RuntimeError, match="the record server said no"):
        face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 3})
    assert host.state.value == "IDLE" and host.run_id is None and host.world is None
    host.record_backend = MemoryBackend()
    again = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 3})
    assert again["status"] == "ok", again
    if host.clock is not None:
        host.clock.stop()


def test_stopping_a_run_never_started_records_the_stop_before_its_log_is_closed(
    tmp_path: Path,
) -> None:
    """CHANGES_NEEDED 25.5: the stop call is written to the log after the host answers, and the
    log is closed on a thread of its own; the close waits for the call to be recorded, so the
    stop is in the log, and nothing is written to it once it is closed and its Parquet made."""
    for attempt in range(5):
        host = EngineHost(runs_dir=tmp_path / str(attempt), record_backend=MemoryBackend())
        face = ControlFace(host, content_dir=FIXTURES)
        assert call(face, "run_create", lengthSeconds=3600.0)["status"] == "ok"
        assert host.bundle is not None
        bundle = host.bundle.path
        assert call(face, "stop")["status"] == "ok"
        assert wait_for(lambda h=host: h.bundle is None, timeout=60)
        lines = (bundle / "log.ndjson").read_text().splitlines()
        last = json.loads(lines[-1])
        assert last["kind"] == "control" and last["payload"]["action"] == "stop"
        assert pq.read_metadata(bundle / "log.parquet").num_rows == len(lines)


# Moved from test_review_fixes_engine.py (the reviews of part 2, CHANGES_NEEDED §9, §10, §12)
# when the review files were dissolved into the files of their features.


def test_a_write_while_paused_is_taken_at_once_and_time_does_not_move(
    tmp_path: Path, make_host: Any, wait_until: Any
) -> None:
    from wardsim_engine.gateway import GatewayFace

    from wardsim_record import MemoryBackend

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    host = make_host(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5})))
    host.start()
    host.pause()
    wait_until(lambda: host.read_clock()["clockState"] == "paused", what="the clock paused")
    before = host.read_clock()["simSeconds"]
    gateway = GatewayFace(host)
    agent = {"id": "agent-1", "role": "agent"}
    about = {"requestId": "p1", "method": "POST", "path": "/Task", "caller": agent}
    task = {"resourceType": "Task", "id": "paused-task", "status": "requested", "intent": "order"}
    # A write not taken while paused would wait out the engine's settle and be refused.
    assert gateway.handle("started", about)["status"] == "ok"
    change = {"type": "Task", "id": "paused-task", "version": 1, "before": None, "after": task}
    assert gateway.handle("changed", {**about, "changes": [change]})["status"] == "ok"
    gateway.handle("finished", about)
    assert host.record is not None and host.record.get("Task", "paused-task") is not None
    assert host.read_clock()["simSeconds"] == before and host.state.value == "PAUSED"
    host.stop()
