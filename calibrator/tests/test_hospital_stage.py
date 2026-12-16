# SPDX-License-Identifier: Apache-2.0
"""Part 3, H70: the hospital calibrator, against a stand-in simulator and a second judge — both
reached by command, as the real ones are — so that every ending is produced by a test."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from wardsim_calibrator.cli import CalibrationError, main

FAKES = Path(__file__).parent / "fakes"
SIM = [sys.executable, str(FAKES / "fake_simulator.py")]
JUDGE = [sys.executable, str(FAKES / "second_judge.py")]


def figure(
    fid: str, start: str, value: float, half: float, role: str = "outcome", fewest: int = 1
) -> dict[str, Any]:
    return {
        "id": fid,
        "description": fid,
        "role": role,
        "fewest_cases": fewest,
        "source": "s1",
        "measure": {"form": "rate", "start": start, "statistic": "rate", "unit": "per_day"},
        "figure": value,
        "band": [value - half, value + half],
    }


def world(tmp: Path, figures: list[dict[str, Any]], **spec: Any) -> Path:
    """A repository root: content, a standard, stage one's result, and a specification."""
    (tmp / "content" / "hospitals" / "base").mkdir(parents=True)
    (tmp / "content" / "hospitals" / "base" / "package.yaml").write_text("id: base\n")
    (tmp / "content" / "behaviours" / "plain").mkdir(parents=True)
    (tmp / "content" / "behaviours" / "plain" / "package.yaml").write_text("id: plain\n")
    std = tmp / "standards" / "invented"
    std.mkdir(parents=True)
    (std / "standard.yaml").write_text(
        yaml.safe_dump(
            {
                "standard": "invented",
                "description": "x",
                "place": "nowhere",
                "what_happens": figures,
            }
        )
    )
    (std / "sources.csv").write_text(
        "id,citation,url,opened,what,population,year,note\n"
        "s1,invented,https://example.invalid,2026-12-15,x,x,2026,\n"
    )
    (tmp / "result.json").write_text(
        json.dumps(
            {
                "population": "pop",
                "packageHash": __import__("hashlib").sha256(b"pop").hexdigest(),
                "digest": "d",
                "frozen": ["population/f/value"],
                "heldBack": [],
                "ending": "unchanged",
                "standard": "invented",
                "calibration": "stage-one",
            }
        )
    )
    base: dict[str, Any] = {
        "name": "cal",
        "standard": "standards/invented",
        "judge": JUDGE,
        "simulator": SIM,
        "population_result": "result.json",
        "hospital": "base",
        "behaviour": "plain",
        "manifest": "m",
        "warm_up": "none",
        "shortlist": [
            {"address": "hospital/a/value", "drives": "m1"},
            {"address": "hospital/b/value", "drives": "m2"},
            {"address": "hospital/c/value", "drives": "nothing"},
        ],
        "required": [{"figure": "f1"}, {"figure": "f2"}],
        "budget": {"runs": 400, "parallel": 1},
        "tuning": {"seeds": [1, 2, 3]},
        "validation": {"seeds": [4, 5]},
        "final": {"seeds": [6, 7]},
        "screening": 2,
        "margin": 0.5,
        "stopping": {"improvement": 0.000001, "rounds": 3},
    }
    base.update(spec)
    path = tmp / "spec.yaml"
    path.write_text(yaml.safe_dump(base))
    return path


KNOWN = [figure("f1", "event:one", 23.0, 0.6), figure("f2", "event:two", 7.5, 0.4)]


def calibrate(tmp: Path, *extra: str) -> dict[str, Any]:
    code = main(["hospital", str(tmp / "spec.yaml"), "--root", str(tmp), *extra])
    record = tmp / "calibrator" / "calibrations" / "cal"
    provenance = (
        json.loads((record / "provenance.json").read_text())
        if (record / "provenance.json").exists()
        else {}
    )
    return {"code": code, "provenance": provenance, "record": record}


def runs_made(tmp: Path) -> list[str]:
    log = tmp / "working" / "calibrations" / "cal" / "runs" / "runs.log"
    return log.read_text().splitlines() if log.exists() else []


def test_a_standard_made_at_known_settings_is_fitted(tmp_path: Path) -> None:
    world(tmp_path, KNOWN)
    found = calibrate(tmp_path)
    ending = found["provenance"]["ending"]
    assert ending["ending"] == "fitted", ending
    # Every required measure inside its band on tuning, validation and final seeds.
    for seeds in ("tuning", "validation", "final"):
        assert ending[seeds]["out"] is None
    assert ending["final"]["allInside"]
    # Settings that fit; not necessarily the known ones (a=2, b=1.5).
    assert "hospital/a/value" in ending["values"]
    configuration = yaml.safe_load(
        (tmp_path / "content" / "configurations" / "base-invented.yaml").read_text()
    )
    assert configuration["hospital"]["id"] == "base-invented"
    written = tmp_path / "content" / "hospitals" / "base-invented" / "parameters.yaml"
    assert "GENERATED" in written.read_text()
    assert (found["record"] / "report.md").is_file()  # what it says is the provenance's
    # Screening dropped the value with no effect.
    assert found["provenance"]["screening"]["hospital/c/value"]["class"] == "no-observable-effect"
    assert "hospital/c/value" not in found["provenance"]["tuned"]


def test_the_same_specification_and_seed_give_the_same_packages_twice(tmp_path: Path) -> None:
    one, two = tmp_path / "one", tmp_path / "two"
    for root in (one, two):
        world(root, KNOWN)
        calibrate(root)
    files = ("hospitals/base-invented/parameters.yaml", "configurations/base-invented.yaml")
    for file in files:
        assert (one / "content" / file).read_bytes() == (two / "content" / file).read_bytes()


def test_a_figure_no_setting_can_reach_is_partly_fitted_and_still_written(tmp_path: Path) -> None:
    world(tmp_path, [figure("f1", "event:one", 23.0, 0.6), figure("f2", "event:two", 40.0, 1.0)])
    found = calibrate(tmp_path)
    assert found["provenance"]["ending"]["ending"] == "partly-fitted"
    assert (tmp_path / "content" / "configurations" / "base-invented.yaml").exists()
    unreached = (found["record"] / "unreached.md").read_text()
    assert "| m2 |" in unreached
    assert "hospital/b/value" in unreached  # at its bound


def test_a_final_check_that_fails_is_not_fitted_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_BAD_SEEDS", "[6, 7]")
    world(tmp_path, KNOWN)
    found = calibrate(tmp_path)
    assert found["provenance"]["ending"]["ending"] == "not-fitted"
    assert "final" in found["provenance"]["ending"]["why"]
    assert not (tmp_path / "content" / "configurations").exists()


def test_interrupted_by_the_operator_then_resumed_reaches_the_same_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    straight = tmp_path / "straight"
    world(straight, KNOWN)
    expected = calibrate(straight)["provenance"]
    stopped = tmp_path / "stopped"
    world(stopped, KNOWN)
    record = stopped / "calibrator" / "calibrations" / "cal"
    monkeypatch.setenv("FAKE_STOP_AFTER", "12")
    monkeypatch.setenv("FAKE_STOP_FILE", str(record / "STOP"))
    first = calibrate(stopped)
    assert first["provenance"]["ending"]["ending"] == "interrupted"
    monkeypatch.delenv("FAKE_STOP_AFTER")
    again = main(["resume", "cal", "--root", str(stopped)])
    assert again == 0
    resumed = json.loads((record / "provenance.json").read_text())
    assert resumed["ending"] == expected["ending"]
    made = runs_made(stopped)
    assert len(made) == len(set(made)), "a run was made twice"
    assert resumed["identity"]["digest"] == expected["identity"]["digest"]


def test_a_budget_too_small_is_interrupted_and_resumed_with_more(tmp_path: Path) -> None:
    straight = tmp_path / "straight"
    world(straight, KNOWN, budget={"runs": 400, "parallel": 1})
    expected = calibrate(straight)["provenance"]
    short = tmp_path / "short"
    world(short, KNOWN, budget={"runs": 45, "parallel": 1})
    first = calibrate(short)
    assert first["provenance"]["ending"]["ending"] == "interrupted"
    assert "budget" in first["provenance"]["ending"]["why"]
    assert main(["resume", "cal", "--root", str(short), "--add-budget", "355"]) == 0
    resumed = json.loads(
        (short / "calibrator" / "calibrations" / "cal" / "provenance.json").read_text()
    )
    assert resumed["ending"] == expected["ending"]
    made = runs_made(short)
    assert len(made) == len(set(made))
    # The budget is an allowance: not part of the calibration's identity.
    assert resumed["identity"]["digest"] == expected["identity"]["digest"]


def test_preflight_refuses_a_budget_that_leaves_no_search(tmp_path: Path) -> None:
    world(tmp_path, KNOWN, budget={"runs": 10, "parallel": 1})
    with pytest.raises(CalibrationError, match="nothing to search"):
        from wardsim_calibrator.commands import calibrate as run_it
        from wardsim_calibrator.spec import load_spec

        spec_path = tmp_path / "spec.yaml"
        run_it(load_spec(spec_path), spec_path, tmp_path, preflight_only=True)


def test_a_calibration_scripts_nothing(tmp_path: Path) -> None:
    world(
        tmp_path,
        KNOWN,
        shortlist=[
            {"address": "hospital/beds/value"},
            {"address": "hospital/some-chain/steps"},
            {"address": "population/f/value"},
        ],
    )
    assert main(["hospital", str(tmp_path / "spec.yaml"), "--root", str(tmp_path)]) == 2


def test_coverage_does_not_change_the_ending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = tmp_path / "plain"
    world(plain, KNOWN)
    one = calibrate(plain)
    extra = tmp_path / "extra"
    world(extra, KNOWN)
    monkeypatch.setenv("SECOND_JUDGE_EXTRA", "1")
    two = calibrate(extra)
    ending, other = one["provenance"]["ending"], two["provenance"]["ending"]
    assert ending["ending"] == other["ending"] and ending["final"] == other["final"]

    def coverage(root: Path, candidate: str) -> dict[str, int]:
        judgement = root / "working" / "calibrations" / "cal" / "judgements"
        return dict(json.loads((judgement / f"{candidate}-final.json").read_text())["coverage"])

    # Only the coverage differs: the judge reported more measures with no figure.
    assert coverage(plain, ending["candidate"]) != coverage(extra, other["candidate"])


def test_losing_a_measure_does_not_win(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Above a = 1.6 the runs have too few cases for f1: such a candidate is out, never better.
    monkeypatch.setenv("FAKE_FEW_ABOVE", "1.6")
    world(
        tmp_path,
        [figure("f1", "event:one", 23.0, 0.6, fewest=10), figure("f2", "event:two", 7.5, 0.4)],
    )
    found = calibrate(tmp_path)
    values = found["provenance"]["ending"].get("values", {})
    assert values.get("hospital/a/value", 1.0) < 1.6
    outs = [c for c in found["provenance"]["candidates"].values() if c["out"]]
    assert any("too_few" in c["out"] for c in outs)


def test_a_guard_past_its_limit_or_not_computed_is_out(tmp_path: Path) -> None:
    figures = [*KNOWN, figure("fg", "event:guard", 1.0, 5.0, role="guard")]
    world(tmp_path, figures, disqualifiers=[{"measure": "fg", "max": 2.0}])
    found = calibrate(tmp_path)
    for c in found["provenance"]["candidates"].values():
        a, b = c["values"].get("hospital/a/value", 1.0), c["values"].get("hospital/b/value", 1.0)
        if a * b > 2.0:
            assert c["out"] and "past its limit" in c["out"]
    missing = tmp_path / "missing"
    world(missing, KNOWN, disqualifiers=[{"measure": "nowhere", "max": 2.0}])
    assert main(["hospital", str(missing / "spec.yaml"), "--root", str(missing)]) == 2


def test_screening_a_constrained_group_moves_it_together(tmp_path: Path) -> None:
    world(
        tmp_path,
        [*KNOWN, figure("fs", "event:share", 2.8, 0.2)],
        shortlist=[
            {"address": "hospital/a/value"},
            {"address": "hospital/b/value"},
            {"address": "hospital/t/table/x"},
            {"address": "hospital/t/table/y"},
        ],
        required=[{"figure": "f1"}, {"figure": "f2"}, {"figure": "fs"}],
    )
    found = calibrate(tmp_path)
    screened = found["provenance"]["screening"]
    assert screened["hospital/t/table/x"]["class"] != "no-valid-probe"
    values = found["provenance"]["ending"]["values"]
    x = values.get("hospital/t/table/x", 0.5)
    y = values.get("hospital/t/table/y", 0.5)
    assert x + y == pytest.approx(1.0)


def test_a_specification_may_leave_out_the_length_and_the_seeds(tmp_path: Path) -> None:
    from wardsim_calibrator.spec import HospitalSpec

    data = yaml.safe_load(world(tmp_path, KNOWN).read_text())
    for key in ("tuning", "validation", "final", "screening"):
        data.pop(key)
    spec = HospitalSpec.model_validate(data)  # the length and the seeds have defaults
    assert spec.length and spec.screening > 0
    assert min(spec.tuning.count, spec.validation.count, spec.final.count) > 0


def test_check_reports_a_match_and_then_a_stale_base(tmp_path: Path) -> None:
    world(tmp_path, KNOWN)
    calibrate(tmp_path)
    assert main(["check", "cal", "--root", str(tmp_path)]) == 0
    (tmp_path / "content" / "hospitals" / "base" / "package.yaml").write_text(
        "id: base\n# changed\n"
    )
    assert main(["check", "cal", "--root", str(tmp_path)]) == 1


@pytest.mark.parametrize("how", ["limit", pytest.param("hang", marks=pytest.mark.slow)])
def test_a_run_that_never_ends_is_out_and_not_tried_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, how: str
) -> None:
    """CHANGES_NEEDED 18.9: a run past the simulator's own limit, or past the calibrator's
    ``run_limit_minutes``, scores its candidate as out, once."""
    monkeypatch.setenv("FAKE_STUCK_ABOVE", "2.0")
    monkeypatch.setenv("FAKE_STUCK_HOW", how)
    world(tmp_path, KNOWN, budget={"runs": 400, "parallel": 1, "run_limit_minutes": 0.05})
    found = calibrate(tmp_path)
    assert found["code"] in (0, 1)
    stuck = [
        c
        for c in found["provenance"]["candidates"].values()
        if c["values"].get("hospital/a/value", 1.0) > 2.0
    ]
    assert stuck and all(c["out"] and "limit" in c["out"] for c in stuck)
    tried = (tmp_path / "working" / "calibrations" / "cal" / "runs" / "stuck.log").read_text()
    assert len(tried.splitlines()) == len(set(tried.splitlines()))  # none tried twice


def test_a_judged_run_is_trimmed_to_what_a_judge_reads(tmp_path: Path) -> None:
    """Decision 345: the logs gzipped, the viewer's files, the parquet log and the snapshots
    gone; the rest kept; trimming twice is the same as once."""
    import gzip

    from wardsim_calibrator.outside import trim

    run = tmp_path / "run"
    (run / "view").mkdir(parents=True)
    (run / "view" / "frames.bin").write_bytes(b"x" * 100)
    (run / "snapshots").mkdir()
    (run / "log.parquet").write_bytes(b"p")
    (run / "log.ndjson").write_text('{"a": 1}\n')
    (run / "opening.ndjson").write_text('{"b": 2}\n')
    (run / "identity.json").write_text("{}")
    (run / "measures.json").write_text("{}")
    trim(run)
    trim(run)
    assert sorted(p.name for p in run.iterdir()) == [
        "identity.json",
        "log.ndjson.gz",
        "measures.json",
        "opening.ndjson.gz",
    ]
    with gzip.open(run / "log.ndjson.gz", "rt") as fh:
        assert fh.read() == '{"a": 1}\n'


def test_a_move_within_the_seeds_own_spread_is_not_an_effect(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Decision 346: a setting that moves a figure only as much as the seeds differ is not
    tuned; one that moves it further is."""
    monkeypatch.setenv("FAKE_JITTER", "0.3")
    world(tmp_path, KNOWN)
    found = calibrate(tmp_path)
    screening = found["provenance"]["screening"]
    assert screening["hospital/c/value"]["class"] == "no-observable-effect"
    assert screening["hospital/a/value"]["class"] == "has-effect"
    assert screening["(noise)"]["threshold"]["f1"] > 0.1 * 1.2
    assert "hospital/c/value" not in found["provenance"]["tuned"]


def test_a_figure_no_screened_setting_moves_is_out_of_reach_and_the_rest_are_fitted(
    tmp_path: Path,
) -> None:
    """Decision 347: ``s`` is moved by nothing on the shortlist; it is reported out of reach,
    left out of the search's distance, and the others are brought inside their bands."""
    world(
        tmp_path,
        [*KNOWN, figure("fs", "event:share", 9.0, 0.2)],
        required=[{"figure": "f1"}, {"figure": "f2"}, {"figure": "fs"}],
    )
    found = calibrate(tmp_path)
    provenance = found["provenance"]
    assert provenance["outOfReach"] == ["fs"]
    assert provenance["ending"]["ending"] == "partly-fitted"
    final = provenance["ending"]["final"]["terms"]
    assert final["f1"]["outside"] == 0.0 and final["f2"]["outside"] == 0.0
    assert final["fs"]["outside"] > 0.0
