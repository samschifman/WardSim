# SPDX-License-Identifier: Apache-2.0
"""Part 3, H72 (rule 18): adding a standard, a region, a country or a judge is adding files, not
changing code. Each case uses invented data; no tool's code is touched."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

import yaml

from wardsim_judge.judging import judge_against_standard, resolve_standard
from wardsim_judge.measures import load_definitions

ROOT = Path(__file__).resolve().parents[2]
STANDARDS = ROOT / "standards"
FIXTURE = Path(__file__).parent / "fixtures" / "bundle-invented"
SOURCES = (
    "id,citation,url,opened,what,population,year,note\n"
    "s1,invented,https://example.invalid,2026-12-15,x,x,2026,\n"
)


def write_standard(folder: Path, data: dict[str, Any]) -> Path:
    folder.mkdir(parents=True)
    (folder / "standard.yaml").write_text(yaml.safe_dump(data))
    (folder / "sources.csv").write_text(SOURCES)
    return folder


def test_a_second_region_extending_the_national_standard_is_one_folder(tmp_path: Path) -> None:
    root = tmp_path / "standards"
    shutil.copytree(STANDARDS / "us-national", root / "us-national")
    national = yaml.safe_load((root / "us-national" / "standard.yaml").read_text())
    ward = next(f for f in national["what_happens"] if f["id"] == "ward-occupancy")
    region = write_standard(
        root / "invented-region",
        {
            "standard": "invented-region",
            "description": "x",
            "place": "An invented region",
            "extends": "us-national",
            "what_happens": [{**ward, "figure": 0.7, "band": [0.65, 0.75], "source": "s1"}],
            "fills": [{"figure": "critical-care-stay", "use": "none", "why": "no regional figure"}],
        },
    )
    resolved = resolve_standard(region)
    origin = {f.id: o for _, f, o in resolved.figures}
    assert origin["ward-occupancy"] == "invented-region"
    assert origin["critical-care-occupancy"] == "us-national"
    assert "critical-care-stay" not in origin


def test_another_country_with_a_measure_the_judge_had_no_definition_for(tmp_path: Path) -> None:
    """A standard that stands alone, using a measure of an existing form (a duration between two
    of the invented hospital's points) that the judge had no definition for: one file under the
    standards and one beside the judge's measures."""
    spec = {
        "form": "duration",
        "start": "seen",
        "stop": "treated",
        "statistic": "median",
        "unit": "minutes",
        "still_in_care": "excluded",
        "open_at_start": "excluded",
    }
    country = write_standard(
        tmp_path / "standards" / "invented-country",
        {
            "standard": "invented-country",
            "description": "x",
            "place": "An invented country",
            "what_happens": [
                {
                    "id": "seen-to-treated",
                    "description": "x",
                    "measure": spec,
                    "figure": 30.0,
                    "band": [0.0, 1000.0],
                    "source": "s1",
                    "fewest_cases": 1,
                }
            ],
        },
    )
    measures = tmp_path / "measures"
    shutil.copytree(ROOT / "judge" / "measures", measures)
    before = load_definitions(measures)
    seen = judge_against_standard(country, [FIXTURE], before)
    assert next(m for m in seen.measures if m.figure_id == "seen-to-treated").status == (
        "not_comparable"
    )
    (measures / "invented-country.yaml").write_text(
        yaml.safe_dump(
            {
                "measures": [
                    {"name": "seen-to-treated", "description": "Seen to treated", "spec": spec}
                ]
            }
        )
    )
    after = judge_against_standard(country, [FIXTURE], load_definitions(measures))
    found = next(m for m in after.measures if m.figure_id == "seen-to-treated")
    assert found.status in ("compared", "too_few", "unavailable")
    assert found.status != "not_comparable"


def test_a_calibration_may_name_another_judge() -> None:
    """Shown in the calibrator's tests: the same calibrator, unchanged, completes a calibration
    with a second judge named in the specification (``calibrator/tests/test_hospital_stage.py``,
    whose specification's ``judge`` is ``second_judge.py``)."""
    text = (ROOT / "calibrator" / "tests" / "test_hospital_stage.py").read_text()
    assert "second_judge.py" in text


def test_no_tool_names_a_country_a_region_or_a_standard() -> None:
    names = [p.name for p in STANDARDS.iterdir() if p.is_dir()]
    words = re.compile(
        "|".join([re.escape(n) for n in names] + [r"united states", r"california", r"nhamcs"]),
        re.IGNORECASE,
    )
    found = []
    for folder in (
        "judge/wardsim_judge",
        "calibrator/wardsim_calibrator",
        "shared/wardsim_contracts/wardsim_contracts",
    ):
        for path in sorted((ROOT / folder).rglob("*.py")):
            for number, line in enumerate(path.read_text().splitlines(), start=1):
                if words.search(line):
                    found.append(f"{path.relative_to(ROOT)}:{number}")
    assert found == []
