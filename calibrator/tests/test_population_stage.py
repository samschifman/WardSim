# SPDX-License-Identifier: Apache-2.0
"""Part 3, H69: stage one — the population, with no simulation — against the real simulator's
``population sample`` and the real judge's ``population`` command, reached by command, on the
invented population of the content fixtures."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from wardsim_calibrator.cli import main

#: The slow tier (`make test-slow`, nightly): population calibrations with the real simulator.
pytestmark = pytest.mark.slow

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
BIN = Path(sys.executable).parent


def spec_of(form: str, numerator: str | None = None) -> dict[str, Any]:
    spec: dict[str, Any] = {
        "form": form,
        "start": "arrived",
        "statistic": form,
        "unit": "per_day" if form == "rate" else "share",
        "cohort": {"sources": ["walk-in"]},
    }
    if numerator:
        spec["numerator"] = numerator
    return spec


ARRIVALS = spec_of("rate")
URGENT = spec_of("share", "need:urgency=1")
LEAST = spec_of("share", "need:urgency=3")


def world(tmp: Path, figures: dict[str, tuple[dict[str, Any], float, float]], **extra: Any) -> Path:
    shutil.copytree(FIXTURES, tmp / "content")
    measures = tmp / "measures"
    measures.mkdir()
    (measures / "invented.yaml").write_text(
        yaml.safe_dump(
            {
                "setting": {"acuity_need": "urgency"},
                "measures": [
                    {
                        "name": name,
                        "description": name,
                        "spec": spec,
                        "binding": {"entity": "sample"},
                    }
                    for name, spec in (("arrivals", ARRIVALS), ("urgent", URGENT), ("least", LEAST))
                ],
            }
        )
    )
    std = tmp / "standards" / "invented"
    std.mkdir(parents=True)
    (std / "standard.yaml").write_text(
        yaml.safe_dump(
            {
                "standard": "invented",
                "description": "x",
                "place": "nowhere",
                "who_arrives": [
                    {
                        "id": fid,
                        "description": fid,
                        "measure": spec,
                        "figure": value,
                        "band": [value - half, value + half],
                        "source": "s1",
                        "fewest_cases": 10,
                    }
                    for fid, (spec, value, half) in figures.items()
                ],
            }
        )
    )
    (std / "sources.csv").write_text(
        "id,citation,url,opened,what,population,year,note\n"
        "s1,invented,https://example.invalid,2026-12-15,x,x,2026,\n"
    )
    spec: dict[str, Any] = {
        "stage": "population",
        "name": "arrive",
        "standard": "standards/invented",
        "simulator": [str(BIN / "wardsim")],
        "judge": [str(BIN / "wardsim-judge"), "--measures", str(measures)],
        "population": "fixture-pop",
        "start": "2027-03-01T00:00:00+00:00",
        "days": 14,
        "required": [{"figure": f} for f in figures],
        "held_back": ["population/treat-time/median"],
        "generating": {"seeds": [1, 2]},
        "checking": {"seeds": [3, 4]},
        **extra,
    }
    path = tmp / "spec.yaml"
    path.write_text(yaml.safe_dump(spec))
    return path


def result_of(tmp: Path) -> dict[str, Any]:
    record = tmp / "calibrator" / "calibrations" / "arrive"
    found: dict[str, Any] = json.loads((record / "population-result.json").read_text())
    return found


def test_a_wrong_setting_is_set_from_its_figure_and_a_mix_is_fitted(tmp_path: Path) -> None:
    world(
        tmp_path,
        {
            "arrivals": (ARRIVALS, 75.0, 4.0),
            "urgent": (URGENT, 0.2, 0.03),
            "least": (LEAST, 0.5, 0.04),
        },
        sets_what=[
            {
                "figure": "arrivals",
                "address": "population/walk-in-per-day/value",
                "figure_unit": "per_day",
                "setting_unit": "per_day",
            }
        ],
        fit=[
            {"address": "population/urgency-shares/table/1"},
            {"address": "population/urgency-shares/table/2"},
            {"address": "population/urgency-shares/table/3"},
        ],
        stopping={"improvement": 0.000001, "rounds": 3},
    )
    assert main(["population", str(tmp_path / "spec.yaml"), "--root", str(tmp_path)]) == 0
    result = result_of(tmp_path)
    assert result["ending"] in ("fitted", "partly-fitted")
    assert result["written"] == "fixture-pop-invented-arrivals"
    params = yaml.safe_load(
        (
            tmp_path
            / "content"
            / "populations"
            / "fixture-pop-invented-arrivals"
            / "parameters.yaml"
        ).read_text()
    )
    by_name = {p["name"]: p for p in params["parameters"]}
    assert by_name["walk-in-per-day"]["value"]["value"] == 75.0
    table = by_name["urgency-shares"]["value"]["table"]
    assert sum(table.values()) == 1.0 or abs(sum(table.values()) - 1.0) < 1e-9
    assert table["1"] > 0.1
    assert "population/treat-time/median" in result["heldBack"]
    assert "population/walk-in-per-day/value" in result["frozen"]
    assert "population/treat-time/median" not in result["frozen"]
    report = (tmp_path / "calibrator" / "calibrations" / "arrive" / "report.md").read_text()
    assert "arrivals" in report and "walk-in-per-day" in report


def test_nothing_to_change_still_writes_the_result(tmp_path: Path) -> None:
    world(tmp_path, {"arrivals": (ARRIVALS, 60.0, 6.0), "urgent": (URGENT, 0.1, 0.04)})
    assert main(["population", str(tmp_path / "spec.yaml"), "--root", str(tmp_path)]) == 0
    result = result_of(tmp_path)
    assert result["ending"] == "unchanged" and result["written"] is None
    assert result["population"] == "fixture-pop"
    assert result["frozen"] and result["heldBack"] == ["population/treat-time/median"]


def test_a_conversion_whose_units_do_not_agree_is_refused_in_preflight(tmp_path: Path) -> None:
    world(
        tmp_path,
        {"arrivals": (ARRIVALS, 75.0, 4.0)},
        sets_what=[
            {
                "figure": "arrivals",
                "address": "population/walk-in-per-day/value",
                "figure_unit": "minutes",
                "setting_unit": "per_day",
            }
        ],
    )
    assert (
        main(
            ["population", str(tmp_path / "spec.yaml"), "--root", str(tmp_path), "--preflight-only"]
        )
        == 2
    )
