# SPDX-License-Identifier: Apache-2.0
"""A pair one side of which was told which baseline run it is paired with (0.12.1; decisions 492
to 495): the judge reads it from that side's own index, says so in ``reference.told`` and in a
note, and a judgement of any other pair has the identity it had before."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.run_set import TOLD_WORDS
from wardsim_contracts.scenario_judgement import ScenarioJudgement

from wardsim_judge.judging import canonical_digest
from wardsim_judge.pairs import judge_pair
from wardsim_judge.report import baseline_report
from wardsim_judge.scenario_judging import judge_scenario, scenario_report


def _sibling(name: str) -> Any:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        f"judge_told_{name}", Path(__file__).with_name(f"{name}.py")
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_pairs = _sibling("test_pairs")
_scenario = _sibling("test_scenario_judgement")
WORDS = TOLD_WORDS["baseline"]


def pair(how: str, folder: Path) -> tuple[Path, Path]:
    """A pair the judge accepts, with something attached to the test side."""
    if how == "flow":
        declared = {"baseline": "base", "kind": "attached", "description": "sys"}
        return (
            _pairs.side(folder, "base"),
            _pairs.side(
                folder,
                "test",
                spec_change={"attached": ["sys"]},
                run_set={"attached": ["sys"], "declaredDifference": declared},
            ),
        )
    late = {s: [_scenario._hand.log(late=True)] for s in (1, 2, 3)}
    soon = {s: [_scenario._hand.log(late=False)] for s in (1, 2, 3)}
    return (
        _scenario.run_set(folder, "base", late),
        _scenario.run_set(folder, "test", soon, attached=True),
    )


def judged(how: str, base: Path, test: Path) -> tuple[Any, str]:
    if how == "flow":
        judgement, _ = judge_pair(base, test, _pairs.DEFINITIONS)
        return judgement, baseline_report(judgement)
    scenario = judge_scenario("scenario-1", base, test)
    return scenario, scenario_report(scenario)


def tell(index: Path) -> None:
    body = json.loads(index.read_text())
    assert "told" not in body  # nothing is written for an arm that was not told
    index.write_text(json.dumps({**body, "told": ["baseline"]}))


@pytest.mark.parametrize("how", ["flow", "scenario"])
@pytest.mark.parametrize("side", ["test", "baseline"])
def test_a_judgement_says_which_side_was_told_and_is_another_judgement(
    tmp_path: Path, how: str, side: str
) -> None:
    base, test = pair(how, tmp_path)
    plain, plain_report = judged(how, base, test)
    tell(test if side == "test" else base)
    told, report = judged(how, base, test)
    assert told.reference.told == {side: ("baseline",)}
    assert f"the {side} side was {WORDS}" in told.notes and WORDS in report
    assert WORDS not in plain_report
    assert told.measures == plain.measures  # it is marked, and measured no differently
    assert told.identity != plain.identity


@pytest.mark.parametrize("how", ["flow", "scenario"])
def test_a_judgement_of_a_pair_not_told_has_the_identity_it_had_before(
    tmp_path: Path, how: str
) -> None:
    judgement, _ = judged(how, *pair(how, tmp_path))
    # As 0.12.0 made it, from the reference's fields of then.
    reference: dict[str, Any] = {
        "kind": "baseline",
        "standard": None,
        "digest": None,
        "declaredDifference": "attached: sys",
        "method": judgement.reference.method,
        **({"chain": []} if how == "scenario" else {}),
    }
    body = {
        "judge": judgement.judge.model_dump(mode="json", by_alias=True),
        **({"scenario": "scenario-1"} if how == "scenario" else {}),
        "reference": reference,
        "judged": sorted([j.role, j.seed, j.digest] for j in judgement.judged),
    }
    assert judgement.identity == canonical_digest(body)
    assert "told" not in json.loads(judgement.model_dump_json(by_alias=True))["reference"]


def test_one_told_run_set_judged_on_a_scenario_alone_says_so(tmp_path: Path) -> None:
    _, test = pair("scenario", tmp_path)
    tell(test)
    judgement: ScenarioJudgement = judge_scenario("scenario-1", test)
    assert judgement.reference is None
    assert any(WORDS in note for note in judgement.notes)
