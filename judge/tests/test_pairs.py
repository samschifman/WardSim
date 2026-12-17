# SPDX-License-Identifier: Apache-2.0
"""Part 3, H68: judging a pair of run sets that differ in one declared way."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.run_set import RunOutcome, RunSet, RunSetIndex

from wardsim_judge.judging import JudgingError
from wardsim_judge.pairs import judge_pair, t_critical


def _sibling(name: str) -> Any:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        f"judge_{name}", Path(__file__).with_name(f"{name}.py")
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_judging = _sibling("test_judging")
DEFINITIONS, FIXTURE = _judging.DEFINITIONS, _judging.FIXTURE


def side(
    tmp_path: Path,
    name: str,
    seeds: tuple[int, ...] = (5, 6, 7),
    *,
    spec_change: dict[str, Any] | None = None,
    run_set: dict[str, Any] | None = None,
) -> Path:
    runs = []
    for seed in seeds:
        target = tmp_path / name / f"seed-{seed}"
        shutil.copytree(FIXTURE, target)
        identity = json.loads((target / "identity.json").read_text())
        identity["seed"] = seed
        identity["runSpec"] = {**identity["runSpec"], **(spec_change or {})}
        (target / "identity.json").write_text(json.dumps(identity))
        runs.append(RunOutcome(seed=seed, status="ran", bundle=str(target)))
    spec = RunSet.model_validate({"manifest": "invented", "seeds": list(seeds), **(run_set or {})})
    index = RunSetIndex(run_set=spec, build="test", runs=tuple(runs))
    path = tmp_path / f"{name}.index.json"
    path.write_text(index.model_dump_json(by_alias=True))
    return path


def test_a_set_paired_with_itself_shows_zero_on_every_measure(tmp_path: Path) -> None:
    base = side(tmp_path, "base")
    again = side(
        tmp_path, "again", run_set={"declaredDifference": {"baseline": "base", "kind": "none"}}
    )
    judgement, markers = judge_pair(base, again, DEFINITIONS)
    compared = [m for m in judgement.measures if m.status == "compared"]
    assert compared
    for m in compared:
        assert m.difference == 0.0 and m.shown is False
        assert set(m.paired_differences.values()) == {0.0}
    assert judgement.reference.kind == "baseline"
    assert "Student" in str(judgement.reference.method)
    assert len(markers) == 1  # one test run id: the copies share one


def test_different_seeds_are_refused(tmp_path: Path) -> None:
    with pytest.raises(JudgingError, match="seeds"):
        judge_pair(side(tmp_path, "a"), side(tmp_path, "b", (5, 6, 8)), DEFINITIONS)


def test_an_undeclared_parameter_change_is_refused(tmp_path: Path) -> None:
    with pytest.raises(JudgingError, match="parameters"):
        judge_pair(
            side(tmp_path, "a"),
            side(tmp_path, "b", spec_change={"parameters": "other"}),
            DEFINITIONS,
        )


@pytest.mark.parametrize("field", [{"warmUp": "2d"}, {"start": "2027-04-01T00:00:00+00:00"}])
def test_a_different_warm_up_or_calendar_start_is_refused(
    tmp_path: Path, field: dict[str, Any]
) -> None:
    with pytest.raises(JudgingError, match="differ"):
        judge_pair(side(tmp_path, "a"), side(tmp_path, "b", run_set=field), DEFINITIONS)


def test_a_declared_difference_the_bundles_do_not_show_is_refused(tmp_path: Path) -> None:
    declared = {
        "declaredDifference": {"baseline": "a", "kind": "attached"},
        "attached": ["scripted-client"],
    }
    with pytest.raises(JudgingError, match="does not show"):
        judge_pair(side(tmp_path, "a"), side(tmp_path, "b", run_set=declared), DEFINITIONS)


def test_a_declared_difference_that_shows_is_accepted(tmp_path: Path) -> None:
    declared = {
        "declaredDifference": {"baseline": "a", "kind": "attached"},
        "attached": ["scripted-client"],
    }
    judgement, _ = judge_pair(
        side(tmp_path, "a"),
        side(tmp_path, "b", spec_change={"attached": ["scripted-client"]}, run_set=declared),
        DEFINITIONS,
    )
    assert judgement.reference.declared_difference is not None
    assert judgement.reference.declared_difference.startswith("attached")


ATTACHED = {
    "declaredDifference": {"baseline": "a", "kind": "attached"},
    "attached": ["sys"],
}
CLOCK = {"tailSeconds": 0.5, "maxHoldSeconds": 1800.0}


def test_an_attached_run_with_a_clock_setting_is_judged_against_nothing_attached(
    tmp_path: Path,
) -> None:
    """Decision 406 (WardLab's request of 17 December 2026): a trial that sets its clock is
    judged. The clock waits only for what is attached, and the baseline has nothing."""
    judgement, _ = judge_pair(
        side(tmp_path, "a"),
        side(tmp_path, "b", spec_change={"attached": ["sys"], "clock": CLOCK}, run_set=ATTACHED),
        DEFINITIONS,
    )
    assert judgement.reference.declared_difference is not None


def test_two_attached_runs_with_different_clocks_are_refused(tmp_path: Path) -> None:
    """Both sides waited for something: a different clock is a difference of its own."""
    a = side(tmp_path, "a", spec_change={"attached": ["one"], "clock": CLOCK}, run_set=ATTACHED)
    b = side(
        tmp_path,
        "b",
        spec_change={"attached": ["sys"], "clock": {**CLOCK, "tailSeconds": 2.0}},
        run_set={**ATTACHED, "attached": ["sys"]},
    )
    with pytest.raises(JudgingError, match="clock"):
        judge_pair(a, b, DEFINITIONS)


def test_a_clock_setting_is_refused_under_any_other_declared_difference(tmp_path: Path) -> None:
    declared = {"declaredDifference": {"baseline": "a", "kind": "overrides"}}
    with pytest.raises(JudgingError, match="clock"):
        judge_pair(
            side(tmp_path, "a"),
            side(
                tmp_path, "b", spec_change={"parameters": "other", "clock": CLOCK}, run_set=declared
            ),
            DEFINITIONS,
        )


def test_baseline_and_test_swapped_is_a_different_judgement(tmp_path: Path) -> None:
    a = side(tmp_path, "a")
    b = side(tmp_path, "b", run_set={"declaredDifference": {"baseline": "a", "kind": "none"}})
    one, _ = judge_pair(a, b, DEFINITIONS)
    a2 = side(tmp_path, "a2", run_set={"declaredDifference": {"baseline": "b", "kind": "none"}})
    other, _ = judge_pair(b, a2, DEFINITIONS)
    roles = {(j.role, j.path) for j in one.judged}
    assert roles != {(j.role, j.path) for j in other.judged}


def test_the_interval_uses_students_t() -> None:
    assert t_critical(4) == pytest.approx(2.776)
