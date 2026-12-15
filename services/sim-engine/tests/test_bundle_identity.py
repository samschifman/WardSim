# SPDX-License-Identifier: Apache-2.0
"""Part 3, H61: every bundle says who made it, what it is, what it opened with and — when it is
closed — what happened in it, so two bundles can be told to be the same run or not."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from wardsim_contracts.bundle import (
    IDENTITY,
    OPENING,
    BundleFormatError,
    BundleIdentity,
    LogEntryEnvelope,
    open_identity,
    read_entries,
)
from wardsim_contracts.run_set import RunSet
from wardsim_engine.identity import convert, same_run
from wardsim_engine.runner import manifest_for, predicted_spec, run_one
from wardsim_kernel.bundle import content_hash

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
CONTENT = ROOT / "content"


def short(seed: int = 5, **extra: object) -> RunSet:
    return RunSet.model_validate(
        {"manifest": "fixture", "seeds": [seed], "length": "6h", "disruptions": [], **extra}
    )


@pytest.fixture(scope="module")
def warmed(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("warmed")
    outcome = run_one(FIXTURES, short(warmUp="6h"), 5, out)
    assert outcome.bundle is not None
    return Path(outcome.bundle)


def test_a_bundle_validates_against_the_bundle_contract(warmed: Path) -> None:
    identity = open_identity(warmed)
    assert identity.simulation_digest and identity.entries
    assert identity.build.startswith("0.")
    assert identity.attached == ()
    for entry in read_entries(warmed / "log.ndjson"):
        LogEntryEnvelope.model_validate(entry)


def test_a_warmed_up_run_opens_with_the_hospital_as_it_stood(warmed: Path) -> None:
    opening = list(read_entries(warmed / OPENING))
    assert opening, "a run after a warm-up starts in a hospital already in use"
    creates = [e for e in opening if e["payload"].get("change") == "create"]
    points = [e for e in opening if e["payload"].get("event") == "point"]
    assert len(creates) + len(points) == len(opening)
    kinds = {e["payload"]["entityKind"] for e in creates}
    assert {"patient", "place", "person"} <= kinds
    # The points patients still there had already passed, and when: all before measuring began.
    present = {e["payload"]["entityId"] for e in creates if e["payload"]["entityKind"] == "patient"}
    assert points and {e["payload"]["subject"] for e in points} <= present
    assert all(float(e["simTime"]) <= 6 * 3600.0 for e in points)
    identity = open_identity(warmed)
    assert identity.measured_from == 6 * 3600.0
    assert identity.run_spec["warmUp"] == "6h"


def _start_in_a_process(out: Path, seed: int) -> dict[str, object]:
    done = subprocess.run(
        [
            sys.executable,
            "-c",
            "from wardsim_engine.cli import main; raise SystemExit(main())",
            "run",
            "start",
            "fixture",
            "--seed",
            str(seed),
            "--length",
            "6h",
            "--out",
            str(out),
            "--content-dir",
            str(FIXTURES),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    result: dict[str, object] = json.loads(done.stdout)
    return result


def test_the_same_manifest_and_seed_in_two_processes_are_the_same_run(tmp_path: Path) -> None:
    a = _start_in_a_process(tmp_path / "a", 7)
    b = _start_in_a_process(tmp_path / "b", 7)
    assert a["bundle"] != b["bundle"]
    assert a["simulationDigest"] == b["simulationDigest"]
    left, right = Path(str(a["bundle"])), Path(str(b["bundle"]))
    assert open_identity(left).run_id != open_identity(right).run_id
    assert same_run(left, right)["sameRun"] is True


def test_a_different_seed_is_a_different_run(tmp_path: Path) -> None:
    a = run_one(FIXTURES, short(3), 3, tmp_path)
    b = run_one(FIXTURES, short(4), 4, tmp_path)
    assert a.simulation_digest != b.simulation_digest


def test_what_the_run_is_was_worked_out_before_running_it(tmp_path: Path) -> None:
    spec = short(9)
    outcome = run_one(FIXTURES, spec, 9, tmp_path)
    predicted = predicted_spec(FIXTURES, manifest_for(FIXTURES, spec), ())
    assert outcome.run_spec_digest == content_hash(predicted)


def spec_digest(**extra: object) -> str:
    spec = RunSet.model_validate({"manifest": "hospital-four-weeks-plain", "seeds": [44], **extra})
    return content_hash(predicted_spec(CONTENT, manifest_for(CONTENT, spec), ()))


def test_a_calendar_start_or_a_disruption_makes_a_different_run_for_the_same_seed() -> None:
    plain = spec_digest()
    later = spec_digest(start="2027-03-08T00:00:00+00:00")
    disrupted = RunSet.model_validate({"manifest": "hospital-four-weeks-disrupted", "seeds": [44]})
    other = content_hash(predicted_spec(CONTENT, manifest_for(CONTENT, disrupted), ()))
    one_script = spec_digest(disruptions=["surge"])
    assert len({plain, later, other, one_script}) == 4


def test_an_older_bundle_is_refused_and_converted_without_changing_its_log(
    tmp_path: Path,
) -> None:
    made = run_one(FIXTURES, short(6), 6, tmp_path / "new")
    assert made.bundle is not None
    warmed = Path(made.bundle)
    old = tmp_path / "old"
    shutil.copytree(warmed, old)
    (old / IDENTITY).unlink()
    (old / OPENING).unlink()
    with pytest.raises(BundleFormatError, match="wardsim run convert"):
        open_identity(old)
    before = (old / "log.ndjson").read_bytes()
    converted = convert(old)
    assert (old / "log.ndjson").read_bytes() == before
    identity = BundleIdentity.model_validate_json((old / IDENTITY).read_text())
    assert identity.origin == "converted"
    # A run from empty has no opening state to lose: the converted bundle is the same run.
    assert converted["simulationDigest"] == open_identity(warmed).simulation_digest


def attached_digest(**extra: object) -> str:
    from wardsim_engine.runner import resolved_attach_options

    spec = RunSet.model_validate({"manifest": "fixture", "seeds": [1], **extra})
    manifest = manifest_for(FIXTURES, spec)
    attached = tuple(sorted(spec.attached))
    return content_hash(predicted_spec(FIXTURES, manifest, attached, resolved_attach_options(spec)))


def test_what_the_attached_thing_is_told_is_part_of_the_run(tmp_path: Path) -> None:
    """Lever audit: a run set that changes only ``attachOptions``, or only the source of an
    attached script, is a different run, so the cache never serves the old one."""
    nothing = attached_digest()
    client = {"attached": ["scripted-client"]}
    one = attached_digest(**client, attachOptions={"role": "a", "every_minutes": 30})
    other = attached_digest(**client, attachOptions={"role": "a", "every_minutes": 10})
    assert len({nothing, one, other}) == 3
    script = tmp_path / "lever.py"
    script.write_text("def attach(host, control, options):\n    return lambda: None\n")
    as_script = {"attached": ["script"], "attachOptions": {"script": str(script)}}
    first = attached_digest(**as_script)
    script.write_text("def attach(host, control, options):\n    return lambda: None  # x\n")
    assert attached_digest(**as_script) != first
    second = attached_digest(**as_script)
    # A module beside the script counts when the script imports it, and only then.
    (tmp_path / "helper.py").write_text("X = 1\n")
    assert attached_digest(**as_script) == second
    script.write_text("import helper\n\ndef attach(host, control, options):\n    return None\n")
    third = attached_digest(**as_script)
    (tmp_path / "helper.py").write_text("X = 2\n")
    assert attached_digest(**as_script) not in (first, second, third, nothing)


def test_with_nothing_attached_the_specification_has_no_attach_options() -> None:
    spec = RunSet.model_validate({"manifest": "fixture", "seeds": [1]})
    assert "attachOptions" not in predicted_spec(FIXTURES, manifest_for(FIXTURES, spec), ())


def test_an_attached_script_runs_and_is_recorded(tmp_path: Path) -> None:
    """The run's identity names what the script was told and a digest of its source."""
    script = tmp_path / "noop.py"
    script.write_text(
        "# SPDX-License-Identifier: Apache-2.0\n"
        "CALLS = []\n"
        "def attach(host, control, options):\n"
        "    CALLS.append(options)\n"
        "    return lambda: None\n"
    )
    spec = short(5, attached=["script"], attachOptions={"script": str(script), "k": 1})
    outcome = run_one(FIXTURES, spec, 5, tmp_path / "runs")
    identity = open_identity(Path(str(outcome.bundle)))
    told = identity.run_spec["attachOptions"]
    assert told["k"] == 1 and told["script"] == "noop.py" and len(told["scriptDigest"]) == 16
    assert identity.attached == ("script",)


def test_a_kept_warm_up_gives_the_same_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Lever audit: with ``WARDSIM_WARM_UP_CACHE`` set, a warm-up is kept by what made it and
    reused; the run from the kept warm-up is the same run as one warmed up afresh."""
    spec = short(8, warmUp="6h")
    fresh = run_one(FIXTURES, spec, 8, tmp_path / "fresh")
    monkeypatch.setenv("WARDSIM_WARM_UP_CACHE", str(tmp_path / "kept"))
    first = run_one(FIXTURES, spec, 8, tmp_path / "first")
    assert len(list((tmp_path / "kept").glob("*.json"))) == 1
    again = run_one(FIXTURES, spec, 8, tmp_path / "again")
    assert fresh.simulation_digest == first.simulation_digest == again.simulation_digest
    other = run_one(FIXTURES, short(9, warmUp="6h"), 9, tmp_path / "other")
    assert len(list((tmp_path / "kept").glob("*.json"))) == 2
    assert other.simulation_digest != fresh.simulation_digest
