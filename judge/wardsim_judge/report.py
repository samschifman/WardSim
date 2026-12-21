# SPDX-License-Identifier: Apache-2.0
"""A judgement as a page a person can read: outcomes and guards apart, and every measure not
compared listed with its reason. Written from the judgement alone."""

from __future__ import annotations

from wardsim_contracts.judgement import Judgement, MeasureJudgement


def _n(value: float | None) -> str:
    if value is None:
        return "—"
    if abs(value) >= 100:
        return f"{value:.0f}"
    if abs(value) >= 10:
        return f"{value:.1f}"
    return f"{value:.3g}"


def _band(m: MeasureJudgement) -> str:
    return f"{_n(m.band[0])}–{_n(m.band[1])}" if m.band else "—"


def _where(m: MeasureJudgement) -> str:
    if m.outside_band is None:
        return ""
    if m.outside_band == 0:
        return "inside"
    side = "above" if (m.difference or 0) > 0 else "below"
    return f"{side}, {m.outside_band:.2f} band-widths"


def standard_report(judgement: Judgement) -> str:
    ref = judgement.reference
    seeds = sorted(j.seed for j in judgement.judged)
    cov = judgement.coverage
    lines = [
        f"# Judged against `{ref.standard}`",
        "",
        f"By {judgement.judge.name} {judgement.judge.version}, over {len(seeds)} seeds "
        f"({', '.join(map(str, seeds))}). Standard chain: {' → '.join(ref.chain)}.",
        "",
        f"**Coverage:** the standard has {cov.get('figures', 0)} figures about what happens; "
        f"{cov.get('figuresCompared', 0)} compared. This judge reports "
        f"{cov.get('measures', 0)} measures, {cov.get('measuresWithFigure', 0)} with a figure.",
        "",
    ]
    for role, title in (("outcome", "Outcomes"), ("guard", "Guards")):
        rows = [m for m in judgement.measures if m.role == role and m.status == "compared"]
        lines += [
            f"## {title}",
            "",
            "| Measure | Mean | Spread (sd) | Seeds | Figure | Band | Where | From |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for m in rows:
            values = ", ".join(_n(v) for _, v in sorted(m.by_seed.items(), key=lambda x: int(x[0])))
            lines.append(
                f"| {m.description or m.name} | {_n(m.mean)} | {_n(m.spread)} | {values} | "
                f"{_n(m.figure)} | {_band(m)} | {_where(m)} | {m.from_standard or ''} |"
            )
        if not rows:
            lines.append("| none compared | | | | | | | |")
        lines.append("")
    others = [m for m in judgement.measures if m.status not in ("compared", "no_figure")]
    lines += ["## Not compared", "", "| Measure | Status | Why |", "|---|---|---|"]
    for m in others:
        lines.append(f"| {m.description or m.name} | {m.status} | {m.reason} |")
    lines.append("")
    no_figure = [m for m in judgement.measures if m.status == "no_figure"]
    lines += [
        "## Measured, with no figure in the standard",
        "",
        "| Measure | Role | Mean | Spread (sd) |",
        "|---|---|---|---|",
    ]
    for m in no_figure:
        lines.append(f"| {m.description or m.name} | {m.role} | {_n(m.mean)} | {_n(m.spread)} |")
    lines.append("")
    for note in judgement.notes:
        lines.append(f"_{note}_")
    return "\n".join(lines) + "\n"


def baseline_report(judgement: Judgement) -> str:
    """A pair, in an order that is the point (part 4, rule 8; plan §4.13 sections 2–6):

    2. Did the hospital do the same work? The throughput measures, and every measure available
       on one side only. If any moved, a line says the outcomes must be read against it.
    3. Guards that moved the wrong way — shown, and in the direction the measure says is the
       worse (``worse``; 0.10.1) — then the other guards.
    4. Outcomes.
    5. What nothing moved, and what could not be compared and why.
    6. How much the system differs from itself, if there were repeats.
    """
    compared = [m for m in judgement.measures if m.status == "compared"]
    others = [m for m in judgement.measures if m.status != "compared"]
    one_side = [m for m in others if m.only_on]
    throughput = [m for m in compared if m.role == "throughput"]
    did_less = [m for m in throughput if m.shown] + one_side
    wrong_way = [m for m in compared if m.role == "guard" and m.shown and _worse_way(m)]
    rest_guards = [m for m in compared if m.role == "guard" and m not in wrong_way]
    outcomes = [m for m in compared if m.role == "outcome"]
    # ``shown`` is None where no interval was made (dependent runs): such a measure is not
    # "unmoved", it was not tested (code review).
    unmoved = [m for m in compared if m.role != "throughput" and m.shown is False]
    seeds = sorted({str(j.seed) for j in judgement.judged})
    lines = [
        f"# Against a baseline: {judgement.reference.declared_difference}",
        "",
        f"Of the seeds valid on both sides: {', '.join(seeds)}. Paired differences by seed (test "
        "minus baseline), 95% intervals; a difference is **shown** when its interval excludes "
        "zero.",
        "",
    ]
    header = ["| Measure | Difference | 95% interval | |", "|---|---|---|---|"]

    def row(m: MeasureJudgement) -> str:
        if m.interval is None:
            return f"| {m.description or m.name} | {_n(m.difference)} | none (dependent runs) | |"
        mark = "**shown**" if m.shown else ""
        interval = f"{_n(m.interval.low)} to {_n(m.interval.high)}"
        return f"| {m.description or m.name} | {_n(m.difference)} | {interval} | {mark} |"

    lines += ["## Did the hospital do the same work?", ""]
    if did_less:
        lines += [
            "**The hospital did not do the same work.** Read every outcome below against this: "
            "a system that makes the hospital do less shows as shorter waits.",
            "",
        ]
    lines += [*header, *map(row, throughput), ""]
    if one_side:
        lines += ["Measures available on one side only:", ""]
        lines += [f"- {m.description or m.name}: on the {m.only_on} only" for m in one_side]
        lines.append("")
    if wrong_way:
        lines += ["## Guards that moved the wrong way", "", *header, *map(row, wrong_way), ""]
    lines += ["## Guards", "", *header, *map(row, rest_guards), ""]
    lines += ["## Outcomes", "", *header, *map(row, outcomes), ""]
    lines += ["## What nothing moved", ""]
    untested = compared and all(m.shown is None for m in compared)
    lines += [f"- {m.description or m.name}" for m in unmoved] or [
        "- (none tested: dependent runs give no interval)" if untested else "- (everything moved)"
    ]
    lines.append("")
    lines += ["## Not compared", ""]
    lines += [f"- {m.name}: {m.status} — {m.reason}" for m in others if not m.only_on] or [
        "- (none)"
    ]
    lines.append("")
    spread = [m for m in judgement.measures if m.within_seed_spread]
    if spread:
        lines += [
            "## How much the system differs from itself",
            "",
            "| Measure | Side | Spread within a seed (standard deviation, by seed) |",
            "|---|---|---|",
        ]
        for m in spread:
            for side, by_seed in m.within_seed_spread.items():
                values = ", ".join(f"{s}: {_n(v)}" for s, v in sorted(by_seed.items()))
                lines.append(f"| {m.description or m.name} | {side} | {values} |")
        lines.append("")
    lines += [f"_{note}_" for note in judgement.notes]
    return "\n".join(lines) + "\n"


def _worse_way(m: MeasureJudgement) -> bool:
    """The difference went the way the measure says is the worse. A judgement written before
    0.10.1 says no direction: up is read as worse, as it was then."""
    difference = m.difference or 0.0
    worse = m.worse if m.worse is not None else "higher"
    return (worse == "higher" and difference > 0) or (worse == "lower" and difference < 0)


def population_report(judgement: Judgement) -> str:
    """Population samples against who arrives: each figure, the generated value, the
    difference."""
    ref = judgement.reference
    seeds = sorted(j.seed for j in judgement.judged)
    lines = [
        f"# Who arrives, judged against `{ref.standard}`",
        "",
        f"Population samples on {len(seeds)} seeds ({', '.join(map(str, seeds))}).",
        "",
        "| Figure | Generated (mean) | Spread (sd) | Figure | Band | Where | Status |",
        "|---|---|---|---|---|---|---|",
    ]
    for m in judgement.measures:
        lines.append(
            f"| {m.description or m.name} | {_n(m.mean)} | {_n(m.spread)} | {_n(m.figure)} | "
            f"{_band(m)} | {_where(m)} | {m.status}{(': ' + m.reason) if m.reason else ''} |"
        )
    return "\n".join(lines) + "\n"
