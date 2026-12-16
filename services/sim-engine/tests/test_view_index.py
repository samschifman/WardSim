# SPDX-License-Identifier: Apache-2.0
"""The view index (H45): a finished run opened at any moment, from files built from its log."""

from __future__ import annotations

import json
import random
import shutil
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.cli import main as cli
from wardsim_engine.control import ControlFace, settings_from_manifest
from wardsim_engine.host import EngineHost
from wardsim_kernel.history import rough_state_at
from wardsim_kernel.view import VIEW, View, build
from wardsim_testing import wait_until

from wardsim_content import ContentLibrary
from wardsim_kernel import BundleError, RunBundle

OPERATOR = {"id": "sam", "role": "operator"}
FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)


def finished_run(tmp: Path, days: int) -> Path:
    content = tmp / "content"
    shutil.copytree(FIXTURES, content, dirs_exist_ok=True)
    manifest = content / "runs" / "fixture.yaml"
    manifest.write_text(
        (FIXTURES / "runs" / "fixture.yaml")
        .read_text()
        .replace("length: 7d", f"length: {days}d")
        .replace("disruptions: [fixture-rush]", "")
    )
    host = EngineHost(runs_dir=tmp / "runs")
    face = ControlFace(host, content_dir=content)
    made = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 3})
    assert made["status"] == "ok"
    assert host.bundle is not None
    bundle = host.bundle.path
    face.handle("start", {"caller": OPERATOR})
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    assert host.state.value == "COMPLETED"
    return Path(bundle)


@pytest.fixture(scope="module")
def two_days(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return finished_run(tmp_path_factory.mktemp("two"), 2)


def files(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*.json"))}


def test_a_run_closes_with_its_index_and_rebuilding_it_gives_the_same_bytes(
    two_days: Path,
) -> None:
    view = two_days / VIEW
    first = files(view)
    assert "index.json" in first and any(k.startswith("keys/") for k in first)
    shutil.rmtree(view)  # deleting it loses nothing
    assert cli(["run", "index", str(two_days)]) == 0
    assert files(view) == first


def test_the_state_at_any_moment_equals_replaying_the_log_from_the_start(
    two_days: Path,
) -> None:
    entries = [e.to_dict() for e in RunBundle(two_days).log()]
    view = View(two_days / VIEW)
    last = int(entries[-1]["seq"])
    pick = random.Random(45)
    moments = sorted(pick.randint(1, last) for _ in range(100))
    for seq in moments:
        truth, record = view.state_at(seq)
        expected_truth, expected_record = rough_state_at(entries, seq, present_only=True)
        expected_truth = {k: v for k, v in expected_truth.items() if v}
        assert {k: v for k, v in truth.items() if v} == expected_truth, seq
        assert record == expected_record, seq


def test_one_patients_whole_history_comes_from_the_files_its_lookup_names(
    two_days: Path,
) -> None:
    entries = [e.to_dict() for e in RunBundle(two_days).log()]
    involved = [e for e in entries if (e["payload"].get("involves") or {}).get("subject")]
    subject = str(involved[len(involved) // 2]["payload"]["involves"]["subject"])
    expected = [e["seq"] for e in involved if e["payload"]["involves"]["subject"] == subject]
    view = View(two_days / VIEW)
    found = view.history("subject", subject)
    # The log's own entries about them, and the record writes about them, which the index adds.
    assert [e["seq"] for e in found if e["kind"] != "record"] == expected
    assert all(e["payload"]["involves"]["subject"] == subject for e in found)
    person = next(
        p for e in entries for p in (e["payload"].get("involves") or {}).get("people", [])
    )
    expected_person = [
        e["seq"]
        for e in entries
        if person in (e["payload"].get("involves") or {}).get("people", [])
    ]
    theirs = view.history("people", person)
    assert [e["seq"] for e in theirs if e["kind"] != "record"] == expected_person
    # And what the record says of them, which the index adds (A8).
    assert any(e["kind"] == "record" for e in theirs)


def test_the_index_grows_with_the_run_and_not_faster(two_days: Path, tmp_path: Path) -> None:
    four = finished_run(tmp_path, 4)

    def size(bundle: Path) -> int:
        return sum(len(b) for b in files(bundle / VIEW).values())

    assert size(four) <= 2.3 * size(two_days)


def test_a_bundle_from_before_the_log_said_what_each_entry_involves_is_refused(
    two_days: Path, tmp_path: Path
) -> None:
    old = tmp_path / "old"
    shutil.copytree(two_days, old)
    manifest = json.loads((old / "manifest.json").read_text())
    manifest["logFormat"] = 1
    (old / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(BundleError, match="format 1"):
        build(old)
    assert cli(["run", "index", str(old)]) == 2


def test_the_catalogue_names_each_place_with_its_record_reference(two_days: Path) -> None:
    catalogue: dict[str, Any] = json.loads((two_days / VIEW / "catalogue.json").read_text())
    assert catalogue["units"] and catalogue["places"]
    for place in catalogue["places"]:
        assert place["ref"] == "Location/" + place["id"].replace("/", "-")


def test_the_files_match_the_contract(two_days: Path) -> None:
    from wardsim_contracts.view_index import ViewCatalogue, ViewIndex, ViewKey, ViewSeries

    view = two_days / VIEW
    index = ViewIndex.model_validate_json((view / "index.json").read_text())
    assert index.format == 2
    for hour in index.keys[:3]:
        ViewKey.model_validate_json((view / "keys" / f"{hour}.json").read_text())
    ViewSeries.model_validate_json((view / "series.json").read_text())
    ViewCatalogue.model_validate_json((view / "catalogue.json").read_text())


def test_the_overview_strips_are_resolved_by_the_engine_and_counted_by_the_index(
    two_days: Path,
) -> None:
    strips = json.loads((two_days / "strips.json").read_text())
    layout = json.loads((two_days / "layout.json").read_text())
    assert [s["label"] for s in strips] == [s["label"] for s in layout["strips"]]
    series = json.loads((two_days / VIEW / "series.json").read_text())
    steps = len(series["behind"])
    assert [s["label"] for s in series["strips"]] == [s["label"] for s in strips]
    assert all(len(s["values"]) == steps for s in series["strips"])
    assert len(series["activity"]) == len(series["agents"]) == len(series["shifts"]) == steps
    assert sum(series["activity"]) > 1000


# ------------------------------------------------ after the review of part 2 (A4)


def test_a4_a_log_cut_short_at_its_last_line_is_indexed_and_says_so(
    two_days: Path, tmp_path: Path
) -> None:
    bundle = tmp_path / "crashed"
    shutil.copytree(two_days, bundle)
    log = bundle / "log.ndjson"
    text = log.read_text()
    log.write_text(text + '{"seq": 999999999, "simTime": 1')  # the crash, mid-write
    summary = build(bundle)
    assert summary["tornLastLine"] == len(text.splitlines()) + 1
    assert (bundle / VIEW / "index.json").is_file()


def test_a4_a_damaged_log_leaves_the_index_that_was_there(two_days: Path, tmp_path: Path) -> None:
    bundle = tmp_path / "damaged"
    shutil.copytree(two_days, bundle)
    before = files(bundle / VIEW)
    log = bundle / "log.ndjson"
    lines = log.read_text().splitlines()
    lines[10] = lines[10][:20]
    log.write_text("\n".join(lines) + "\n")
    with pytest.raises(BundleError, match="line 11"):
        build(bundle)
    assert files(bundle / VIEW) == before
    assert not (bundle / f"{VIEW}.building").exists()


def test_a2_a_run_from_a_snapshot_is_indexed_from_the_hospital_it_started_with(
    tmp_path: Path,
) -> None:
    from datetime import datetime, timedelta

    from wardsim_engine.control import settings_from_manifest
    from wardsim_engine.snapshots import calendar_end
    from wardsim_engine.warmup import UNATTENDED, run_warm_up

    from wardsim_content import ContentLibrary
    from wardsim_record import MemoryBackend

    fixtures = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"
    base = ContentLibrary(fixtures).run_manifest("fixture")
    warm = base.model_copy(update={"disruptions": (), "seed": 5, "length": "2d"})
    snapshot, _ = run_warm_up(settings_from_manifest(fixtures, warm))
    after = base.model_copy(
        update={"disruptions": (), "seed": 5, "length": "6h", "start": calendar_end(snapshot)}
    )
    settings = settings_from_manifest(fixtures, after, snapshot=snapshot)
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings)
    path = host.bundle.path if host.bundle else None
    host.start()
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    assert path is not None
    view = View(path / VIEW)
    origin = float(snapshot["simTime"])
    assert view.index["keys"][0] == int(origin // 3600)
    truth = view.truth_at(view.index["span"]["firstSeq"])
    places = {e["id"] for e in snapshot["truth"]["entities"]["place"]}
    assert places and places <= set(truth.get("place", {}))  # there from the first moment
    # Simulated time 0 is the warm-up's start: the calendar does not count the warm-up twice.
    zero = datetime.fromisoformat(view.index["start"])
    assert zero + timedelta(seconds=origin) == after.start


# Moved from test_review_fixes_engine.py (the reviews of part 2, CHANGES_NEEDED §9, §10, §12)
# when the review files were dissolved into the files of their features.


def _fixture_settings(seed: int = 5, **update):  # type: ignore[no-untyped-def]
    """The test hospital's run settings, with nobody attached, changed by ``update``."""
    from wardsim_engine.warmup import UNATTENDED

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": seed}))
    return type(settings)(**{**settings.__dict__, "clock": UNATTENDED, **update})


def test_stop_then_reset_builds_the_index_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import threading

    import wardsim_kernel.view as view_module
    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    real, calls, lock, reset = view_module.build, [], threading.Lock(), threading.Event()

    def counted(bundle, **kwargs):  # type: ignore[no-untyped-def]
        with lock:
            calls.append(bundle)
        reset.wait(120)  # the first build is under way while the reset is asked for
        return real(bundle, **kwargs)

    monkeypatch.setattr(view_module, "build", counted)
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(_fixture_settings(length_seconds=30 * 86400.0))
    host.start()
    host.stop()
    host.reset()
    reset.set()
    # Closing the host waits for every thread it started; a second build would be one of them.
    host.close()
    assert len(calls) == 1
