# SPDX-License-Identifier: Apache-2.0
"""A run of the hospital engine leaves a bundle, and the database holds only the run list
(phase H6)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.cli import DEFAULT_RUNS_DIR
from wardsim_engine.cli import main as cli
from wardsim_engine.control import ControlFace, settings_from_manifest
from wardsim_engine.host import EngineHost
from wardsim_engine.runlist import RunList
from wardsim_testing import wait_until

from wardsim_content import ContentLibrary
from wardsim_kernel import EntryKind, RunBundle

OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}
FAST = {"tailSeconds": 0.02, "maxHoldSeconds": 5}


def finished_run(tmp_path: Path, **body: Any) -> tuple[ControlFace, Path]:
    host = EngineHost(runs_dir=tmp_path / "runs", run_list=RunList())
    face = ControlFace(host)
    created = face.handle(
        "run_create", {"caller": OPERATOR, "lengthSeconds": 3600, "clock": FAST, **body}
    )
    face.handle("timer_set", {"caller": AGENT, "at": 600, "topic": "wake"})
    face.handle("start", {"caller": OPERATOR})
    # Completed, and the bundle closed: the state changes a moment before the bundle is finished.
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    return face, tmp_path / "runs" / created["runId"]


def test_a_run_leaves_a_bundle_holding_its_manifest_seed_and_log(tmp_path: Path) -> None:
    face, path = finished_run(tmp_path, seed=77)
    bundle = RunBundle(path)
    prov = bundle.provenance
    assert prov.seed == 77 and prov.seed_drawn is False
    assert prov.manifest["lengthSeconds"] == 3600  # the request, verbatim
    assert "caller" not in prov.manifest
    assert prov.engine_version

    entries = list(bundle.log())
    events = [e.payload.get("event") for e in entries if e.kind is EntryKind.RUN]
    assert events == ["created", "started", "completed"]
    control = [e for e in entries if e.kind is EntryKind.CONTROL]
    assert [(e.payload["action"], e.actor) for e in control] == [
        ("run_create", "sam"),
        ("timer_set", "agent-7"),
        ("start", "sam"),
    ]
    assert any(
        e.payload.get("event") == "timer_fired" for e in entries if e.kind is EntryKind.CLOCK
    )
    assert (path / "log.parquet").exists()


def test_an_unseeded_run_draws_a_seed_and_records_it(tmp_path: Path) -> None:
    _, a = finished_run(tmp_path)
    _, b = finished_run(tmp_path)
    pa, pb = RunBundle(a).provenance, RunBundle(b).provenance
    assert pa.seed_drawn and pb.seed_drawn and pa.seed != pb.seed


def test_the_database_holds_the_list_of_runs_and_no_log(tmp_path: Path) -> None:
    face, path = finished_run(tmp_path, seed=5)
    run_list = face.host.run_list
    assert run_list is not None
    assert run_list.tables() == ["hospital_runs"]
    (row,) = run_list.all()
    assert row["state"] == "COMPLETED" and row["seed"] == 5
    assert row["bundlePath"] == str(path)
    assert face.query("runs")["runs"] == [row]


def test_the_live_tail_serves_the_events_read_path(tmp_path: Path) -> None:
    face, _ = finished_run(tmp_path, seed=5)
    everything = face.host.log_tail()
    assert everything and everything[0]["seq"] == 1
    later = face.host.log_tail(everything[2]["seq"], 2)
    assert [e["seq"] for e in later] == [everything[3]["seq"], everything[4]["seq"]]
    # The read path open to any caller serves the observable part of it, in the same order.
    events = face.query("events")["events"]
    assert events == [e for e in everything if e["visibility"] == "observable"]
    assert events and len(events) < len(everything)


def test_the_cli_lists_inspects_and_diffs_bundles(tmp_path: Path, capsys: Any) -> None:
    _, a = finished_run(tmp_path, seed=5)
    _, b = finished_run(tmp_path, seed=5)
    assert cli(["run", "list", "--runs-dir", str(tmp_path / "runs")]) == 0
    listed = capsys.readouterr().out
    assert a.name in listed and b.name in listed and "seed=5" in listed
    assert cli(["run", "inspect", str(a)]) == 0
    assert '"seed": 5' in capsys.readouterr().out
    assert cli(["run", "diff", str(a), str(a)]) == 0
    capsys.readouterr()
    # Two live runs of one seed differ in their run ids and wall-dependent clock entries, and
    # are the same run (part 3, H61): the diff says both.
    assert cli(["run", "diff", str(a), str(b)]) == 0
    said = capsys.readouterr().out
    assert '"sameRun": true' in said and '"identical": false' in said
    assert cli(["run", "inspect", str(tmp_path / "nowhere")]) == 2
    assert cli(["run", "list", "--runs-dir", str(tmp_path / "none")]) == 0
    assert DEFAULT_RUNS_DIR.parts[0] == "working"


def test_measures_of_a_finished_run_cover_the_whole_run(tmp_path: Path) -> None:
    """Found on the first run against the live stack: once a run had ended, the measures the
    observer face gave were computed from the last few thousand log entries only."""
    from wardsim_record import MemoryBackend

    fixtures = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"
    host = EngineHost(runs_dir=tmp_path / "runs", record_backend=MemoryBackend())
    face = ControlFace(host, content_dir=fixtures)
    made = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 3})
    assert made["status"] == "ok", made
    assert host.bundle is not None and host.clock is not None
    host.clock.set_horizon(2 * 86400.0)  # two days log more than the recorder keeps
    path = host.bundle.path
    face.handle("start", {"caller": OPERATOR})
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    assert RunBundle(path).summary()["entries"] > 6000  # more than the recorder keeps in memory
    assert host.measures() == RunBundle(path).measures


# Moved from test_review_fixes_engine.py (the reviews of part 2, CHANGES_NEEDED §9, §10, §12)
# when the review files were dissolved into the files of their features.

FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"


def test_a_record_server_that_fails_mid_run_fails_the_run_out_loud_and_grants_no_timer(
    tmp_path: Path, make_host: Any, wait_until: Any
) -> None:
    from wardsim_engine.host import LifecycleError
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
    host = make_host(runs_dir=tmp_path, record_backend=Refusing())
    events: list[dict[str, object]] = []
    host.add_entry_listener(lambda e: events.append(e.to_dict()))
    host.create_run(settings)
    host.start()
    wait_until(lambda: host.state is not RunState.RUNNING, what="the run ended")
    assert host.state is RunState.FAILED
    failed = [e for e in events if e["payload"].get("event") == "failed"]
    assert failed and "went away" in str(failed[0]["payload"]["reason"])
    assert host.record is not None and host.record.pending() > 0  # kept, not dropped
    with pytest.raises(LifecycleError):  # a failed run grants no timer (R1-18)
        host.set_timer(10_000.0, "probe", "agent-x")
    host.reset()
    assert host.state is RunState.IDLE


def test_reading_the_clock_as_the_run_ends_does_not_deadlock(
    make_host: Any, wait_until: Any
) -> None:
    import threading
    import time

    from wardsim_engine.host import RunSettings
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_contracts import RunState

    host = make_host()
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
    # A deadlock would leave the run short of COMPLETED, and this waiting until its ceiling.
    wait_until(lambda: host.state is RunState.COMPLETED, timeout=60, what="the run completed")
    readers[0].join(timeout=5)
    assert not readers[0].is_alive()


def test_stop_answers_at_once_and_the_bundle_closes_after(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, make_host: Any, wait_until: Any
) -> None:
    import threading

    import wardsim_kernel.view as view_module
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_record import MemoryBackend

    real, building, release = view_module.build, threading.Event(), threading.Event()

    def held(bundle, **kwargs):  # type: ignore[no-untyped-def]
        building.set()
        release.wait(120)  # as a long run's index takes: until the test lets it go
        return real(bundle, **kwargs)

    monkeypatch.setattr(view_module, "build", held)
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5}))
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = make_host(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings)
    path = host.bundle.path if host.bundle else None
    host.start()
    host.stop()  # had it waited for the index, it would still be waiting: the build is held
    assert host.bundle is not None  # still closing
    building.wait(120)
    assert host.bundle is not None  # the index is being built behind the answer
    release.set()
    wait_until(lambda: host.bundle is None, what="the bundle closed")
    assert path is not None
    assert (path / "measures.json").is_file() and (path / "view" / "index.json").is_file()
    assert len(list(path.glob("*.parquet"))) <= 1


def test_a_new_run_begins_with_an_empty_record_server(tmp_path: Path, make_host: Any) -> None:
    from wardsim_record import MemoryBackend

    backend = MemoryBackend()
    host = make_host(runs_dir=tmp_path, record_backend=backend)
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    host.create_run(settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5})))
    backend.store[("Patient", "from-the-last-run")] = {"resourceType": "Patient", "id": "x"}
    host.reset()
    host.create_run(settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 6})))
    assert ("Patient", "from-the-last-run") not in backend.store
    assert backend.store  # the new run's hospital is there
    # And a run made without a manifest (R1-5).
    host.reset()
    backend.store[("Patient", "from-the-last-run")] = {"resourceType": "Patient", "id": "x"}
    host.create_run()
    assert ("Patient", "from-the-last-run") not in backend.store


def test_a_record_server_that_cannot_be_emptied_makes_no_run(tmp_path: Path) -> None:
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


def test_asking_for_one_log_entry_reads_only_as_far_as_that(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, make_host: Any, wait_until: Any
) -> None:
    from wardsim_engine.observer import ObserverFace
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_kernel import RunBundle
    from wardsim_record import MemoryBackend

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5, "length": "1d"}))
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = make_host(runs_dir=tmp_path, record_backend=MemoryBackend())
    run_id = host.create_run(settings)
    host.start()
    wait_until(lambda: host.state.value == "COMPLETED" and not host.bundle, what="run ended")
    host.close()  # nothing of the run is still reading its log when the count begins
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
