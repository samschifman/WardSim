# SPDX-License-Identifier: Apache-2.0
"""An arm told which baseline run it is paired with (0.12.1; decisions 492 to 495): what each
card carries, that the baseline is always there first, what is refused, and that whatever is read
of such an arm says so."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.attachment import KEPT, RunCard, kept_run_card
from wardsim_contracts.run_set import TOLD_WORDS, RunSet, RunSetIndex

from wardsim_trial.cli import main
from wardsim_trial.spec import SpecError, load
from wardsim_trial.trial import Trial, TrialError

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_lanes import Lanes, lanes  # noqa: E402, F401
from test_trial import Harness, harness, spec_file, system  # noqa: E402, F401

WORDS = TOLD_WORDS["baseline"]
#: Every field of a card as 0.12.0 wrote it, to an arm with no carried state.
CARD_OF_0_12_0 = {
    "contract",
    "trial",
    "arm",
    "ordinal",
    "attempt",
    "run",
    "api",
    "fhir",
    "stream",
    "label",
    "state",
    "options",
    "graceSeconds",
}


def told_spec(folder: Path, **change: Any) -> Path:
    arms = [
        {"name": "baseline"},
        {"name": "hindsight", "attached": system(), "tell": ["baseline"]},
        {"name": "ordinary", "attached": system()},
    ]
    comparisons = [
        {"baseline": "baseline", "test": "hindsight"},
        {"baseline": "baseline", "test": "ordinary"},
    ]
    return spec_file(folder, **{"arms": arms, "comparisons": comparisons, **change})


def cards(trial: Trial, arm: str) -> dict[int, dict[str, Any]]:
    """The kept run card of each of an arm's runs, by seed."""
    return {
        e.seed: json.loads(
            (trial.record / "runs" / arm / f"seed-{e.seed}-r0-a1" / "run-card.json").read_text()
        )
        for e in trial.ledger.entries
        if e.arm == arm
    }


def judged_baselines(pair: dict[str, Any]) -> dict[int, str]:
    """By seed, the digest a judge reads from each baseline bundle of the pair."""
    return {
        r["seed"]: json.loads((Path(r["bundle"]) / "identity.json").read_text())["simulationDigest"]
        for r in pair["runs"]
    }


@pytest.mark.parametrize("count", [1, 2])
def test_each_run_of_a_told_arm_names_its_seeds_baseline_which_is_there_first(
    lanes: Lanes,  # noqa: F811
    tmp_path: Path,
    count: int,
) -> None:
    lanes.meet(count)
    trial = lanes.trial(
        told_spec(tmp_path / "spec", seeds=[1, 2, 3, 4], stack={"managed": {"lanes": count}})
    )
    # When each run was begun, was its seed's baseline there, with its digest?
    begun: list[bool] = []
    add = trial.ledger.add

    def watched(entry: Any) -> None:
        arm = trial.spec.arm("hindsight")
        begun.append(trial.paired_baseline(arm, entry.seed) is not None)
        add(entry)

    trial.ledger.add = watched  # type: ignore[method-assign]
    assert trial.run() == "judged"
    assert begun == [True] * 8
    for pair in lanes.judge.pairs:
        baselines = judged_baselines(pair[0])
        assert len(set(baselines.values())) == 4
        assert {s: c["baseline"]["digest"] for s, c in cards(trial, "hindsight").items()} == (
            baselines
        )


def test_an_arm_not_told_is_given_and_leaves_what_0_12_0_did(
    harness: Harness,  # noqa: F811
    tmp_path: Path,
) -> None:
    trial = harness.trial(told_spec(tmp_path / "spec", seeds=[1, 2, 3]))
    assert trial.run() == "judged"
    kept = {k for k, how in KEPT["RunCard"].items() if how == "always"} & CARD_OF_0_12_0
    assert all(set(c) == kept for c in cards(trial, "ordinary").values())
    card = {k: "x" for k in CARD_OF_0_12_0 - {"contract", "options", "state"}}
    given = RunCard.model_validate({**card, "ordinal": 0, "attempt": 1, "graceSeconds": 5})
    assert set(given.model_dump(mode="json", by_alias=True)) == CARD_OF_0_12_0
    assert "baseline" not in json.loads(given.model_dump_json(by_alias=True))
    assert "baseline" not in kept_run_card(given)
    assert "tell" not in trial.pin().arms["ordinary"]
    assert trial.pin().arms["hindsight"]["tell"] == "baseline"
    plain = json.loads((trial.record / "arms" / "ordinary" / "index.json").read_text())
    assert "told" not in plain


def test_an_index_and_a_pin_with_nothing_told_still_load() -> None:
    run_set = RunSet(manifest="m", seeds=(1,))
    old = {"runSet": run_set.model_dump(mode="json", by_alias=True), "build": "b", "runs": []}
    index = RunSetIndex.model_validate(old)
    assert index.told == () and "told" not in index.model_dump(by_alias=True)


def test_the_baselines_digest_is_the_stacks_when_the_gate_sent_them_there(
    harness: Harness,  # noqa: F811
    tmp_path: Path,
) -> None:
    harness.stack.differ = True
    trial = harness.trial(told_spec(tmp_path / "spec", seeds=[1, 2, 3]))
    assert trial.run() == "judged"
    pair = harness.judge.pairs[0][0]
    assert all("headless" not in str(r["bundle"]) for r in pair["runs"])
    named = {s: c["baseline"]["digest"] for s, c in cards(trial, "hindsight").items()}
    assert named == judged_baselines(pair)


def test_a_told_run_whose_seed_has_no_baseline_is_not_made_and_the_log_says_why(
    harness: Harness,  # noqa: F811
    tmp_path: Path,
) -> None:
    made = harness.simulator.run_set

    def one_fails(*args: Any, **kw: Any) -> RunSetIndex:
        index = made(*args, **kw)
        runs = [
            r.model_copy(update={"status": "failed", "bundle": None}) if r.seed == 2 else r
            for r in index.runs
        ]
        return index.model_copy(update={"runs": tuple(runs)})

    harness.simulator.run_set = one_fails  # type: ignore[method-assign]
    trial = harness.trial(told_spec(tmp_path / "spec", seeds=[1, 2, 3, 4]))
    said: list[str] = []
    trial.log = said.append
    assert trial.run() == "judged"
    ran = [(e.arm, e.seed) for e in trial.ledger.entries]
    assert ("hindsight", 2) not in ran and ("ordinary", 2) in ran
    assert any("hindsight seed 2 r0: not made" in line for line in said)
    assert "hindsight: not made" in (trial.record / "report.md").read_text()


def test_the_report_the_index_and_the_runs_own_log_say_the_arm_was_told(
    harness: Harness,  # noqa: F811
    tmp_path: Path,
) -> None:
    notes: list[dict[str, Any]] = []
    harness.stack.note = lambda note, **detail: notes.append(detail)  # type: ignore[method-assign]
    trial = harness.trial(told_spec(tmp_path / "spec", scenarios=["scenario-x"]))
    assert trial.run() == "judged"
    report = (trial.record / "report.md").read_text()
    top, *sections = report.split("\n## ")
    mark = f"**hindsight: {WORDS}.**"
    assert mark in top and "**ordinary:" not in report
    for section in sections:
        if section.startswith("Comparison "):
            assert (mark in section) == ("baseline-vs-hindsight" in section.splitlines()[0])
    told, plain = (b for _, b in harness.judge.pairs)
    assert told["told"] == ["baseline"] and "told" not in plain
    assert {n["arm"]: n.get("told") for n in notes} == {
        "hindsight": ["baseline"],
        "ordinary": None,
    }


@pytest.mark.parametrize("told_first", [True, False])
def test_the_option_is_pinned_and_a_changed_file_cannot_take_the_mark_off(
    harness: Harness,  # noqa: F811
    tmp_path: Path,
    told_first: bool,
) -> None:
    spec = told_spec(tmp_path / "spec", seeds=[1, 2, 3])
    with_it = spec.read_text()
    changed = yaml.safe_load(with_it)
    del changed["arms"][1]["tell"]
    without = yaml.safe_dump(changed)
    spec.write_text(with_it if told_first else without)
    harness.trial(spec).run()
    spec.write_text(without if told_first else with_it)
    with pytest.raises(TrialError, match="hindsight: tell"):
        harness.trial(spec).run()
    again = harness.trial(spec)
    assert again.judge_and_report() == "judged"
    assert (WORDS in (again.record / "report.md").read_text()) == told_first


def test_a_told_arm_is_not_added_to_a_trial_already_pinned(
    harness: Harness,  # noqa: F811
    tmp_path: Path,
) -> None:
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    assert harness.trial(spec).run() == "judged"
    told_spec(tmp_path / "spec", seeds=[1, 2, 3])
    with pytest.raises(TrialError, match="hindsight: tell"):
        harness.trial(spec).run()


BASE = {"name": "baseline"}
TOLD = {"name": "told", "tell": ["baseline"]}


@pytest.mark.parametrize(
    ("arms", "comparisons", "reason"),
    [
        (
            [{"name": "a", "attached": system()}, TOLD],
            [("a", "told")],
            "nothing is attached to it",
        ),
        (
            [BASE, {**TOLD, "attached": system()}, {"name": "b", "attached": system()}],
            [("baseline", "b"), ("told", "b")],
            "the test of no comparison",
        ),
        (
            [BASE, {"name": "other"}, {**TOLD, "attached": system()}],
            [("baseline", "told"), ("other", "told")],
            "more than one baseline arm (baseline, other)",
        ),
        (
            [{"name": "a", "attached": system()}, {**TOLD, "attached": system()}],
            [("a", "told")],
            "its baseline arm a has something attached",
        ),
        (
            [BASE, {**TOLD, "attached": system(), "tell": ["baseline", "baseline"]}],
            [("baseline", "told")],
            "named twice",
        ),
    ],
)
def test_check_refuses_an_arm_that_cannot_be_told_and_says_why(
    tmp_path: Path, arms: list[Any], comparisons: list[tuple[str, str]], reason: str
) -> None:
    pairs = [{"baseline": a, "test": b} for a, b in comparisons]
    with pytest.raises(SpecError) as refused:
        load(spec_file(tmp_path, arms=arms, comparisons=pairs))
    assert reason in str(refused.value)


def test_check_says_which_arm_is_told(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", str(told_spec(tmp_path))]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [WORDS in line for line in lines if line.startswith("  arm ")] == [False, True, False]
