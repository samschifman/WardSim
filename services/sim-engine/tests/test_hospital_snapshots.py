# SPDX-License-Identifier: Apache-2.0
"""Starting full: a warm-up run, its snapshot, and runs that begin from it (phase H19)."""

from __future__ import annotations

import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.cli import main_run
from wardsim_engine.control import ControlFace, settings_from_manifest
from wardsim_engine.host import EngineHost
from wardsim_engine.replay import replay
from wardsim_engine.snapshots import (
    START,
    SnapshotRefused,
    SnapshotStore,
    calendar_end,
    compare,
    snapshot_hash,
)
from wardsim_engine.warmup import run_warm_up
from wardsim_testing import wait_until

from wardsim_content import ContentLibrary, RunManifest
from wardsim_kernel import RunBundle
from wardsim_record import MemoryBackend
from wardsim_world import Case, Patient, Place, StepState

FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"
OPERATOR = {"id": "sam", "role": "operator"}
START_DATE = datetime(2027, 3, 1, tzinfo=UTC)
DAY = 86400.0


def manifest(**changes: Any) -> RunManifest:
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    return base.model_copy(update={"disruptions": (), "seed": 5, **changes})


def warm_up(
    content: Path = FIXTURES, runs_dir: Path | None = None, **changes: Any
) -> dict[str, Any]:
    settings = settings_from_manifest(content, manifest(length="3d", **changes))
    snapshot, _ = run_warm_up(settings, runs_dir=runs_dir)
    return snapshot


def after(snapshot: dict[str, Any], **changes: Any) -> RunManifest:
    """A manifest for a two-day run that starts when the snapshot was taken."""
    return manifest(length="2d", start=calendar_end(snapshot), **changes)


def run(
    settings: Any, runs_dir: Path | None = None
) -> tuple[EngineHost, MemoryBackend, list[dict[str, Any]]]:
    backend = MemoryBackend()
    host = EngineHost(runs_dir=runs_dir, record_backend=backend)
    entries: list[dict[str, Any]] = []
    host.add_entry_listener(lambda e: entries.append(e.to_dict()))
    host.create_run(settings)
    return host, backend, entries


def finish(host: EngineHost) -> None:
    host.start()
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)


def world_log(entries: list[dict[str, Any]]) -> list[tuple[Any, ...]]:
    return [
        (e["simTime"], e["kind"], repr(e["payload"]))
        for e in entries
        if e["kind"] in ("truth", "record")
    ]


@pytest.fixture(scope="module")
def snapshot() -> dict[str, Any]:
    return warm_up()


# ================================================================== the warm-up


def test_a_warm_up_ends_with_a_snapshot_of_a_hospital_that_is_in_use(
    snapshot: dict[str, Any],
) -> None:
    assert snapshot["simTime"] == 3 * DAY
    assert calendar_end(snapshot) == START_DATE + timedelta(days=3)
    entities = snapshot["truth"]["entities"]
    # Only who is still in the building: the departed left memory once in the log (H27).
    assert entities["patient"] and all(p["status"] != "departed" for p in entities["patient"])
    assert len(entities["patient"]) < 60
    assert any(p["status"] == "held" for p in entities["place"])  # somebody is in the building
    made_from = snapshot["provenance"]
    assert {p["id"] for p in made_from["packages"]} == {"fixture-a", "fixture-pop", "fixture-plain"}
    assert made_from["seed"] == 5 and set(made_from["vocabularies"]) >= {"services", "needs"}
    assert "runId" not in made_from and snapshot["producedBy"].startswith("run-")


def test_running_the_warm_up_again_reproduces_the_snapshot(snapshot: dict[str, Any]) -> None:
    again = warm_up()
    assert again["producedBy"] != snapshot["producedBy"]
    assert snapshot_hash(again) == snapshot_hash(snapshot)
    assert snapshot_hash(warm_up(seed=6)) != snapshot_hash(snapshot)


def test_the_warm_up_bundle_keeps_its_snapshot(tmp_path: Path) -> None:
    snapshot = warm_up(runs_dir=tmp_path)
    (bundle_dir,) = tmp_path.iterdir()
    bundle = RunBundle(bundle_dir)
    assert bundle.snapshots() == ["end"]
    assert snapshot_hash(bundle.read_snapshot("end")) == snapshot_hash(snapshot)
    events = [e.payload.get("event") for e in bundle.log() if e.kind.value == "run"]
    assert "snapshot_taken" in events


# ============================================================ starting from it


def test_a_run_from_a_snapshot_starts_full_and_consistent(snapshot: dict[str, Any]) -> None:
    settings = settings_from_manifest(FIXTURES, after(snapshot), snapshot=snapshot)
    host, backend, _ = run(settings)
    world, clock = host.world, host.clock
    assert world is not None and clock is not None
    assert clock.now == 3 * DAY  # simulated time carries on
    assert host.sim_datetime() == START_DATE + timedelta(days=3)
    truth = world.truth
    held = [p for p in truth.all(Place) if p.status == "held"]
    assert held
    # Every held place is held by a case that is still open, and every open case's held places
    # are held: occupancy and work in flight agree from the first simulated minute.
    open_cases = {c.id for c in truth.all(Case) if c.status == "active"}
    assert {p.owner for p in held} <= open_cases
    waiting = [s for s in truth.all(StepState) if s.status in ("ready", "queued", "running")]
    assert {s.case for s in waiting} <= open_cases
    in_building = [p for p in truth.all(Patient) if p.status != "departed"]
    assert in_building and {p.id for p in in_building} >= {
        truth.require(Case, c).subject for c in {p.owner for p in held}
    }
    # The record this run's server holds is the whole record as it stood, from the start.
    types = {kind for kind, _ in backend.store}
    assert {"Location", "Practitioner", "Patient"} <= types
    assert len(backend.store) == len(host.record)  # type: ignore[arg-type]
    host.reset()
    host.close()


def test_measures_know_the_run_did_not_start_empty(snapshot: dict[str, Any]) -> None:
    settings = settings_from_manifest(FIXTURES, after(snapshot), snapshot=snapshot)
    host, _, _ = run(settings)
    world = host.world
    assert world is not None
    held = sum(1 for p in world.truth.all(Place) if p.status == "held")
    measures = host.measures()
    occupancy = [
        m["in_use"]["max"]
        for unit in measures.values()
        for m in unit.values()
        if m["form"] == "occupancy"
    ]
    assert occupancy and sum(occupancy) >= held > 0  # nothing has happened yet; it is not zero
    host.reset()
    host.close()


def test_the_same_snapshot_and_seed_give_the_same_run(snapshot: dict[str, Any]) -> None:
    logs = []
    for _ in range(2):
        settings = settings_from_manifest(FIXTURES, after(snapshot, seed=9), snapshot=snapshot)
        host, _, entries = run(settings)
        finish(host)
        logs.append(world_log(entries))
    assert logs[0] == logs[1] and len(logs[0]) > 500
    other = settings_from_manifest(FIXTURES, after(snapshot, seed=10), snapshot=snapshot)
    host, _, entries = run(other)
    finish(host)
    assert world_log(entries) != logs[0]  # another seed: the same start, a different continuation


def test_the_bundle_records_where_the_run_began(snapshot: dict[str, Any], tmp_path: Path) -> None:
    settings = settings_from_manifest(FIXTURES, after(snapshot), snapshot=snapshot)
    host, _, _ = run(settings, tmp_path)
    bundle_path = host.bundle.path  # type: ignore[union-attr]
    finish(host)
    bundle = RunBundle(bundle_path)
    began = bundle.provenance.started_from
    assert began is not None
    assert began["hash"] == snapshot_hash(snapshot) and began["simTime"] == 3 * DAY
    assert began["producedBy"] == snapshot["producedBy"] and began["differences"] == {}
    assert snapshot_hash(bundle.read_snapshot(START)) == snapshot_hash(snapshot)
    assert bundle.measures  # measured over the two days it ran


def test_a_run_must_start_when_its_snapshot_was_taken(snapshot: dict[str, Any]) -> None:
    wrong = manifest(length="2d", start=START_DATE)
    with pytest.raises(ValueError, match="a run from it starts then"):
        settings_from_manifest(FIXTURES, wrong, snapshot=snapshot)


# ============================================================== compatibility


def copy_content(tmp_path: Path) -> Path:
    target = tmp_path / "content"
    shutil.copytree(FIXTURES, target)
    return target


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert old in text, (path, old)
    path.write_text(text.replace(old, new, 1))


def test_a_snapshot_is_refused_under_another_hospital(snapshot: dict[str, Any]) -> None:
    other = after(snapshot).model_copy(
        update={"hospital": manifest().hospital.model_copy(update={"id": "fixture-b"})}
    )
    with pytest.raises(SnapshotRefused, match="only loaded into the hospital it was taken in"):
        settings_from_manifest(FIXTURES, other, snapshot=snapshot)


def test_a_snapshot_is_refused_under_a_changed_hospital_package(
    snapshot: dict[str, Any], tmp_path: Path
) -> None:
    content = copy_content(tmp_path)
    hospital = content / "hospitals" / "fixture-a" / "package.yaml"
    # A value, not a comment: a comment is not part of a package's identity (decision 395).
    hospital.write_text(hospital.read_text().replace('version: "1"', 'version: "1.1"'))
    with pytest.raises(SnapshotRefused, match="Run the warm-up again"):
        settings_from_manifest(content, after(snapshot), snapshot=snapshot)


def test_a_snapshot_is_refused_under_another_vocabulary_version(snapshot: dict[str, Any]) -> None:
    library = ContentLibrary(FIXTURES)
    settings = settings_from_manifest(FIXTURES, manifest())
    vocabularies = {**(settings.vocabularies or {}), "services": "999"}
    with pytest.raises(SnapshotRefused, match="vocabulary versions"):
        compare(snapshot, settings.packages, vocabularies)
    assert library.vocabularies()  # the real ones still load


def test_a_snapshot_loads_under_another_population_and_the_bundle_records_both(
    snapshot: dict[str, Any], tmp_path: Path
) -> None:
    content = copy_content(tmp_path)
    edit(
        content / "populations" / "fixture-pop" / "parameters.yaml",
        "value: {dist: fixed, value: 60, unit: per_day}",
        "value: {dist: fixed, value: 240, unit: per_day}",
    )
    one_day = manifest(length="1d", start=calendar_end(snapshot))
    settings = settings_from_manifest(content, one_day, snapshot=snapshot)
    host, _, entries = run(settings, tmp_path / "runs")
    world = host.world
    assert world is not None
    before = {p.id: p for p in world.truth.all(Patient)}
    bundle_path = host.bundle.path  # type: ignore[union-attr]
    finish(host)
    patients = world.truth.all(Patient)
    # Those who were in the building kept the course they were drawn.
    for patient in patients:
        if patient.id in before:
            assert (patient.journey, patient.acuity, patient.needs, patient.durations) == (
                before[patient.id].journey,
                before[patient.id].acuity,
                before[patient.id].needs,
                before[patient.id].durations,
            )
    # The new population governs who arrives: four times as many a day as before.
    new = [p for p in patients if p.id not in before]
    assert len(new) > 2 * 60 and len(before) < 3 * 100
    assert len({p.id for p in patients}) == len(patients)
    began = RunBundle(bundle_path).provenance.started_from
    assert began is not None
    difference = began["differences"]["population"]
    assert difference["from"]["hash"] != difference["to"]["hash"]
    assert "governs who arrives" in difference["effect"]
    packages = {p.kind: p.hash for p in RunBundle(bundle_path).provenance.packages}
    assert packages["population"] == difference["to"]["hash"]
    loaded = [e for e in entries if e["payload"].get("event") == "loaded_snapshot"]
    assert loaded and "population" in loaded[0]["payload"]["differences"]


def test_a_snapshot_loads_under_another_behaviour_and_says_so(
    snapshot: dict[str, Any], tmp_path: Path
) -> None:
    content = copy_content(tmp_path)
    package = content / "behaviours" / "fixture-plain" / "package.yaml"
    package.write_text(package.read_text().replace('version: "1"', 'version: "1.1"'))
    settings = settings_from_manifest(content, after(snapshot), snapshot=snapshot)
    host, _, _ = run(settings, tmp_path / "runs")
    began = RunBundle(host.bundle.path).provenance.started_from  # type: ignore[union-attr]
    assert began is not None and began["differences"]["behaviour"]["pluginStateDropped"] == []
    host.reset()
    host.close()


# ============================================== by name, inline, and replayed


def test_a_manifest_names_its_snapshot_and_the_command_makes_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    content, snapshots, runs = copy_content(tmp_path), tmp_path / "snapshots", tmp_path / "runs"
    (content / "runs" / "warm.yaml").write_text(
        (content / "runs" / "fixture.yaml")
        .read_text()
        .replace("run: fixture", "run: warm\nseed: 5")
        .replace("length: 7d", "length: 3d")
        .replace("disruptions: [fixture-rush]\n", "")
    )
    (content / "runs" / "busy.yaml").write_text(
        (content / "runs" / "fixture.yaml")
        .read_text()
        .replace("run: fixture", "run: busy\nseed: 9\nsnapshot: warm")
        .replace("length: 7d", "length: 2d")
        .replace("2027-03-01", "2027-03-04")
    )
    rush = content / "disruptions" / "fixture-rush.yaml"
    edit(rush, "rush_day: 3", "rush_day: 1")
    edit(rush, "T+3d6h", "T+1d6h")
    face = ControlFace(EngineHost(runs_dir=runs), content_dir=content, snapshots_dir=snapshots)
    missing = face.handle("run_create", {"caller": OPERATOR, "manifest": "busy"})
    assert missing["status"] == "error" and "wardsim run warmup" in missing["reason"]
    arguments = ["warmup", "warm", "--content-dir", str(content), "--runs-dir", str(runs)]
    assert main_run([*arguments, "--snapshots-dir", str(snapshots)]) == 0
    assert '"snapshot": "warm"' in capsys.readouterr().out
    store = SnapshotStore(snapshots)
    assert store.names() == ["warm"]
    first = snapshot_hash(store.load("warm"))
    # Deleting the snapshot and running the warm-up again reproduces it.
    store.path("warm").unlink()
    assert main_run([*arguments, "--snapshots-dir", str(snapshots)]) == 0
    assert snapshot_hash(store.load("warm")) == first
    host = face.host
    created = face.handle("run_create", {"caller": OPERATOR, "manifest": "busy"})
    assert created["status"] == "ok", created
    bundle_path = host.bundle.path  # type: ignore[union-attr]
    assert host.clock is not None and host.clock.now == 3 * DAY
    finish(host)
    # A disruption in the manifest is timed from the start of this run, not of the warm-up.
    times = [
        e.sim_time
        for e in RunBundle(bundle_path).log()
        if e.kind.value == "truth" and e.payload.get("entityKind") == "demand_factor"
    ]
    assert sorted(set(times)) == [4 * DAY, 4.25 * DAY]
    # And it replays, from the snapshot its own bundle kept, even with the named one gone.
    store.path("warm").unlink()
    outcome = replay(bundle_path, content, runs)
    assert outcome.identical, outcome.to_dict()


def test_a_manifest_may_ask_for_its_own_warm_up(tmp_path: Path) -> None:
    from wardsim_content.schema import WarmUp

    asked = manifest(length="1d", start=START_DATE + timedelta(days=3), warm_up=WarmUp(length="3d"))
    settings = settings_from_manifest(FIXTURES, asked)
    assert settings.snapshot is not None and settings.snapshot_name == "warm-up"
    # The same thing as the separate warm-up: same packages, same seed, same three days.
    assert snapshot_hash(settings.snapshot) == snapshot_hash(warm_up())
    host, _, _ = run(settings, tmp_path)
    assert host.clock is not None and host.clock.now == 3 * DAY
    assert host.sim_datetime() == START_DATE + timedelta(days=3)
    host.reset()
    host.close()


# Moved from test_review_fixes_engine.py (the reviews of part 2, CHANGES_NEEDED §9, §10, §12)
# when the review files were dissolved into the files of their features.


def _fixture_settings(seed: int = 5, **update):  # type: ignore[no-untyped-def]
    """The test hospital's run settings, with nobody attached, changed by ``update``."""
    from wardsim_engine.warmup import UNATTENDED

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": seed}))
    return type(settings)(**{**settings.__dict__, "clock": UNATTENDED, **update})


class _Refusing:
    """A record backend that goes away after a few writes, so the run fails."""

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


def test_after_a_snapshot_the_record_ids_lead_to_the_hospitals_people() -> None:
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


def test_a_failed_warm_up_says_so_at_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import wardsim_engine.warmup as warmup

    monkeypatch.setattr(warmup, "MemoryBackend", _Refusing)
    # Said at once with its cause; had it waited for its limit, the reason would be the limit.
    with pytest.raises(warmup.WarmUpFailed, match="went away"):
        warmup.run_warm_up(_fixture_settings(), runs_dir=tmp_path, timeout=600)
