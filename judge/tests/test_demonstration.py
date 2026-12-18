# SPDX-License-Identifier: Apache-2.0
"""Part 5, H95: a demonstration set-up — busier and sicker than any hospital it was calibrated to —
is never judged against a standard, and a paired judgement of it says what it is."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.run_set import RunOutcome, RunSet, RunSetIndex

from wardsim_judge.judging import (
    DEMONSTRATION_NOTE,
    MEASURES,
    NOT_REVIEWED_NOTE,
    JudgingError,
    judge_against_standard,
)
from wardsim_judge.measures import load_definitions
from wardsim_judge.pairs import judge_pair

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "bundle-invented"
STANDARD = ROOT / "standards" / "us-national"
DEFINITIONS = load_definitions(MEASURES)


def bundle(tmp_path: Path, name: str, seed: int, mechanisms: tuple[str, ...]) -> Path:
    target = tmp_path / name / f"seed-{seed}"
    shutil.copytree(FIXTURE, target)
    identity = json.loads((target / "identity.json").read_text())
    identity["seed"] = seed
    identity["mechanisms"] = sorted({*identity["mechanisms"], *mechanisms})
    (target / "identity.json").write_text(json.dumps(identity))
    return target


def side(tmp_path: Path, name: str, mechanisms: tuple[str, ...], **run_set: Any) -> Path:
    runs = [
        RunOutcome(seed=s, status="ran", bundle=str(bundle(tmp_path, name, s, mechanisms)))
        for s in (5, 6, 7)
    ]
    spec = RunSet.model_validate({"manifest": "invented", "seeds": [5, 6, 7], **run_set})
    path = tmp_path / f"{name}.index.json"
    path.write_text(
        RunSetIndex(run_set=spec, build="test", runs=tuple(runs)).model_dump_json(by_alias=True)
    )
    return path


def test_a_demonstration_is_refused_as_a_basis_for_any_claim_about_a_real_hospital(
    tmp_path: Path,
) -> None:
    runs = [bundle(tmp_path, "demo", s, ("clinical", "demonstration")) for s in (5, 6)]
    with pytest.raises(JudgingError, match="demonstration"):
        judge_against_standard(STANDARD, runs)


def test_two_arms_of_a_demonstration_are_judged_and_the_judgement_says_what_they_are(
    tmp_path: Path,
) -> None:
    mechanisms = ("clinical", "demonstration")
    base = side(tmp_path, "base", mechanisms)
    again = side(
        tmp_path,
        "again",
        mechanisms,
        declaredDifference={"baseline": "base", "kind": "none"},
    )
    judgement, _ = judge_pair(base, again, DEFINITIONS)
    assert DEMONSTRATION_NOTE in judgement.notes
    assert NOT_REVIEWED_NOTE in judgement.notes


def test_a_calibrated_clinical_run_is_judged_and_says_it_is_not_clinically_reviewed(
    tmp_path: Path,
) -> None:
    base = side(tmp_path, "base", ("clinical",))
    again = side(
        tmp_path, "again", ("clinical",), declaredDifference={"baseline": "base", "kind": "none"}
    )
    judgement, _ = judge_pair(base, again, DEFINITIONS)
    assert NOT_REVIEWED_NOTE in judgement.notes and DEMONSTRATION_NOTE not in judgement.notes
