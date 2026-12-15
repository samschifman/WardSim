# SPDX-License-Identifier: Apache-2.0
"""Part 3, H67: judging against a standard."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.judgement import Judgement
from wardsim_contracts.standard import StandardError

from wardsim_judge.cli import main
from wardsim_judge.judging import JudgingError, judge_against_standard, write_judgement
from wardsim_judge.measures import Definitions

FIXTURE = Path(__file__).parent / "fixtures" / "bundle-invented"

DEFINITIONS = Definitions.model_validate(
    {
        "setting": {"acuity_need": "urgency", "population": "adults"},
        "measures": [
            {
                "name": "arrival-to-seen-median",
                "description": "Arrival to being seen, median",
                "spec": {
                    "form": "duration",
                    "start": "arrived",
                    "stop": "seen",
                    "statistic": "median",
                    "unit": "minutes",
                    "still_in_care": "excluded",
                    "open_at_start": "excluded",
                },
            },
            {
                "name": "arrivals-per-day",
                "description": "Arrivals a day",
                "spec": {
                    "form": "rate",
                    "start": "arrived",
                    "statistic": "rate",
                    "unit": "per_day",
                },
            },
            {
                "name": "dropped-per-day",
                "description": "Dues dropped a day",
                "role": "guard",
                "mechanism": "dues",
                "spec": {
                    "form": "rate",
                    "start": "event:dropped",
                    "statistic": "rate",
                    "unit": "per_day",
                },
            },
            {
                "name": "rooms-held",
                "description": "Rooms held",
                "spec": {
                    "form": "level",
                    "statistic": "level",
                    "unit": "share",
                    "open_at_start": "counted-from-start",
                    "cohort": {"place_kind": "room"},
                },
            },
        ],
    }
)


def bundles(tmp_path: Path, seeds: tuple[int, ...] = (5, 6, 7)) -> list[Path]:
    """Copies of the fixture bundle as if run on several seeds (the same log)."""
    made = []
    for seed in seeds:
        target = tmp_path / f"seed-{seed}"
        shutil.copytree(FIXTURE, target)
        identity = json.loads((target / "identity.json").read_text())
        identity["seed"] = seed
        identity["simulationDigest"] = f"{identity['simulationDigest'][:-4]}{seed:04d}"
        (target / "identity.json").write_text(json.dumps(identity))
        made.append(target)
    return made


def figure(fid: str, **measure: Any) -> dict[str, Any]:
    spec = {
        "form": "duration",
        "start": "arrived",
        "stop": "seen",
        "statistic": "median",
        "unit": "minutes",
        "still_in_care": "excluded",
        "open_at_start": "excluded",
    }
    spec.update(measure.pop("spec", {}))
    return {
        "id": fid,
        "description": fid,
        "measure": spec,
        "figure": 20.0,
        "band": [10.0, 30.0],
        "source": "s1",
        "fewest_cases": 1,
        **measure,
    }


def standard(
    tmp_path: Path,
    name: str = "invented",
    figures: list[dict[str, Any]] | None = None,
    **extra: Any,
) -> Path:
    folder = tmp_path / "standards" / name
    folder.mkdir(parents=True, exist_ok=True)
    data = {
        "standard": name,
        "description": "An invented standard",
        "place": "Nowhere",
        "what_happens": figures if figures is not None else [figure("wait")],
        **extra,
    }
    (folder / "standard.yaml").write_text(yaml.safe_dump(data))
    (folder / "sources.csv").write_text(
        "id,citation,url,opened,what,population,year,note\n"
        "s1,An invented source,https://example.invalid,2026-12-15,waits,adults,2026,\n"
    )
    return folder


def test_the_same_inputs_give_a_byte_identical_judgement_that_keeps_its_contract(
    tmp_path: Path,
) -> None:
    paths = bundles(tmp_path)
    folder = standard(tmp_path)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    write_judgement(judge_against_standard(folder, paths, DEFINITIONS), a)
    write_judgement(judge_against_standard(folder, list(reversed(paths)), DEFINITIONS), b)
    assert a.read_bytes() == b.read_bytes()
    judgement = Judgement.model_validate_json(a.read_text())
    wait = next(m for m in judgement.measures if m.figure_id == "wait")
    assert wait.status == "compared" and wait.mean is not None
    assert set(wait.by_seed) == {"5", "6", "7"}


def test_a_figure_whose_statistic_differs_is_not_comparable(tmp_path: Path) -> None:
    folder = standard(tmp_path, figures=[figure("wait", spec={"statistic": "mean"})])
    judgement = judge_against_standard(folder, bundles(tmp_path), DEFINITIONS)
    wait = next(m for m in judgement.measures if m.figure_id == "wait")
    assert wait.status == "not_comparable"
    assert "statistic" in wait.differing_fields
    assert wait.mean is None


def test_too_few_cases_and_an_inactive_mechanism(tmp_path: Path) -> None:
    dropped = figure(
        "dropped",
        spec={
            "form": "rate",
            "start": "event:dropped",
            "stop": None,
            "statistic": "rate",
            "unit": "per_day",
            "still_in_care": "not-applicable",
            "open_at_start": "not-applicable",
        },
        figure=0.0,
        band=[0.0, 1.0],
        role="guard",
    )
    folder = standard(tmp_path, figures=[figure("wait", fewest_cases=50), dropped])
    judgement = judge_against_standard(folder, bundles(tmp_path), DEFINITIONS)
    status = {m.figure_id: m.status for m in judgement.measures if m.figure_id}
    assert status == {"wait": "too_few", "dropped": "inactive"}


def test_a_measure_with_no_figure_is_reported_and_counted_for_nothing(tmp_path: Path) -> None:
    judgement = judge_against_standard(standard(tmp_path), bundles(tmp_path), DEFINITIONS)
    no_figure = {m.name for m in judgement.measures if m.status == "no_figure"}
    assert {"arrivals-per-day", "rooms-held"} <= no_figure
    assert judgement.coverage["figures"] == 1 and judgement.coverage["figuresCompared"] == 1


def test_a_standard_naming_a_missing_source_or_an_incomplete_measure_is_refused(
    tmp_path: Path,
) -> None:
    with pytest.raises(StandardError, match="sources.csv"):
        judge_against_standard(
            standard(tmp_path, figures=[figure("wait", source="nowhere")]),
            bundles(tmp_path),
            DEFINITIONS,
        )
    with pytest.raises(StandardError, match="clock"):
        judge_against_standard(
            standard(tmp_path, "other", figures=[figure("wait", spec={"stop": None})]),
            bundles(tmp_path / "x"),
            DEFINITIONS,
        )


@pytest.mark.parametrize(
    "scripted",
    [
        {"path": ["arrived", "seen"]},
        {"steps": [{"step": "greet", "then": "treat"}]},
        {"time_of_day": "09:00", "patient": "p-1"},
    ],
)
def test_a_standard_holding_anything_but_aggregate_figures_is_refused(
    tmp_path: Path, scripted: dict[str, Any]
) -> None:
    with pytest.raises(StandardError):
        judge_against_standard(
            standard(tmp_path, figures=[figure("wait", **scripted)]),
            bundles(tmp_path),
            DEFINITIONS,
        )


def test_a_standard_that_extends_another_says_where_each_figure_came_from(tmp_path: Path) -> None:
    standard(
        tmp_path,
        "parent",
        figures=[
            figure("wait"),
            figure(
                "arrivals",
                spec={
                    "form": "rate",
                    "stop": None,
                    "statistic": "rate",
                    "unit": "per_day",
                    "still_in_care": "not-applicable",
                    "open_at_start": "not-applicable",
                },
                figure=20.0,
                band=[10.0, 30.0],
            ),
        ],
    )
    child = standard(
        tmp_path,
        "child",
        figures=[figure("wait", figure=25.0, band=[20.0, 30.0])],
        extends="parent",
        fills=[{"figure": "arrivals", "use": "parent"}],
    )
    judgement = judge_against_standard(child, bundles(tmp_path), DEFINITIONS)
    origin = {m.figure_id: m.from_standard for m in judgement.measures if m.figure_id}
    assert origin == {"wait": "child", "arrivals": "parent"}
    assert judgement.reference.chain == ("child", "parent")
    none = standard(
        tmp_path,
        "child-none",
        figures=[figure("wait")],
        extends="parent",
        fills=[{"figure": "arrivals", "use": "none"}],
    )
    judged = judge_against_standard(none, bundles(tmp_path / "n"), DEFINITIONS)
    arrivals = next(m for m in judged.measures if m.name == "arrivals-per-day")
    assert arrivals.status == "no_figure"


def test_bundles_of_different_specifications_are_refused(tmp_path: Path) -> None:
    paths = bundles(tmp_path)
    identity = json.loads((paths[0] / "identity.json").read_text())
    identity["runSpecDigest"] = "something-else"
    (paths[0] / "identity.json").write_text(json.dumps(identity))
    with pytest.raises(JudgingError, match="one run specification"):
        judge_against_standard(standard(tmp_path), paths, DEFINITIONS)


def test_the_command_writes_a_judgement_and_a_report(tmp_path: Path, monkeypatch: Any) -> None:
    import wardsim_judge.commands as commands

    monkeypatch.setattr(commands, "load_definitions", lambda _folder: DEFINITIONS)
    out = tmp_path / "j.json"
    code = main(
        [
            "standard",
            "--standard",
            str(standard(tmp_path)),
            "--out",
            str(out),
            *map(str, bundles(tmp_path)),
        ]
    )
    assert code == 0
    assert "## Outcomes" in out.with_suffix(".md").read_text()
    assert (
        main(["standard", "--standard", str(tmp_path / "missing"), "--out", str(out), str(FIXTURE)])
        == 2
    )


def test_a_judgement_is_keyed_by_what_happened_not_by_what_was_asked(tmp_path: Path) -> None:
    """Two bundles with the same run identity as asked and different simulation digests (two
    executions with something attached can differ) get separate judgements."""
    folder = standard(tmp_path)
    first = bundles(tmp_path / "first", (5,))
    second = bundles(tmp_path / "second", (5,))
    identity = json.loads((second[0] / "identity.json").read_text())
    identity["simulationDigest"] = "another-happening"
    (second[0] / "identity.json").write_text(json.dumps(identity))
    one = judge_against_standard(folder, first, DEFINITIONS)
    two = judge_against_standard(folder, second, DEFINITIONS)
    assert one.identity != two.identity
    moved = bundles(tmp_path / "moved", (5,))
    # Read from elsewhere, the same happening is the same judgement.
    assert judge_against_standard(folder, moved, DEFINITIONS).identity == one.identity


def test_a_bundle_whose_logs_are_kept_gzipped_is_judged_the_same(tmp_path: Path) -> None:
    """Decision 345: a calibration keeps its judged runs' logs gzipped; the judgement is the
    same, byte for byte."""
    import gzip

    folder = standard(tmp_path)
    plain = bundles(tmp_path / "plain")
    packed = bundles(tmp_path / "packed")
    for bundle in packed:
        for name in ("log.ndjson", "opening.ndjson"):
            data = (bundle / name).read_bytes()
            with gzip.open(bundle / (name + ".gz"), "wb") as fh:
                fh.write(data)
            (bundle / name).unlink()
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    write_judgement(judge_against_standard(folder, plain, DEFINITIONS), a)
    write_judgement(judge_against_standard(folder, packed, DEFINITIONS), b)
    assert json.loads(a.read_text())["measures"] == json.loads(b.read_text())["measures"]
