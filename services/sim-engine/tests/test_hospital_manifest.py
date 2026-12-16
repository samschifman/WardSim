# SPDX-License-Identifier: Apache-2.0
"""Creating a run from a run manifest (phase H8)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from wardsim_content.schema import Books, MemorySection
from wardsim_engine.control import ControlFace, settings_from_manifest
from wardsim_testing import wait_until

from wardsim_content import ContentLibrary, PackageKind
from wardsim_record import MemoryBackend

OPERATOR = {"id": "sam", "role": "operator"}
FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)


@pytest.fixture()
def face(tmp_path: Path, make_host: Any) -> ControlFace:
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    return ControlFace(make_host(runs_dir=tmp_path / "runs"), content_dir=content)


def test_a_run_is_created_from_a_manifest_and_the_bundle_records_what_it_was_made_from(
    face: ControlFace,
) -> None:
    reply = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})
    assert reply["status"] == "ok", reply
    bundle = face.host.bundle
    assert bundle is not None
    prov = bundle.provenance
    library = ContentLibrary(face.content_dir)
    assert {(p.kind, p.id) for p in prov.packages} == {
        ("hospital", "fixture-a"),
        ("population", "fixture-pop"),
        ("behaviour", "fixture-plain"),
    }
    hospital = next(p for p in prov.packages if p.kind == "hospital")
    assert hospital.hash == library.package(PackageKind.HOSPITAL, "fixture-a").hash
    assert prov.vocabularies == {"needs": "1", "points": "1", "roles": "1", "services": "1"}
    assert prov.manifest["run"] == "fixture" and prov.manifest["length"] == "7d"
    assert face.host.read_clock()["simTime"].startswith("2027-03-01T00:00:00")
    assert face.host.clock is not None and face.host.clock.settings.tail_seconds == 0
    face.handle("reset", {"caller": OPERATOR})


def test_an_unseeded_manifest_produces_a_recorded_seed(face: ControlFace) -> None:
    face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})
    assert face.host.bundle is not None
    prov = face.host.bundle.provenance
    assert prov.seed_drawn is True and prov.seed > 0
    assert prov.manifest["seed"] is None  # the manifest is kept as given; the seed used beside it
    face.handle("reset", {"caller": OPERATOR})


def test_a_manifest_naming_a_missing_package_is_refused_before_anything_is_created(
    face: ControlFace,
) -> None:
    shutil.rmtree(face.content_dir / "populations" / "fixture-pop")
    reply = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})
    assert reply["status"] == "error" and reply["code"] == "bad_request"
    assert "there is no population package 'fixture-pop'" in reply["reason"]
    assert face.host.state.value == "IDLE" and face.host.bundle is None
    assert not (face.host.runs_dir or Path()).exists()  # nothing was seeded


def test_a_manifest_whose_packages_do_not_fit_is_refused(face: ControlFace) -> None:
    path = face.content_dir / "hospitals" / "fixture-a" / "hospital.yaml"
    path.write_text(
        path.read_text().replace('  - {service: svc-rest, time: "param:rest-stand-in"}', "")
    )
    path.write_text(path.read_text().replace("stand_ins:\n", "stand_ins: []\n"))
    reply = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})
    assert reply["status"] == "error"
    assert "neither offers nor declares a stand-in" in reply["reason"]
    missing = face.handle("run_create", {"caller": OPERATOR, "manifest": "no-such-run"})
    assert missing["status"] == "error" and "does not exist" in missing["reason"]


def test_a_run_manifest_runs_a_hospital_for_a_week_with_no_agents(face: ControlFace) -> None:

    from wardsim_kernel import EntryKind, History, RunBundle
    from wardsim_world import Patient

    # A seed of its own: with one drawn, the counts below would hold only most of the time
    # (the unseeded manifest has its own test below).
    created = face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 3})
    assert created["status"] == "ok", created
    host = face.host
    assert host.world is not None and len(host.world.truth) > 0  # the hospital was built
    bundle_path = host.bundle.path  # type: ignore[union-attr]
    face.handle("start", {"caller": OPERATOR})
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    assert host.state.value == "COMPLETED"
    assert host.read_clock()["simSeconds"] == 7 * 86400

    entries = list(RunBundle(bundle_path).log())
    # The departed have left memory (H27); the log holds every patient there was.
    patients = History(entries).all(Patient)
    assert len(patients) > 300 and sum(p.status == "departed" for p in patients) > 250
    assert len(host.world.truth.all(Patient)) < 100  # only those still in the building
    assert sum(e.kind is EntryKind.TRUTH for e in entries) > 5000
    # The disruption script named by the manifest fired on day three, at the time it says.
    fired = [e for e in entries if e.kind is EntryKind.DISRUPTION]
    assert [e.sim_time for e in fired] == [3 * 86400.0, 3 * 86400.0 + 6 * 3600.0]
    # The record was written as the run went, in batches, and those entries are observable.
    records = [e for e in entries if e.kind is EntryKind.RECORD]
    assert len(records) > 1000 and all(e.visibility.value == "observable" for e in records)
    assert host.record is not None and len(host.record.all("Patient")) == len(patients)
    assert host.record_writer is not None and host.record_writer.batches_sent > 100
    assert all(e.visibility.value == "internal" for e in entries if e.kind is not EntryKind.RECORD)


# Moved from test_review_fixes_engine.py (the reviews of part 2, CHANGES_NEEDED §9, §10, §12)
# when the review files were dissolved into the files of their features.


def _fixture_settings(seed: int = 5, **update):  # type: ignore[no-untyped-def]
    """The test hospital's run settings, with nobody attached, changed by ``update``."""
    from wardsim_engine.warmup import UNATTENDED

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": seed}))
    return type(settings)(**{**settings.__dict__, "clock": UNATTENDED, **update})


def test_how_long_answered_messages_are_kept_is_a_run_setting_that_reaches_the_world(
    make_host: Any,
) -> None:
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    assert settings_from_manifest(FIXTURES, base).answered_kept_seconds == 6 * 3600.0
    kept = base.model_copy(update={"memory": MemorySection(answered_messages_kept="90m")})
    assert settings_from_manifest(FIXTURES, kept).answered_kept_seconds == 90 * 60.0
    host = make_host(record_backend=MemoryBackend())
    host.create_run(_fixture_settings(answered_kept_seconds=5400.0))
    assert host.world is not None and host.world.answered_kept_seconds == 5400.0


def test_booking_into_sessions_needs_a_planned_length_from_content() -> None:
    with pytest.raises(ValidationError, match="planned length"):
        Books(place="x", duration="zero", sessions=("param:s",))
    Books(place="x", duration="param:d", sessions=("param:s",))
