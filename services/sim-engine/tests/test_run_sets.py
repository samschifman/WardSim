# SPDX-License-Identifier: Apache-2.0
"""Part 3, H62: sets of runs with no services, the same run both ways, and the warm-up."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import pytest
import yaml
from wardsim_contracts.bundle import open_identity, read_entries, simulation_part
from wardsim_contracts.run_set import RunSet
from wardsim_contracts.run_state import RunState
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_engine.runner import run_one, run_set

from wardsim_record import MemoryBackend

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
CONTENT = ROOT / "content"
OPERATOR = {"id": "sam", "role": "operator"}


def fixture_set(**extra: object) -> RunSet:
    base: dict[str, object] = {
        "name": "fixture-set",
        "manifest": "fixture",
        "seeds": [1, 2, 3, 4, 5],
        "length": "4h",
        "disruptions": [],
    }
    return RunSet.model_validate({**base, **extra})


def test_a_run_set_runs_each_seed_once_and_again_only_when_it_changes(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    first = run_set(FIXTURES, fixture_set(), runs, index_path=tmp_path / "a.json", parallel=5)
    assert [r.status for r in first.runs] == ["ran"] * 5
    assert len({r.simulation_digest for r in first.runs}) == 5
    index = json.loads((tmp_path / "a.json").read_text())
    assert [r["seed"] for r in index["runs"]] == [1, 2, 3, 4, 5]

    again = run_set(FIXTURES, fixture_set(), runs, parallel=5)
    assert [r.status for r in again.runs] == ["reused"] * 5
    assert [r.bundle for r in again.runs] == [r.bundle for r in first.runs]

    later = run_set(FIXTURES, fixture_set(start="2027-03-02T00:00:00+00:00"), runs, parallel=5)
    assert [r.status for r in later.runs] == ["ran"] * 5
    disrupted = run_set(FIXTURES, fixture_set(disruptions=["fixture-rush"]), runs, parallel=5)
    assert [r.status for r in disrupted.runs] == ["ran"] * 5


def test_nothing_is_attached_unless_the_run_set_says_so(tmp_path: Path) -> None:
    outcome = run_one(FIXTURES, fixture_set(seeds=[1]), 1, tmp_path)
    assert outcome.bundle is not None
    identity = open_identity(Path(outcome.bundle))
    assert identity.attached == () and identity.run_spec["attached"] == []


def test_a_run_set_that_cannot_be_honoured_is_refused_before_anything_runs(
    tmp_path: Path,
) -> None:
    with pytest.raises(Exception, match="no-such-script"):
        run_set(FIXTURES, fixture_set(seeds=[1], disruptions=["no-such-script"]), tmp_path)
    assert not any(tmp_path.rglob("identity.json"))


def _through_the_control_face(content: Path, seed: int, out: Path) -> Path:
    """The run as the live stack makes it: the operator's control, the manifest's own clock."""
    host = EngineHost(runs_dir=out, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=content)
    made = control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": seed})
    assert made["status"] == "ok", made
    assert host.bundle is not None
    bundle = host.bundle.path
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    deadline = time.monotonic() + 120
    while not (host.state is RunState.COMPLETED and host.bundle is None):
        assert time.monotonic() < deadline
        time.sleep(0.05)
    return bundle


def test_the_same_run_both_ways(tmp_path: Path) -> None:
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    manifest = content / "runs" / "fixture.yaml"
    data = yaml.safe_load(manifest.read_text())
    data.update({"length": "8h", "disruptions": []})
    manifest.write_text(yaml.safe_dump(data))
    live = _through_the_control_face(content, 11, tmp_path / "live")
    alone = run_one(content, RunSet(manifest="fixture", seeds=(11,)), 11, tmp_path / "alone")
    assert open_identity(live).simulation_digest == alone.simulation_digest


def test_an_override_applies_to_the_warm_up_as_well(tmp_path: Path) -> None:
    plain = run_one(FIXTURES, fixture_set(seeds=[2], warmUp="4h"), 2, tmp_path / "a")
    moved = run_one(
        FIXTURES,
        fixture_set(seeds=[2], warmUp="4h", overrides={"population/walk-in-per-day/value": 110}),
        2,
        tmp_path / "b",
    )
    assert plain.bundle and moved.bundle
    opened = [list(read_entries(Path(b) / "opening.ndjson")) for b in (plain.bundle, moved.bundle)]
    # More patients arrived during the warm-up: the measured period opens differently.
    patients = [sum(1 for e in o if e["payload"].get("entityKind") == "patient") for o in opened]
    assert patients[1] > patients[0]


def test_a_snapshot_of_the_conditions_hospital_continues_as_an_unbroken_run(
    tmp_path: Path,
) -> None:
    """Twelve hours from empty then twelve more, against one run of a day: the second half is
    the same world either way (H62). Two things are not the same and are left out, each logged
    in CHANGES_NEEDED.md: the scheduler's own event numbers held on steps (``*_event``), which a
    restore renumbers, and the ``involves`` annotation the recorder adds for the viewer, which
    after a restore names places an unbroken run's entry does not."""
    whole = run_one(
        CONTENT,
        RunSet(manifest="hospital-two-weeks-conditions", seeds=(3,), length="1d"),
        3,
        tmp_path / "whole",
    )
    split = run_one(
        CONTENT,
        RunSet(
            manifest="hospital-two-weeks-conditions",
            seeds=(3,),
            length="12h",
            warmUp="12h",
            start="2027-03-01T12:00:00+00:00",
        ),
        3,
        tmp_path / "split",
    )
    assert whole.bundle and split.bundle

    def world_only(value: object) -> object:
        if isinstance(value, dict):
            return {
                k: world_only(v)
                for k, v in value.items()
                if k != "involves" and not k.endswith("_event")
            }
        if isinstance(value, list):
            return [world_only(v) for v in value]
        return value

    def second_half(bundle: str) -> list[object]:
        return [
            world_only(simulation_part(e))
            for e in read_entries(Path(bundle) / "log.ndjson")
            if e["kind"] == "truth" and float(e["simTime"]) > 12 * 3600.0
        ]

    a, b = second_half(whole.bundle), second_half(split.bundle)
    assert len(a) == len(b) > 1000
    assert a == b


def test_a_configuration_chosen_at_run_time_runs_every_disruption_its_base_runs(
    tmp_path: Path,
) -> None:
    """H64: an invented hospital extended by a package that moves two numbers, chosen by a
    configuration file, runs the base's disruption; the bundle names the package chosen."""
    spec = fixture_set(seeds=[4], disruptions=["fixture-rush"], length="1d")
    base = run_one(FIXTURES, spec, 4, tmp_path / "base")
    tuned_spec = spec.model_copy(update={"configuration": {"file": "fixture-tuned"}})
    tuned_spec = RunSet.model_validate(tuned_spec.model_dump(by_alias=True))
    tuned = run_one(FIXTURES, tuned_spec, 4, tmp_path / "tuned")
    assert base.bundle and tuned.bundle
    identity = open_identity(Path(tuned.bundle))
    hospitals = [p for p in identity.run_spec["packages"] if p["kind"] == "hospital"]
    assert [p["id"] for p in hospitals] == ["fixture-a-tuned"]
    assert "fixture-rush" in identity.run_spec["disruptions"]
    assert tuned.simulation_digest != base.simulation_digest
    calm = run_one(
        FIXTURES,
        RunSet.model_validate({**tuned_spec.model_dump(by_alias=True), "disruptions": []}),
        4,
        tmp_path / "calm",
    )
    assert calm.simulation_digest != tuned.simulation_digest


def test_a_package_that_does_not_extend_the_manifests_is_refused(tmp_path: Path) -> None:
    spec = fixture_set(seeds=[1], configuration={"hospital": "fixture-b"})
    with pytest.raises(Exception, match="cannot stand in"):
        run_one(FIXTURES, spec, 1, tmp_path)


def test_a_run_stopped_at_its_time_limit_is_never_reused_as_finished(tmp_path: Path) -> None:
    """A review of PR #2: a run stopped at its limit was sealed with a digest, and the next
    asking for the same seed got it back as ``reused`` — a partial run judged as a whole one."""
    from wardsim_contracts.bundle import IDENTITY
    from wardsim_engine.runner import (
        RunSetError,
        bundle_dir,
        finished,
        manifest_for,
        predicted_spec,
        resolved_attach_options,
    )
    from wardsim_kernel.bundle import content_hash

    runs = tmp_path / "runs"
    spec = fixture_set(seeds=[1], length="4h")
    manifest = manifest_for(FIXTURES, spec)
    digest = content_hash(predicted_spec(FIXTURES, manifest, (), resolved_attach_options(spec)))
    where = bundle_dir(runs, digest, 1)
    with pytest.raises(RunSetError, match="did not finish"):
        run_one(FIXTURES, spec, 1, where, timeout=0.0)
    deadline = time.monotonic() + 30
    sealed = None
    while time.monotonic() < deadline:
        sealed = next(
            (
                json.loads(p.read_text())
                for p in where.glob(f"*/{IDENTITY}")
                if json.loads(p.read_text()).get("simulationDigest")
            ),
            None,
        )
        if sealed is not None:
            break
        time.sleep(0.05)
    assert sealed is not None, "the stopped bundle was never sealed"
    assert sealed["completed"] is False
    assert finished(where, digest, 1) is None
    again = run_set(FIXTURES, spec, runs, in_process=True)
    assert [r.status for r in again.runs] == ["ran"]
    assert open_identity(Path(str(again.runs[0].bundle))).completed is True
