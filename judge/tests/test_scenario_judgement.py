# SPDX-License-Identifier: Apache-2.0
"""A scenario judged (0.10.1, WardLab request 5): ``wardsim-judge scenario --name scenario-1``
writes ``wardsim.scenario-judgement/1`` — each measure's unit and direction, both sides by seed,
paired differences with the flow judgement's interval, the cases, and the cases that differ."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.run_set import RunOutcome, RunSet, RunSetIndex
from wardsim_contracts.scenario_judgement import ScenarioJudgement

from wardsim_judge.cli import main
from wardsim_judge.judging import JudgingError
from wardsim_judge.scenario_judging import judge_scenario


def _sibling(name: str) -> Any:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        f"judge_scenario_{name}", Path(__file__).with_name(f"{name}.py")
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_hand = _sibling("test_scenario1")
FIXTURE = _sibling("test_judging").FIXTURE
HOUR = 3600.0


def bundle(target: Path, seed: int, entries: list[dict[str, Any]], *, attached: bool) -> Path:
    """A closed, clinical bundle whose log is ``entries``."""
    shutil.copytree(FIXTURE, target)
    identity = json.loads((target / "identity.json").read_text())
    text = "".join(json.dumps(e) + "\n" for e in entries)
    identity.update(
        seed=seed,
        mechanisms=["clinical"],
        measuredFrom=0.0,
        measuredTo=None,
        simulationDigest=hashlib.sha256(f"{seed}{attached}{text}".encode()).hexdigest(),
    )
    if attached:
        identity["runSpec"] = {**identity["runSpec"], "attached": ["sys"]}
    (target / "identity.json").write_text(json.dumps(identity))
    (target / "opening.ndjson").write_text("")
    (target / "log.ndjson").write_text(text)
    return target


def run_set(
    tmp_path: Path,
    name: str,
    logs: dict[int, list[list[dict[str, Any]]]],
    *,
    attached: bool = False,
) -> Path:
    """A run-set index of ``logs``: seed -> one log per repeat."""
    runs = [
        RunOutcome(
            seed=seed,
            status="ran",
            repeat=r,
            bundle=str(bundle(tmp_path / name / f"{seed}-{r}", seed, log, attached=attached)),
        )
        for seed, repeats in sorted(logs.items())
        for r, log in enumerate(repeats)
    ]
    extra: dict[str, Any] = {}
    if attached:
        extra = {
            "attached": ["sys"],
            "declaredDifference": {"baseline": "b", "kind": "attached", "description": "sys"},
        }
    spec = RunSet.model_validate({"manifest": "invented", "seeds": sorted(logs), **extra})
    index = RunSetIndex(
        contract="wardsim.run-set-index/2", run_set=spec, build="test", runs=tuple(runs)
    )
    path = tmp_path / f"{name}.index.json"
    path.write_text(index.model_dump_json(by_alias=True))
    return path


def measures(judgement: ScenarioJudgement) -> dict[str, Any]:
    return {m.name: m for m in judgement.measures}


def test_a_pair_gives_differences_an_interval_a_direction_and_the_cases_that_differ(
    tmp_path: Path,
) -> None:
    late = run_set(tmp_path, "late", {s: [_hand.log(late=True)] for s in (1, 2, 3)})
    soon = run_set(tmp_path, "soon", {s: [_hand.log(late=False)] for s in (1, 2, 3)}, attached=True)
    judgement = judge_scenario("scenario-1", late, soon)
    m = measures(judgement)
    wait = m["sign-to-response"]
    assert (wait.unit, wait.worse, wait.status) == ("hours, median", "higher", "compared")
    assert wait.baseline_by_seed == {"1": 4.0, "2": 4.0, "3": 4.0}
    assert wait.by_seed == {"1": 0.5, "2": 0.5, "3": 0.5}
    assert wait.paired_differences == {"1": -3.5, "2": -3.5, "3": -3.5}
    assert wait.seeds_used == 3 and wait.difference == -3.5 and wait.shown is True
    assert wait.interval is not None and wait.interval.method.startswith("paired differences")
    moved = m["unplanned-critical-care"]
    assert moved.worse == "higher"
    assert [c.subject for c in moved.differing["1"].only_in_baseline] == ["A"]
    assert moved.differing["1"].only_in_test == ()
    assert [c.subject for c in moved.cases["baseline"]["1"]] == ["C", "A"]
    assert m["serious-episodes"].worse == "neither" and m["harm-assumed"].assumed
    assert judgement.reference is not None and judgement.reference.kind == "baseline"
    assert {j.role for j in judgement.judged} == {"baseline", "test"}
    # It is the contract, written and read back.
    out = tmp_path / "out.json"
    assert (
        main(
            [
                "scenario",
                "--name",
                "scenario-1",
                "--baseline",
                str(late),
                "--run",
                str(soon),
                "--out",
                str(out),
            ]
        )
        == 0
    )
    again = ScenarioJudgement.model_validate_json(out.read_text())
    assert again.contract == "wardsim.scenario-judgement/1" and again.identity == judgement.identity
    assert "| sign-to-response | hours, median | higher |" in out.with_suffix(".md").read_text()


def test_a_seed_missing_a_measure_on_one_side_gives_no_difference_for_it(tmp_path: Path) -> None:
    quiet = [e for e in _hand.log(late=True) if e["payload"].get("event") != "effect"]
    base = run_set(
        tmp_path, "b", {1: [_hand.log(late=True)], 2: [quiet], 3: [_hand.log(late=True)]}
    )
    test = run_set(tmp_path, "t", {s: [_hand.log(late=False)] for s in (1, 2, 3)}, attached=True)
    wait = measures(judge_scenario("scenario-1", base, test))["sign-to-response"]
    assert wait.baseline_by_seed is not None and wait.baseline_by_seed["2"] is None
    assert set(wait.paired_differences) == {"1", "3"} and wait.seeds_used == 2


def test_repeats_of_a_seed_are_averaged_with_their_spread_within_the_seed(tmp_path: Path) -> None:
    """Before 0.10.1 the command refused repeats; now they are averaged, as the flow judgement
    averages them, and how much they differ is said."""
    one = run_set(tmp_path, "r", {1: [_hand.log(late=True), _hand.log(late=False)]})
    judgement = judge_scenario("scenario-1", one)
    wait = measures(judgement)["sign-to-response"]
    assert wait.status == "measured" and wait.by_seed == {"1": 2.25}
    assert wait.within_seed_spread["run"]["1"] > 0
    assert {c.repeat for c in wait.cases["run"]["1"]} == {1, 2}
    assert judgement.reference is None


def test_scenario_1_is_the_short_form_and_an_unknown_scenario_is_refused(
    tmp_path: Path, capsys: Any
) -> None:
    one = run_set(tmp_path, "one", {1: [_hand.log(late=True)]})
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert main(["scenario-1", "--baseline", str(one), "--out", str(a)]) == 0
    assert main(["scenario", "--name", "scenario-1", "--baseline", str(one), "--out", str(b)]) == 0
    assert a.read_text() == b.read_text()
    with pytest.raises(JudgingError, match="no scenario 'scenario-9'"):
        judge_scenario("scenario-9", one)


def test_describe_lists_each_scenario_its_mechanisms_and_its_measures(capsys: Any) -> None:
    assert main(["describe"]) == 0
    described = json.loads(capsys.readouterr().out)
    assert "scenario" in described["commands"]
    (scenario,) = [s for s in described["scenarios"] if s["name"] == "scenario-1"]
    assert scenario["mechanisms"] == ["clinical"]
    by_name = {m["name"]: m for m in scenario["measures"]}
    assert len(by_name) == 11
    assert by_name["team-calls-needless"] == {
        **by_name["team-calls-needless"],
        "unit": "share of calls",
        "worse": "higher",
    }
