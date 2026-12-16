# SPDX-License-Identifier: Apache-2.0
"""Part 3, H70: a hospital calibration end to end, with the real simulator and the real judge
reached by command, on the invented hospital of the content fixtures. A held-back population
value that moves is written as a population package extending stage one's; the packages load
through the ordinary loader; and a run started from the configuration alone is the same run as
the winning candidate's."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.bundle import open_identity

from wardsim_calibrator.cli import main

#: The slow tier (`make test-slow`, nightly): a whole hospital calibration with the real
#: simulator and judge.
pytestmark = pytest.mark.slow

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
BIN = Path(sys.executable).parent
WARDSIM = str(BIN / "wardsim")


def duration(stop: str) -> dict[str, Any]:
    return {
        "form": "duration",
        "start": "arrived",
        "stop": stop,
        "statistic": "median",
        "unit": "minutes",
        "still_in_care": "excluded",
        "open_at_start": "excluded",
    }


def wardsim(*args: str) -> str:
    return subprocess.run([WARDSIM, *args], capture_output=True, text=True, check=True).stdout


def world(tmp: Path) -> None:
    shutil.copytree(FIXTURES, tmp / "content")
    measures = tmp / "measures"
    measures.mkdir()
    (measures / "invented.yaml").write_text(
        yaml.safe_dump(
            {
                "setting": {"acuity_need": "urgency"},
                "measures": [
                    {"name": "seen", "description": "seen", "spec": duration("seen")},
                    {"name": "done", "description": "done", "spec": duration("left")},
                ],
            }
        )
    )
    std = tmp / "standards" / "invented"
    std.mkdir(parents=True)
    figures = [("f-seen", "seen", 6.5, 1.0), ("f-done", "left", 100.0, 20.0)]
    (std / "standard.yaml").write_text(
        yaml.safe_dump(
            {
                "standard": "invented",
                "description": "x",
                "place": "nowhere",
                "what_happens": [
                    {
                        "id": fid,
                        "description": fid,
                        "measure": duration(stop),
                        "figure": value,
                        "band": [value - half, value + half],
                        "source": "s1",
                        "fewest_cases": 5,
                    }
                    for fid, stop, value, half in figures
                ],
            }
        )
    )
    (std / "sources.csv").write_text(
        "id,citation,url,opened,what,population,year,note\n"
        "s1,invented,https://example.invalid,2026-12-15,x,x,2026,\n"
    )
    package_hash = json.loads(
        wardsim(
            "content",
            "--content-dir",
            str(tmp / "content"),
            "describe",
            "population",
            "fixture-pop",
        )
    )["hash"]
    (tmp / "result.json").write_text(
        json.dumps(
            {
                "population": "fixture-pop",
                "packageHash": package_hash,
                "digest": "d",
                "frozen": ["population/walk-in-per-day/value"],
                "heldBack": ["population/treat-time/median"],
                "ending": "unchanged",
                "standard": "invented",
                "calibration": "stage-one",
            }
        )
    )
    (tmp / "spec.yaml").write_text(
        yaml.safe_dump(
            {
                "name": "e2e",
                "standard": "standards/invented",
                "judge": [str(BIN / "wardsim-judge"), "--measures", str(measures)],
                "simulator": [WARDSIM],
                "population_result": "result.json",
                "hospital": "fixture-a",
                "behaviour": "fixture-plain",
                "manifest": "fixture",
                "length": "12h",
                "warm_up": "none",
                "shortlist": [
                    {"address": "hospital/greet-time/median", "drives": "f-seen"},
                    {"address": "population/treat-time/median", "drives": "f-done"},
                ],
                "required": [{"figure": "f-seen"}, {"figure": "f-done"}],
                "tuning": {"seeds": [1, 2]},
                "validation": {"seeds": [3]},
                "final": {"seeds": [4]},
                "screening": 1,
                "margin": 5.0,
                "most_tuned": 2,
                "stopping": {"improvement": 0.000001, "rounds": 2},
                "budget": {"runs": 200, "parallel": 2},
            }
        )
    )


def test_a_calibration_end_to_end(tmp_path: Path) -> None:
    world(tmp_path)
    before = (tmp_path / "content" / "populations" / "fixture-pop" / "parameters.yaml").read_text()
    assert main(["hospital", str(tmp_path / "spec.yaml"), "--root", str(tmp_path)]) == 0
    record = tmp_path / "calibrator" / "calibrations" / "e2e"
    provenance = json.loads((record / "provenance.json").read_text())
    ending = provenance["ending"]
    assert ending["ending"] in ("fitted", "partly-fitted"), ending
    configuration = yaml.safe_load(
        (tmp_path / "content" / "configurations" / "fixture-a-invented.yaml").read_text()
    )
    # The held-back population value moved: a population package extending stage one's; stage
    # one's own (here the base) is unchanged.
    if "population/treat-time/median" in provenance["moves"].get("population", {}):
        assert configuration["population"]["id"] == "fixture-pop-invented"
    assert (
        tmp_path / "content" / "populations" / "fixture-pop" / "parameters.yaml"
    ).read_text() == before
    # The packages load through the ordinary loader, with the hashes the configuration states.
    for kind in ("hospital", "population", "behaviour"):
        described = json.loads(
            wardsim(
                "content",
                "--content-dir",
                str(tmp_path / "content"),
                "describe",
                kind,
                configuration[kind]["id"],
            )
        )
        assert described["hash"] == configuration[kind]["hash"]
    # A run from the configuration alone is the winning candidate's run on the final seed.
    index = json.loads(
        (
            tmp_path
            / "working"
            / "calibrations"
            / "e2e"
            / "sets"
            / f"{ending['candidate']}-final.index.json"
        ).read_text()
    )
    final = index["runs"][0]
    alone = json.loads(
        wardsim(
            "run",
            "start",
            "fixture",
            "--seed",
            str(final["seed"]),
            "--configuration",
            "fixture-a-invented",
            "--length",
            "12h",
            "--warm-up",
            "none",
            "--content-dir",
            str(tmp_path / "content"),
            "--out",
            str(tmp_path / "alone"),
        )
    )
    assert alone["simulationDigest"] == open_identity(Path(final["bundle"])).simulation_digest
    assert main(["check", "e2e", "--root", str(tmp_path)]) == 0
