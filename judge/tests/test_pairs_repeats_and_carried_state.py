# SPDX-License-Identifier: Apache-2.0
"""Part 4, H82: the judge's part of the trial runner. Repeats of a seed are averaged before
pairing and their spread reported; runs that carried state get no interval; throughput first."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from wardsim_contracts.run_set import RunOutcome, RunSet, RunSetIndex

from wardsim_judge.pairs import judge_pair
from wardsim_judge.report import baseline_report


def _sibling(name: str) -> Any:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        f"judge_repeats_{name}", Path(__file__).with_name(f"{name}.py")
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
    repeats: int = 1,
    attached: bool = False,
    dependent: bool | None = None,
) -> Path:
    runs = []
    for seed in seeds:
        for repeat in range(repeats):
            target = tmp_path / name / f"seed-{seed}-r{repeat}"
            shutil.copytree(FIXTURE, target)
            identity = json.loads((target / "identity.json").read_text())
            identity["seed"] = seed
            if attached:
                identity["runSpec"] = {
                    **identity["runSpec"],
                    "attached": ["sys"],
                    "attachOptions": {"sys": {"options": "o"}},
                }
            (target / "identity.json").write_text(json.dumps(identity))
            runs.append(RunOutcome(seed=seed, status="ran", repeat=repeat, bundle=str(target)))
    extra: dict[str, Any] = {}
    if attached:
        extra = {
            "attached": ["sys"],
            "declaredDifference": {
                "baseline": "base.index.json",
                "kind": "attached",
                "description": "a system",
            },
        }
    spec = RunSet.model_validate({"manifest": "invented", "seeds": list(seeds), **extra})
    index = RunSetIndex(
        contract="wardsim.run-set-index/2",
        run_set=spec,
        build="test",
        runs=tuple(runs),
        dependent=dependent,
    )
    path = tmp_path / f"{name}.index.json"
    path.write_text(index.model_dump_json(by_alias=True))
    return path


def test_three_repeats_of_a_seed_give_its_spread_within_the_seed(tmp_path: Path) -> None:
    base = side(tmp_path, "base")
    test = side(tmp_path, "test", repeats=3, attached=True)
    judgement, _ = judge_pair(base, test, DEFINITIONS)
    compared = [m for m in judgement.measures if m.status == "compared"]
    assert compared
    # The same bundle three times: the spread within a seed is there, and zero.
    spread = [m for m in compared if m.within_seed_spread]
    assert spread and all(
        v == 0.0
        for m in spread
        for by_seed in m.within_seed_spread.values()
        for v in by_seed.values()
    )
    assert len(judgement.judged) == 3 + 9
    assert "How much the system differs from itself" in baseline_report(judgement)


def test_runs_that_carried_state_get_differences_and_no_interval(tmp_path: Path) -> None:
    base = side(tmp_path, "base")
    test = side(tmp_path, "test", attached=True, dependent=True)
    judgement, _ = judge_pair(base, test, DEFINITIONS)
    compared = [m for m in judgement.measures if m.status == "compared"]
    assert compared and all(m.interval is None and m.paired_differences for m in compared)


def test_the_report_asks_first_whether_the_hospital_did_the_same_work(tmp_path: Path) -> None:
    judgement, _ = judge_pair(side(tmp_path, "b"), side(tmp_path, "t", attached=True), DEFINITIONS)
    report = baseline_report(judgement)
    assert report.index("Did the hospital do the same work?") < report.index("## Outcomes")
    assert report.index("## Guards") < report.index("## Outcomes")


def test_dependent_runs_list_no_measure_as_unmoved(tmp_path: Path) -> None:
    """With no interval, a measure was not tested, so it is not "unmoved" (part 4 review)."""
    base = side(tmp_path, "base")
    test = side(tmp_path, "test", attached=True, dependent=True)
    judgement, _ = judge_pair(base, test, DEFINITIONS)
    report = baseline_report(judgement)
    section = report.split("## What nothing moved", 1)[1].split("##", 1)[0]
    listed = [line[2:] for line in section.splitlines() if line.startswith("- ")]
    assert not any((m.description or m.name) in listed for m in judgement.measures)


def test_repeats_average_their_cases(tmp_path: Path) -> None:
    """Three repeats of a seed are one seed's cases, not three times them (part 4 review)."""
    from wardsim_judge.bundles import open_bundle
    from wardsim_judge.pairs import measure_groups

    side(tmp_path, "one", seeds=(5,), repeats=3)
    bundles = [open_bundle(tmp_path / "one" / f"seed-5-r{r}") for r in range(3)]
    once, _ = measure_groups([bundles[:1]], DEFINITIONS)
    thrice, _ = measure_groups([bundles], DEFINITIONS)
    assert {k: v.cases for k, v in once[5].items()} == {k: v.cases for k, v in thrice[5].items()}
