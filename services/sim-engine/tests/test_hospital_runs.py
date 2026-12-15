# SPDX-License-Identifier: Apache-2.0
"""A run of the full-hospital engine leaves a bundle, and the database holds only the run list
(phase H6)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from wardsim_engine.cli import DEFAULT_RUNS_DIR
from wardsim_engine.cli import main as cli
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_engine.runlist import RunList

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
    deadline = time.monotonic() + 5
    # Completed, and the bundle closed: the state changes a moment before the bundle is finished.
    while (host.state.value != "COMPLETED" or host.bundle is not None) and (
        time.monotonic() < deadline
    ):
        time.sleep(0.01)
    assert host.state.value == "COMPLETED" and host.bundle is None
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
    assert host.bundle is not None
    path = host.bundle.path
    face.handle("start", {"caller": OPERATOR})
    deadline = time.monotonic() + 120
    while (host.state.value != "COMPLETED" or host.bundle is not None) and time.monotonic() < (
        deadline
    ):
        time.sleep(0.05)
    assert host.state.value == "COMPLETED"
    assert RunBundle(path).summary()["entries"] > 6000  # more than the recorder keeps in memory
    assert host.measures() == RunBundle(path).measures
