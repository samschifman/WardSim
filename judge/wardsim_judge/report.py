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
    """A pair: outcomes, then every guard beside them — any guard that moved the wrong way (up)
    first — with the number of seeds and the method."""
    ref = judgement.reference
    seeds = sorted({j.seed for j in judgement.judged})
    lines = [
        "# A pair judged: test against baseline",
        "",
        f"Declared difference: **{ref.declared_difference}**. {len(seeds)} seeds "
        f"({', '.join(map(str, seeds))}). Method: {ref.method}.",
        "",
    ]
    compared = [m for m in judgement.measures if m.status == "compared"]
    worse = [m for m in compared if m.role == "guard" and m.shown and (m.difference or 0) > 0]
    rest_guards = [m for m in compared if m.role == "guard" and m not in worse]
    outcomes = [m for m in compared if m.role == "outcome"]
    header = [
        "| Measure | Mean difference | 95% interval | Shown? | By seed |",
        "|---|---|---|---|---|",
    ]

    def row(m: MeasureJudgement) -> str:
        iv = m.interval
        span = f"{_n(iv.low)} to {_n(iv.high)}" if iv else "—"
        by_seed = ", ".join(
            _n(v) for _, v in sorted(m.paired_differences.items(), key=lambda x: int(x[0]))
        )
        verdict = "difference shown" if m.shown else "no difference shown"
        return (
            f"| {m.description or m.name} | {_n(m.difference)} | {span} | {verdict} | {by_seed} |"
        )

    if worse:
        lines += ["## Guards that moved the wrong way", "", *header, *map(row, worse), ""]
    lines += ["## Outcomes", "", *header, *map(row, outcomes), ""]
    lines += ["## Guards", "", *header, *map(row, rest_guards), ""]
    others = [m for m in judgement.measures if m.status != "compared"]
    lines += ["## Not compared", "", "| Measure | Status | Why |", "|---|---|---|"]
    lines += [f"| {m.description or m.name} | {m.status} | {m.reason} |" for m in others]
    lines.append("")
    lines += [f"_{note}_" for note in judgement.notes]
    return "\n".join(lines) + "\n"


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
