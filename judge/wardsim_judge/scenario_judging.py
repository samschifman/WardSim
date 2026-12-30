# SPDX-License-Identifier: Apache-2.0
"""A scenario judged: ``wardsim-judge scenario --name <scenario>`` (0.10.1, WardLab request 5).

A scenario is a named question about what the hospital does, with measures of its own and the
cases behind them. This module names none: it judges any scenario the judge has
(``wardsim_judge.scenarios``), on one run set or on a pair, and writes
``wardsim.scenario-judgement/1``:

- one run set: each measure's value by seed (a seed's repeats averaged, their spread given) and
  its mean, and the cases by seed;
- a pair (checked as every pair is, ``pairs.check_pair_sets`` and ``check_groups``): the same for
  each side; the paired differences by seed on the seeds with a value on both sides, how many
  that is, their mean, the 95% interval the flow judgement uses (``pairs.paired_interval``; none
  for runs that carried state), whether a difference is shown, and, for each seed run once on each
  side, the cases found in one arm and not the other.

Each measure says its unit and which way is the worse, from the scenario's data. Nothing is added
up: what is required belongs to whoever reads it.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from wardsim_contracts.judgement import (
    DescribedScenario,
    Judged,
    JudgeIdentity,
    Reference,
    ScenarioMeasureDescription,
)
from wardsim_contracts.run_set import told_words
from wardsim_contracts.scenario_judgement import (
    Differing,
    ScenarioCase,
    ScenarioJudgement,
    ScenarioMeasure,
)

from . import NAME, __version__, shared_costs
from .bundles import Bundle, open_bundle
from .judging import (
    DEMONSTRATION_NOTE,
    JudgingError,
    canonical_digest,
)
from .pairs import (
    METHOD,
    check_groups,
    check_pair_sets,
    load_index,
    paired_interval,
    told_notes,
    told_sides,
)
from .scenarios import ScenarioData, ScenarioModule, known


def described() -> tuple[DescribedScenario, ...]:
    """What ``describe`` says of each scenario."""
    out = []
    for name, module in known().items():
        scenario: ScenarioData = module.load_scenario()
        out.append(
            DescribedScenario(
                name=name,
                description=scenario.description,
                mechanisms=scenario.mechanisms,
                measures=tuple(
                    ScenarioMeasureDescription(
                        name=measure,
                        description=module.DESCRIPTIONS[measure],
                        unit=scenario.measures[measure].unit,
                        worse=scenario.measures[measure].worse,
                    )
                    for measure in module.DESCRIPTIONS
                ),
            )
        )
    return tuple(out)


# ---------------------------------------------------------------------------- one side


@dataclass
class _Side:
    """One side's measures: by seed, the value (repeats averaged), the repeats' spread, the
    cases (each with its repeat when there were several), and how many runs the seed had."""

    value: dict[int, dict[str, float | None]]
    spread: dict[int, dict[str, float]]
    cases: dict[int, dict[str, list[ScenarioCase]]]
    runs: dict[int, int]
    reason: dict[str, str]


def _measure_side(
    groups: list[list[Bundle]], module: ScenarioModule, scenario: ScenarioData
) -> _Side:
    side = _Side({}, {}, {}, {}, {})
    for group in groups:
        seed = group[0].identity.seed
        each = [module.measure_bundle(b, scenario) for b in group]
        side.runs[seed] = len(group)
        side.value[seed], side.cases[seed] = {}, {}
        for i, first in enumerate(each[0]):
            values = [v for r in each if (v := r[i].value) is not None]
            side.value[seed][first.name] = statistics.fmean(values) if values else None
            if len(values) > 1:
                side.spread.setdefault(seed, {})[first.name] = statistics.stdev(values)
            side.cases[seed][first.name] = [
                ScenarioCase(
                    subject=c.subject,
                    at=c.at,
                    detail=c.detail,
                    repeat=(r + 1) if len(each) > 1 else None,
                    trouble_began=c.trouble_began,
                    record_held=c.record_held,
                    acts=c.acts,
                    ended=c.ended,
                )
                for r, run in enumerate(each)
                for c in run[i].cases
            ]
            reason = next((m[i].reason for m in each if m[i].reason), "")
            if reason and first.name not in side.reason:
                side.reason[first.name] = reason
    return side


def _differing(a: list[ScenarioCase], b: list[ScenarioCase]) -> Differing:
    left = {c.subject: c for c in a}
    right = {c.subject: c for c in b}
    return Differing(
        only_in_baseline=tuple(left[s] for s in sorted(set(left) - set(right))),
        only_in_test=tuple(right[s] for s in sorted(set(right) - set(left))),
    )


def _mean(values: dict[int, float | None]) -> float | None:
    found = [v for v in values.values() if v is not None]
    return statistics.fmean(found) if found else None


# ------------------------------------------------------------------------- judging


def judge_scenario(name: str, baseline: Path, run: Path | None = None) -> ScenarioJudgement:
    """The scenario ``name`` judged on one run set (``baseline`` alone) or on a pair."""
    scenarios = known()
    if name not in scenarios:
        raise JudgingError(
            f"this judge has no scenario '{name}'; it has: {', '.join(sorted(scenarios)) or 'none'}"
        )
    module = scenarios[name]
    scenario: ScenarioData = module.load_scenario()
    common = cast(ScenarioModule, shared_costs)
    costs: ScenarioData = common.load_scenario()
    base_index = load_index(baseline)
    if run is None:
        groups = [
            [open_bundle(Path(p)) for p in paths]
            for _seed, paths in sorted(base_index.repeats().items())
        ]
        sides = {"run": _measure_side(groups, module, scenario)}
        shared = {"run": _measure_side(groups, common, costs)}
        dependent = bool(base_index.dependent)
        reference = None
        judged_groups = {"run": groups}
    else:
        test_index = load_index(run)
        declared = test_index.run_set.declared_difference
        kind = declared.kind if declared is not None else "none"
        check_pair_sets(base_index, test_index, kind)
        base_groups, test_groups = check_groups(base_index, test_index, kind)
        sides = {
            "baseline": _measure_side(base_groups, module, scenario),
            "test": _measure_side(test_groups, module, scenario),
        }
        shared = {
            "baseline": _measure_side(base_groups, common, costs),
            "test": _measure_side(test_groups, common, costs),
        }
        dependent = bool(base_index.dependent or test_index.dependent)
        reference = Reference(
            kind="baseline",
            declared_difference=f"{kind}: {declared.description}" if declared else kind,
            method=METHOD,
            told=told_sides(base_index, test_index),
        )
        judged_groups = {"baseline": base_groups, "test": test_groups}
    mechanisms = {
        m
        for groups in judged_groups.values()
        for g in groups
        for b in g
        for m in b.identity.mechanisms
    }
    measures = [
        _judge_measure(measure, module, scenario, sides, dependent)
        for measure in module.DESCRIPTIONS
    ]
    judged = tuple(
        Judged(
            role=role,
            seed=b.identity.seed,
            digest=str(b.identity.simulation_digest),
            path=str(b.path),
        )
        for role, groups in judged_groups.items()
        for g in groups
        for b in g
    )
    judge = JudgeIdentity(
        name=NAME,
        version=__version__,
        measures_digest=canonical_digest(scenario.model_dump(mode="json")),
    )
    identity = canonical_digest(
        {
            "judge": judge.model_dump(mode="json", by_alias=True),
            "scenario": name,
            "reference": reference.model_dump(mode="json", by_alias=True) if reference else None,
            "judged": sorted([j.role, j.seed, j.digest] for j in judged),
        }
    )
    seeds = len(next(iter(sides.values())).value)
    notes = [
        *(told_notes(reference.told) if reference else ()),
        *scenario.notes,
        *((DEMONSTRATION_NOTE,) if "demonstration" in mechanisms else ()),
    ]
    if run is not None:
        notes.append(
            f"{seeds} seeds: with this few, an interval is wide, and a difference not shown is "
            "not a difference shown to be absent. A seed missing a measure on either side has "
            "no paired difference for it; seedsUsed says how many seeds each measure's "
            "difference is over"
        )
        notes.append(METHOD)
    elif base_index.told:
        notes.insert(0, f"these runs were {told_words(base_index.told)}")
    if dependent:
        notes.append("runs carried state from one to the next: no interval")
    return ScenarioJudgement(
        judge=judge,
        scenario=name,
        reference=reference,
        judged=judged,
        identity=identity,
        measures=tuple(measures),
        shared=tuple(
            _judge_measure(measure, common, costs, shared, dependent)
            for measure in common.DESCRIPTIONS
        ),
        notes=tuple(notes),
    )


def _judge_measure(
    name: str,
    module: ScenarioModule,
    scenario: ScenarioData,
    sides: dict[str, _Side],
    dependent: bool,
) -> ScenarioMeasure:
    data = scenario.measures[name]
    main = sides.get("test") or sides["run"]
    by_seed = {str(s): v[name] for s, v in sorted(main.value.items())}
    reason = next((side.reason[name] for side in sides.values() if name in side.reason), "")
    common: dict[str, Any] = {
        "name": name,
        "description": module.DESCRIPTIONS[name],
        "unit": data.unit,
        "worse": data.worse,
        "assumed": name in module.ASSUMED,
        "by_seed": by_seed,
        "mean": _mean({s: v[name] for s, v in main.value.items()}),
        "within_seed_spread": {
            label: {str(s): v[name] for s, v in side.spread.items() if name in v}
            for label, side in sides.items()
            if any(name in v for v in side.spread.values())
        },
        "cases": {
            label: {str(s): tuple(found[name]) for s, found in sorted(side.cases.items())}
            for label, side in sides.items()
        },
    }
    if "baseline" not in sides:
        values = [v for v in by_seed.values() if v is not None]
        return ScenarioMeasure(
            **common,
            status="measured" if values else "missing",
            reason="" if values else reason or "nothing to compute from",
        )
    base = sides["baseline"]
    common["baseline_by_seed"] = {str(s): v[name] for s, v in sorted(base.value.items())}
    common["baseline_mean"] = _mean({s: v[name] for s, v in base.value.items()})
    differences = {
        str(s): main.value[s][name] - x  # type: ignore[operator]
        for s, v in sorted(base.value.items())
        if (x := v[name]) is not None and main.value.get(s, {}).get(name) is not None
    }
    common["differing"] = {
        str(s): _differing(base.cases[s][name], main.cases[s][name])
        for s in sorted(base.cases)
        if base.runs.get(s) == 1 and main.runs.get(s) == 1 and s in main.cases
    }
    common["seeds_used"] = len(differences)
    if not differences:
        return ScenarioMeasure(
            **common,
            status="missing",
            reason=reason or "no seed has a value on both sides",
        )
    values = list(differences.values())
    if dependent:
        return ScenarioMeasure(
            **common,
            status="compared",
            reason="runs carried state from one to the next: no interval",
            paired_differences=differences,
            difference=statistics.fmean(values),
        )
    mean, interval, shown = paired_interval(values)
    return ScenarioMeasure(
        **common,
        status="compared",
        paired_differences=differences,
        difference=mean,
        interval=interval,
        shown=shown,
    )


# -------------------------------------------------------------------------- the report


#: The heading of the report's section on shared costs, as ``TRIALS.md`` gives it.
SHARED_HEADING = "## Shared costs"


def _n(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def scenario_report(judgement: ScenarioJudgement) -> str:
    """The judgement in words: one table, each measure with its unit and direction; then, for a
    pair, how many cases differ between the arms; then the notes."""
    pair = judgement.reference is not None
    title = f"# Scenario `{judgement.scenario}`"
    if pair and judgement.reference is not None:
        title += f": against a baseline ({judgement.reference.declared_difference})"
    lines = [title, ""]
    if pair:
        lines += [
            "Paired differences by seed (test minus baseline), 95% intervals; a difference is "
            "**shown** when its interval excludes zero. *Worse* says which way of the measure is "
            "the worse; the judge sets no target.",
            "",
            "| Measure | Unit | Worse | Baseline | Test | Difference | 95% interval | Seeds | |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for m in judgement.measures:
            if m.status == "missing":
                lines.append(f"| {m.name} | {m.unit} | {m.worse} | | | missing: {m.reason} | | | |")
                continue
            interval = (
                f"{_n(m.interval.low)} to {_n(m.interval.high)}"
                if m.interval is not None
                else "none (dependent runs)"
            )
            mark = "**shown**" if m.shown else ""
            assumed = " (assumed)" if m.assumed else ""
            lines.append(
                f"| {m.name}{assumed} | {m.unit} | {m.worse} | {_n(m.baseline_mean)} | "
                f"{_n(m.mean)} | {_n(m.difference)} | {interval} | {m.seeds_used} | {mark} |"
            )
        differing = [
            (m.name, seed, d)
            for m in judgement.measures
            for seed, d in m.differing.items()
            if d.only_in_baseline or d.only_in_test
        ]
        lines += ["", "## Cases that differ between the arms", ""]
        lines += [
            f"- {name}, seed {seed}: {len(d.only_in_baseline)} only in the baseline, "
            f"{len(d.only_in_test)} only in the test"
            for name, seed, d in differing
        ] or ["- (none)"]
    else:
        lines += ["| Measure | Unit | Worse | Mean | By seed |", "|---|---|---|---|---|"]
        for m in judgement.measures:
            seeds = ", ".join(f"{s}: {_n(v) or 'missing'}" for s, v in m.by_seed.items())
            value = _n(m.mean) if m.status != "missing" else f"missing: {m.reason}"
            assumed = " (assumed)" if m.assumed else ""
            lines.append(f"| {m.name}{assumed} | {m.unit} | {m.worse} | {value} | {seeds} |")
    lines.append("")
    lines += [f"- {note}" for note in judgement.notes]
    lines += _shared_report(judgement)
    return "\n".join(lines) + "\n"


def _shared_report(judgement: ScenarioJudgement) -> list[str]:
    """What every scenario of the hospital draws on: the report's last section, under a heading of
    its own, so that a trial judged on several can give it once."""
    if not judgement.shared:
        return []
    lines = ["", SHARED_HEADING, ""]
    lines += ["The same for this pair whichever scenario is judged: count it once.", ""]
    if judgement.reference is None:
        lines += ["| Measure | Unit | Mean |", "|---|---|---|"]
        return lines + [f"| {m.name} | {m.unit} | {_n(m.mean)} |" for m in judgement.shared]
    lines += [
        "| Measure | Unit | Baseline | Test | Difference | 95% interval | Seeds | |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for m in judgement.shared:
        interval = (
            f"{_n(m.interval.low)} to {_n(m.interval.high)}"
            if m.interval is not None
            else "none (dependent runs)"
        )
        lines.append(
            f"| {m.name} | {m.unit} | {_n(m.baseline_mean)} | {_n(m.mean)} | "
            f"{_n(m.difference)} | {interval} | {m.seeds_used} | "
            f"{'**shown**' if m.shown else ''} |"
        )
    return lines


def write(judgement: ScenarioJudgement, out: Path, report: Path | None = None) -> None:
    import json

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(judgement.model_dump(mode="json", by_alias=True), indent=2, sort_keys=True)
        + "\n"
    )
    (report or out.with_suffix(".md")).write_text(scenario_report(judgement))
