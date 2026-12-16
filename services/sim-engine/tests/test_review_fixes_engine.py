# SPDX-License-Identifier: Apache-2.0
"""Defects found by the reviews of part 2, at the engine service (CHANGES_NEEDED §9, §10)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError
from wardsim_content.schema import Books, MemorySection
from wardsim_engine.control import settings_from_manifest

from wardsim_content import ContentLibrary

FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"


def test_e11_how_long_answered_messages_are_kept_is_a_run_setting() -> None:
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    assert settings_from_manifest(FIXTURES, base).answered_kept_seconds == 6 * 3600.0
    kept = base.model_copy(update={"memory": MemorySection(answered_messages_kept="90m")})
    assert settings_from_manifest(FIXTURES, kept).answered_kept_seconds == 90 * 60.0


def test_e11_booking_into_sessions_needs_a_planned_length_from_content() -> None:
    with pytest.raises(ValidationError, match="planned length"):
        Books(place="x", duration="zero", sessions=("param:s",))
    Books(place="x", duration="param:d", sessions=("param:s",))


# ------------------------------------------- E16: a record server that refuses mid-run


def test_e16_a_record_server_that_fails_mid_run_fails_the_run_out_loud(tmp_path: Path) -> None:
    import time

    from wardsim_engine.host import EngineHost
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_contracts import RunState
    from wardsim_record import MemoryBackend

    class Refusing(MemoryBackend):
        def __init__(self) -> None:
            super().__init__()
            self.calls = 0

        def write(self, bundles):  # type: ignore[no-untyped-def]
            self.calls += 1
            if self.calls > 3:
                raise ConnectionError("the record server went away")
            return super().write(bundles)

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5}))
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = EngineHost(runs_dir=tmp_path, record_backend=Refusing())
    events: list[dict[str, object]] = []
    host.add_entry_listener(lambda e: events.append(e.to_dict()))
    host.create_run(settings)
    host.start()
    deadline = time.monotonic() + 30
    while host.state is RunState.RUNNING and time.monotonic() < deadline:
        time.sleep(0.02)
    assert host.state is RunState.FAILED
    failed = [e for e in events if e["payload"].get("event") == "failed"]
    assert failed and "went away" in str(failed[0]["payload"]["reason"])
    assert host.record is not None and host.record.pending() > 0  # kept, not dropped
    host.reset()
    assert host.state is RunState.IDLE


# -------------------------------- A18: reading the clock as the run reaches its end


def test_a18_reading_the_clock_as_the_run_ends_does_not_deadlock() -> None:
    import threading
    import time

    from wardsim_engine.host import EngineHost, RunSettings
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_contracts import RunState

    host = EngineHost()
    readers: list[threading.Thread] = []

    def at_the_end(event):  # type: ignore[no-untyped-def]
        if event.kind == "horizon_reached":
            # Someone reads the clock just then, from another thread, as the viewer does.
            reader = threading.Thread(target=host.read_clock, daemon=True)
            reader.start()
            readers.append(reader)
            time.sleep(0.2)

    host.add_clock_listener(at_the_end)
    host.create_run(RunSettings(length_seconds=1.0, clock=UNATTENDED))
    host.start()
    deadline = time.monotonic() + 10
    while host.state is not RunState.COMPLETED and time.monotonic() < deadline:
        time.sleep(0.02)
    assert host.state is RunState.COMPLETED
    readers[0].join(timeout=5)
    assert not readers[0].is_alive()


# ---------------------------------------- A6: a bus that fails does not stop the run


def test_a6_a_failing_bus_does_not_reach_the_run(tmp_path: Path) -> None:
    import time

    from wardsim_engine.host import EngineHost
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
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    live = LiveView(host, Broken())  # type: ignore[arg-type]
    host.create_run(settings)
    host.start()
    deadline = time.monotonic() + 60
    while host.state is RunState.RUNNING and time.monotonic() < deadline:
        time.sleep(0.05)
    assert host.state is RunState.COMPLETED
    assert live.dropped > 0 and live.published == 0


# ------------------------------- A3: stop and reset answer at once; the bundle closes after


def test_a3_stop_answers_at_once_and_the_bundle_closes_after(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    import wardsim_kernel.view as view_module
    from wardsim_engine.host import EngineHost
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_record import MemoryBackend

    real = view_module.build

    def slow(bundle, **kwargs):  # type: ignore[no-untyped-def]
        time.sleep(2.0)  # as a long run's index takes
        return real(bundle, **kwargs)

    monkeypatch.setattr(view_module, "build", slow)
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5}))
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings)
    path = host.bundle.path if host.bundle else None
    host.start()
    time.sleep(0.3)
    began = time.monotonic()
    host.stop()
    assert time.monotonic() - began < 1.0
    assert host.bundle is not None  # still closing
    deadline = time.monotonic() + 30
    while host.bundle is not None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert host.bundle is None and path is not None
    assert (path / "measures.json").is_file() and (path / "view" / "index.json").is_file()
    assert len(list(path.glob("*.parquet"))) <= 1


# ------------------------------------- A17: a delete is said in the log, the stream and the index


def test_a17_an_agents_delete_reaches_the_log_the_stream_and_the_index(tmp_path: Path) -> None:
    import json
    import time

    from wardsim_engine.events import EventPublisher
    from wardsim_engine.gateway import GatewayFace
    from wardsim_engine.host import EngineHost
    from wardsim_kernel.view import VIEW, View

    from wardsim_record import MemoryBackend

    class Bus:
        def __init__(self) -> None:
            self.sent: list[tuple[str, dict[str, object]]] = []

        def publish_sync(self, subject: str, data: bytes) -> None:
            self.sent.append((subject, json.loads(data)))

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(
        FIXTURES, base.model_copy(update={"seed": 5, "length": "30d", "disruptions": ()})
    )
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    bus = Bus()
    EventPublisher(bus, host)  # type: ignore[arg-type]
    gateway = GatewayFace(host)
    host.create_run(settings)
    host.start()
    host.pause()  # the writes land at one moment, however busy the machine (A19 lets them)
    agent = {"id": "agent-1", "role": "agent"}
    about = {"requestId": "r1", "method": "POST", "path": "/Task", "caller": agent}
    task = {"resourceType": "Task", "id": "agent-task", "status": "requested", "intent": "order"}
    assert gateway.handle("started", about)["status"] == "ok"
    change = {"type": "Task", "id": "agent-task", "version": 1, "before": None, "after": task}
    assert gateway.handle("changed", {**about, "changes": [change]})["status"] == "ok"
    gateway.handle("finished", about)
    gone = {**about, "requestId": "r2", "method": "DELETE", "path": "/Task/agent-task"}
    gateway.handle("started", gone)
    deletion = {"type": "Task", "id": "agent-task", "version": None, "before": task, "after": None}
    assert gateway.handle("changed", {**gone, "changes": [deletion]})["status"] == "ok"
    gateway.handle("finished", gone)
    host.resume()
    time.sleep(0.2)
    path = host.bundle.path if host.bundle else None
    host.stop()  # the bundle closes and is indexed on its own thread (A3)
    deadline = time.monotonic() + 60
    while host.bundle is not None and time.monotonic() < deadline:
        time.sleep(0.05)
    events = [e for _, e in bus.sent if e.get("subject") == "Task/agent-task"]
    assert [e["type"] for e in events] == [
        "org.wardsim.record.created",
        "org.wardsim.record.deleted",
    ]
    assert any(s.endswith(".record.Task.deleted._") for s, _ in bus.sent)
    assert path is not None
    view = View(path / VIEW)
    _, record = view.state_at(view.index["span"]["lastSeq"])
    assert ("Task", "agent-task") not in record


# ------------------------------------------- A13: a new run begins with an empty record


def test_a13_a_new_run_does_not_inherit_the_last_runs_record(tmp_path: Path) -> None:
    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    backend = MemoryBackend()
    host = EngineHost(runs_dir=tmp_path, record_backend=backend)
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    host.create_run(settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5})))
    backend.store[("Patient", "from-the-last-run")] = {"resourceType": "Patient", "id": "x"}
    host.reset()
    host.create_run(settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 6})))
    assert ("Patient", "from-the-last-run") not in backend.store
    assert backend.store  # the new run's hospital is there


def test_a13_a_record_server_that_cannot_be_emptied_makes_no_run(tmp_path: Path) -> None:
    from wardsim_engine.host import EngineHost

    from wardsim_contracts import RunState
    from wardsim_record import FhirServerBackend

    def stuck() -> None:
        raise RuntimeError("the record server still holds {'Patient': 2}")

    host = EngineHost(runs_dir=tmp_path, record_backend=FhirServerBackend(lambda r: {}, stuck))
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    with pytest.raises(RuntimeError, match="still holds"):
        host.create_run(settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5})))
    assert host.state is RunState.IDLE


# ---------------------------------- A11, CR5: the documenter after a run starts from a snapshot


def test_a11_after_a_snapshot_the_record_ids_lead_to_the_hospitals_people() -> None:
    from wardsim_engine.host import EngineHost
    from wardsim_engine.snapshots import calendar_end
    from wardsim_engine.warmup import run_warm_up

    from wardsim_record import MemoryBackend

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    warm = base.model_copy(update={"disruptions": (), "seed": 5, "length": "1d"})
    snapshot, _ = run_warm_up(settings_from_manifest(FIXTURES, warm))
    assert "record_checked" in snapshot["parts"]
    after = base.model_copy(
        update={"disruptions": (), "seed": 5, "length": "6h", "start": calendar_end(snapshot)}
    )
    host = EngineHost(record_backend=MemoryBackend())
    host.create_run(settings_from_manifest(FIXTURES, after, snapshot=snapshot))
    assert host.documenter is not None
    people = {k: v for k, v in host.documenter.entities.items() if k[0] == "person"}
    in_record = [r for r in host.record.all("Practitioner")] if host.record else []
    assert in_record and len(people) >= len(in_record)
    for practitioner in in_record:
        assert ("person", practitioner["id"]) in people


# ------------------------------------------ A22: a page of the log reads only as far as it needs


def test_a22_asking_for_one_log_entry_reads_only_as_far_as_that(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    from wardsim_engine.host import EngineHost
    from wardsim_engine.observer import ObserverFace
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_kernel import RunBundle
    from wardsim_record import MemoryBackend

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5, "length": "1d"}))
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    run_id = host.create_run(settings)
    host.start()
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and (host.state.value != "COMPLETED" or host.bundle):
        time.sleep(0.05)
    read = {"n": 0}
    real = RunBundle.log

    def counted(self):  # type: ignore[no-untyped-def]
        for entry in real(self):
            read["n"] += 1
            yield entry

    monkeypatch.setattr(RunBundle, "log", counted)
    face = ObserverFace(host)
    answer = face.handle(
        "log", {"caller": {"id": "j", "role": "observer"}, "runId": run_id, "limit": 1}
    )
    assert len(answer["entries"]) == 1 and read["n"] <= 2


# ------------------------------------------ A19: an agent writes while the operator has paused


def test_a19_a_write_while_paused_is_taken_at_once_and_time_does_not_move(tmp_path: Path) -> None:
    import time

    from wardsim_engine.gateway import GatewayFace
    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5})))
    host.start()
    time.sleep(0.3)
    host.pause()
    time.sleep(0.2)
    before = host.read_clock()["simSeconds"]
    gateway = GatewayFace(host)
    agent = {"id": "agent-1", "role": "agent"}
    about = {"requestId": "p1", "method": "POST", "path": "/Task", "caller": agent}
    task = {"resourceType": "Task", "id": "paused-task", "status": "requested", "intent": "order"}
    began = time.monotonic()
    assert gateway.handle("started", about)["status"] == "ok"
    change = {"type": "Task", "id": "paused-task", "version": 1, "before": None, "after": task}
    assert gateway.handle("changed", {**about, "changes": [change]})["status"] == "ok"
    gateway.handle("finished", about)
    assert time.monotonic() - began < 5.0  # not the 30 s wait, nor a refusal
    assert host.record is not None and host.record.get("Task", "paused-task") is not None
    assert host.read_clock()["simSeconds"] == before and host.state.value == "PAUSED"
    host.stop()


# ------------------------------------------------------------- after the review of R1 (§12)


class _Refusing:
    """A record backend that goes away after a few writes, so the run fails (E16)."""

    def __init__(self) -> None:
        from wardsim_record import MemoryBackend

        self.inner = MemoryBackend()
        self.calls = 0

    def write(self, bundles):  # type: ignore[no-untyped-def]
        self.calls += 1
        if self.calls > 3:
            raise ConnectionError("the record server went away")
        return self.inner.write(bundles)

    def clear(self) -> None:
        self.inner.clear()


def _settings(seed: int = 5, **update):  # type: ignore[no-untyped-def]
    from wardsim_engine.warmup import UNATTENDED

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": seed}))
    return type(settings)(**{**settings.__dict__, "clock": UNATTENDED, **update})


def test_r1_17_the_answered_message_setting_reaches_the_world(tmp_path: Path) -> None:
    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(_settings(answered_kept_seconds=5400.0))
    assert host.world is not None and host.world.answered_kept_seconds == 5400.0
    host.reset()


def test_r1_18_a_failed_run_grants_no_timer(tmp_path: Path) -> None:
    import time

    from wardsim_engine.host import EngineHost, LifecycleError

    from wardsim_contracts import RunState

    host = EngineHost(runs_dir=tmp_path, record_backend=_Refusing())
    host.create_run(_settings())
    host.start()
    deadline = time.monotonic() + 30
    while host.state is RunState.RUNNING and time.monotonic() < deadline:
        time.sleep(0.02)
    assert host.state is RunState.FAILED
    with pytest.raises(LifecycleError):
        host.set_timer(10_000.0, "probe", "agent-x")
    host.reset()


def test_r1_19_a_failed_warm_up_says_so_at_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    import wardsim_engine.warmup as warmup

    monkeypatch.setattr(warmup, "MemoryBackend", _Refusing)
    began = time.monotonic()
    with pytest.raises(warmup.WarmUpFailed, match="went away"):
        warmup.run_warm_up(_settings(), runs_dir=tmp_path, timeout=60)
    assert time.monotonic() - began < 30


def test_r1_9_stop_then_reset_builds_the_index_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import threading
    import time

    import wardsim_kernel.view as view_module
    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    real, calls, lock = view_module.build, [], threading.Lock()

    def slow(bundle, **kwargs):  # type: ignore[no-untyped-def]
        # Only this test's runs: a build another test on this worker left running reaches the
        # same patched function (CI on main, 15 December 2026).
        if str(tmp_path) in str(bundle):
            with lock:
                calls.append(bundle)
        time.sleep(1.0)
        return real(bundle, **kwargs)

    monkeypatch.setattr(view_module, "build", slow)
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(_settings(length_seconds=30 * 86400.0))
    host.start()
    time.sleep(0.3)
    host.stop()
    host.reset()
    deadline = time.monotonic() + 60
    while not calls and time.monotonic() < deadline:
        time.sleep(0.05)
    time.sleep(2.5)  # long enough for a second build to have begun, were there one
    assert len(calls) == 1


def test_r1_5_a_run_made_without_a_manifest_empties_the_record_server(tmp_path: Path) -> None:
    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    backend = MemoryBackend()
    backend.store[("Patient", "from-the-last-run")] = {"resourceType": "Patient", "id": "x"}
    host = EngineHost(runs_dir=tmp_path, record_backend=backend)
    host.create_run()
    assert ("Patient", "from-the-last-run") not in backend.store


def test_v1_the_layout_gives_the_acuity_values_in_the_vocabularys_order(tmp_path: Path) -> None:
    import json

    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    content = Path(__file__).resolve().parents[3] / "content"
    manifest = ContentLibrary(content).run_manifest("hospital-two-weeks-plain")
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings_from_manifest(content, manifest.model_copy(update={"seed": 1})))
    assert host.bundle is not None
    layout = json.loads((host.bundle.path / "layout.json").read_text())
    assert layout["acuity"] == "triage-level"
    assert layout["acuityValues"] == ["1", "2", "3", "4", "5"]
    host.reset()
