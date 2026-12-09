# SPDX-License-Identifier: Apache-2.0
"""Recorder, run bundle, snapshots and determinism (phase H6).

The kernel knows no hospital, so these tests use a made-up world: jobs arrive at random
intervals, take a random time, and finish.
"""

from __future__ import annotations

import json
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

import pytest
from wardsim_kernel.kernel import check_replayable
from wardsim_kernel.testing import FakeWall
from wardsim_kernel.truth import create, update

from wardsim_kernel import (
    BundleError,
    ClockSettings,
    Entity,
    EntryKind,
    Kernel,
    PackageRef,
    Provenance,
    RunBundle,
    SnapshotError,
    Visibility,
    diff_logs,
)

HORIZON = 6 * 3600.0
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)


@dataclass(frozen=True)
class Job(Entity):
    kind: ClassVar[str] = "job"
    status: str = "waiting"
    owner: str | None = None
    arrived: float = 0.0
    finished: float | None = None


def install_world(kernel: Kernel) -> None:
    """A tiny world written the way world logic must be: events as data, state in the store."""
    kernel.truth.register(Job)

    def arrive(payload: dict[str, Any]) -> None:
        n = int(payload["n"])
        job = f"job-{n}"
        kernel.truth.submit(create(Job(job, arrived=kernel.clock.now), actor="arrivals"))
        took = 60.0 + 3000.0 * kernel.randomness.uniform("job", job, "duration")
        kernel.clock.schedule_event(took, "world.finish", {"job": job})
        gap = 30.0 + 900.0 * kernel.randomness.uniform("arrivals", n, "gap")
        kernel.clock.schedule_event(gap, "world.arrive", {"n": n + 1})

    def finish(payload: dict[str, Any]) -> None:
        kernel.truth.submit(
            update("job", payload["job"], status="done", finished=kernel.clock.now, actor="worker")
        )

    kernel.clock.register_handler("world.arrive", arrive)
    kernel.clock.register_handler("world.finish", finish)


def provenance(run_id: str, seed: int, parameters: dict[str, Any] | None = None) -> Provenance:
    return Provenance(
        run_id=run_id,
        seed=seed,
        seed_drawn=False,
        manifest={"hospital": "fixture", "lengthSeconds": HORIZON},
        packages=(PackageRef("hospital", "fixture", "1", "abc123"),),
        vocabularies={"services": "1"},
        engine_version="0.6.0",
    )


def run(tmp: Path, name: str, seed: int = 11) -> RunBundle:
    bundle = RunBundle.create(tmp / name, provenance(name, seed), {"job.duration.max": 3060})
    kernel = Kernel(seed, clock_settings=NO_AGENTS, wall=FakeWall(), sink=bundle)
    install_world(kernel)
    kernel.record_run_event("started")
    kernel.clock.schedule_event(0.0, "world.arrive", {"n": 0})
    kernel.clock.set_horizon(HORIZON)
    kernel.run_to_end()
    kernel.record_run_event("finished")
    bundle.close()
    return bundle


# ------------------------------------------------------------------ determinism


def test_two_runs_from_identical_inputs_produce_identical_logs(tmp_path: Path) -> None:
    a, b = run(tmp_path, "a"), run(tmp_path, "b")
    result = diff_logs(a, b)
    assert result["identical"] is True and result["entries"] > 50
    # ...and it is not vacuous: wall time differs, and another seed gives another run.
    assert [e.comparable() for e in a.log()] == [e.comparable() for e in b.log()]
    other = diff_logs(a, run(tmp_path, "c", seed=12))
    assert other["identical"] is False and other["reason"] in {
        "entries differ",
        "one log is longer",
    }


def test_every_entry_carries_the_eight_fields_and_a_stated_visibility(tmp_path: Path) -> None:
    entries = list(run(tmp_path, "a").log())
    assert [e.seq for e in entries] == list(range(1, len(entries) + 1))
    assert all(e.sim_time <= HORIZON for e in entries)
    assert sorted(e.sim_time for e in entries) == [e.sim_time for e in entries]
    truth = [e for e in entries if e.kind is EntryKind.TRUTH]
    assert truth and all(e.visibility is Visibility.INTERNAL for e in truth)
    assert {e.actor for e in truth} == {"arrivals", "worker"}
    done = next(e for e in truth if e.payload["change"] == "update")
    assert (
        done.payload["before"]["status"] == "waiting" and done.payload["after"]["status"] == "done"
    )
    assert {"seq", "simTime", "wallTime", "kind", "visibility", "actor", "cause", "payload"} == set(
        entries[0].to_dict()
    )


def test_visibility_has_no_default(tmp_path: Path) -> None:
    kernel = Kernel(1)
    with pytest.raises(TypeError):
        kernel.recorder.record(EntryKind.MESSAGE, {})  # type: ignore[call-arg]


def test_the_recorder_keeps_a_tail_in_memory_for_live_readers() -> None:
    kernel = Kernel(1)
    for i in range(10):
        kernel.recorder.record(EntryKind.MESSAGE, {"i": i}, visibility=Visibility.OBSERVABLE)
    assert [e.payload["i"] for e in kernel.recorder.tail(since_seq=7)] == [7, 8, 9]
    assert len(kernel.recorder.tail(limit=4)) == 4
    heard: list[int] = []
    kernel.recorder.subscribe(lambda e: heard.append(e.seq))
    kernel.recorder.record(EntryKind.MESSAGE, {}, visibility=Visibility.INTERNAL, cause=3)
    assert heard == [11]


# ----------------------------------------------------------------------- bundle


def test_a_bundle_survives_being_zipped_moved_and_read_elsewhere(tmp_path: Path) -> None:
    original = run(tmp_path, "a")
    before = [e.comparable() for e in original.log()]
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for path in sorted(original.path.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(original.path))
    shutil.rmtree(original.path)
    elsewhere = tmp_path / "another-machine" / "run"
    with zipfile.ZipFile(archive) as z:
        z.extractall(elsewhere)

    moved = RunBundle(elsewhere)
    assert [e.comparable() for e in moved.log()] == before
    assert moved.provenance.seed == 11
    assert moved.provenance.packages[0].hash == "abc123"
    assert moved.parameters == {"job.duration.max": 3060}


def test_the_bundle_records_what_the_run_was_made_from(tmp_path: Path) -> None:
    bundle = run(tmp_path, "a")
    prov = bundle.provenance
    assert prov.manifest == {"hospital": "fixture", "lengthSeconds": HORIZON}
    assert prov.vocabularies == {"services": "1"} and prov.engine_version == "0.6.0"
    assert len(prov.resolved_parameters_hash) == 64  # computed from the resolved set
    summary = bundle.summary()
    assert summary["entries"] == len(list(bundle.log()))
    assert summary["entriesByKind"]["truth"] > 0 and summary["lastSimTime"] == HORIZON
    with pytest.raises(BundleError, match="already exists"):
        RunBundle.create(bundle.path, provenance("a", 11))


def test_a_replay_against_a_different_resolved_parameter_set_is_refused(tmp_path: Path) -> None:
    bundle = run(tmp_path, "a")
    same = bundle.provenance
    check_replayable(bundle, same)
    changed = Provenance(**{**same.__dict__, "resolved_parameters_hash": "0" * 64})
    with pytest.raises(BundleError, match="different seed or resolved parameter set"):
        check_replayable(bundle, changed)
    with pytest.raises(BundleError):
        check_replayable(bundle, Provenance(**{**same.__dict__, "seed": 99}))


def test_the_log_is_also_written_as_parquet_when_the_run_ends(tmp_path: Path) -> None:
    pq = pytest.importorskip("pyarrow.parquet")
    bundle = run(tmp_path, "a")
    table = pq.read_table(bundle.path / "log.parquet")
    assert table.num_rows == len(list(bundle.log()))
    assert json.loads(table.column("payload")[0].as_py()) == next(bundle.log()).payload


def test_a_damaged_log_is_reported_not_silently_read(tmp_path: Path) -> None:
    bundle = run(tmp_path, "a")
    with (bundle.path / "log.ndjson").open("a") as fh:
        fh.write('{"seq": 9999, "truncat\n')
    with pytest.raises(BundleError, match="damaged"):
        list(bundle.log())
    with pytest.raises(BundleError, match="not a run bundle"):
        _ = RunBundle(tmp_path / "nothing-here").provenance


# -------------------------------------------------------------------- snapshots


def test_a_snapshot_taken_mid_run_and_loaded_into_a_fresh_kernel_reaches_the_same_end(
    tmp_path: Path,
) -> None:
    # The reference: one uninterrupted run.
    whole = run(tmp_path, "whole")
    reference = [e.comparable() for e in whole.log() if e.kind is EntryKind.TRUTH]

    # The same run, stopped half way and snapshotted...
    first_half = RunBundle.create(tmp_path / "first", provenance("first", 11))
    kernel = Kernel(11, clock_settings=NO_AGENTS, wall=FakeWall(), sink=first_half)
    install_world(kernel)
    kernel.record_run_event("started")
    kernel.clock.schedule_event(0.0, "world.arrive", {"n": 0})
    kernel.clock.set_horizon(HORIZON)
    while kernel.clock.now < HORIZON / 2:
        kernel.clock.tick()
    while kernel.clock.tick() and kernel.clock.now == kernel.clock.pending_events()[0].time:
        pass  # finish the instant in hand so nothing is half done
    snapshot = json.loads(json.dumps(kernel.snapshot(first_half.provenance)))
    first_half.write_snapshot("midway", snapshot)
    taken_at, jobs_then = kernel.clock.now, len(kernel.truth)
    first_half.close()
    assert first_half.snapshots() == ["midway"]

    # ...and continued in a "fresh process": a new kernel that knows only the snapshot.
    stored = first_half.read_snapshot("midway")
    second_half = RunBundle.create(tmp_path / "second", provenance("second", 11))
    resumed = Kernel.from_snapshot(
        stored, clock_settings=NO_AGENTS, wall=FakeWall(), sink=second_half
    )
    install_world(resumed)
    resumed.restore(stored)
    assert resumed.clock.now == taken_at and len(resumed.truth) == jobs_then
    resumed.run_to_end()
    second_half.close()

    stitched = [e.comparable() for e in first_half.log() if e.kind is EntryKind.TRUTH] + [
        e.comparable() for e in second_half.log() if e.kind is EntryKind.TRUTH
    ]
    for entry in stitched + reference:
        del entry["seq"]  # the two halves number their clock entries separately
    assert stitched == reference
    end_state = {j.id: (j.status, j.finished) for j in resumed.truth.all(Job)}
    assert len(end_state) > jobs_then
    assert stored["provenance"]["runId"] == "first"


def test_a_snapshot_is_refused_while_a_plain_callback_is_pending() -> None:
    kernel = Kernel(1, wall=FakeWall())
    kernel.clock.schedule(10.0, lambda: None)
    with pytest.raises(SnapshotError, match="plain callback"):
        kernel.snapshot()


def test_a_snapshot_under_another_seed_or_format_is_refused() -> None:
    kernel = Kernel(1, wall=FakeWall())
    install_world(kernel)
    snap = kernel.snapshot()
    other = Kernel(2, wall=FakeWall())
    install_world(other)
    with pytest.raises(SnapshotError, match="different seed"):
        other.restore(snap)
    with pytest.raises(SnapshotError, match="format"):
        kernel.restore({**snap, "format": 99})
