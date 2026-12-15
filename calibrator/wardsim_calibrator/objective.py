# SPDX-License-Identifier: Apache-2.0
"""The objective (part 3, rule 7 and §4.6): built from a judgement as the specification says.

The judge gives no single number. Here, and only here, the required measures become one
distance: zero inside a band, the squared excess outside it in band-widths, weighted. A required
measure or a disqualifying guard that is not ``compared`` puts the candidate out — what cannot be
computed never helps a candidate (rule 9) — and so does a guard past its limit (the mean over the
seeds judged). The distance is never called a score.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from wardsim_contracts.judgement import Judgement, MeasureJudgement

from .spec import Disqualifier, Term


@dataclass
class Evaluation:
    distance: float
    #: Why the candidate is out, or ``None`` if it is in.
    out: str | None
    #: Required figure id -> (mean, band, outside in band-widths).
    terms: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: Every required figure's mean is inside its band.
    all_inside: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "distance": self.distance,
            "out": self.out,
            "terms": self.terms,
            "allInside": self.all_inside,
        }


def _by_figure(judgement: Judgement) -> dict[str, MeasureJudgement]:
    return {m.figure_id: m for m in judgement.measures if m.figure_id is not None}


def _by_name(judgement: Judgement) -> dict[str, MeasureJudgement]:
    found = {m.name: m for m in judgement.measures}
    found.update(_by_figure(judgement))
    return found


def evaluate(
    judgement: Judgement, required: tuple[Term, ...], disqualifiers: tuple[Disqualifier, ...]
) -> Evaluation:
    figures = _by_figure(judgement)
    names = _by_name(judgement)
    distance = 0.0
    terms: dict[str, dict[str, Any]] = {}
    out: str | None = None
    inside = True
    for term in required:
        m = figures.get(term.figure)
        if m is None:
            out = out or f"required figure {term.figure} is not in the judgement"
            inside = False
            continue
        if m.status != "compared" or m.outside_band is None:
            out = out or f"required {term.figure} is {m.status}: {m.reason}"
            inside = False
            continue
        excess = m.outside_band
        distance += term.weight * excess * excess
        inside = inside and excess == 0.0
        terms[term.figure] = {
            "mean": m.mean,
            "band": list(m.band or ()),
            "outside": excess,
            "weight": term.weight,
            # Each seed's value, for screening's paired comparison with the starting point.
            "bySeed": dict(m.by_seed),
        }
    for guard in disqualifiers:
        m = names.get(guard.measure)
        if m is None or m.status not in ("compared", "no_figure") or m.mean is None:
            status = m.status if m is not None else "missing"
            out = out or f"disqualifying guard {guard.measure} is {status}"
            continue
        if guard.max is not None and m.mean > guard.max:
            out = out or f"guard {guard.measure} is past its limit ({m.mean:g} > {guard.max:g})"
        if guard.min is not None and m.mean < guard.min:
            out = out or f"guard {guard.measure} is past its limit ({m.mean:g} < {guard.min:g})"
    return Evaluation(distance=distance, out=out, terms=terms, all_inside=inside and out is None)


def rank_key(
    evaluation: Evaluation,
    moved: dict[str, float],
    ranges: dict[str, tuple[float, float]],
    start: dict[str, float],
) -> tuple[float, int, float]:
    """Lower is better: the distance; then fewest settings moved; then least far (assumption
    n), each move measured as a share of its range."""
    far = 0.0
    count = 0
    for address, value in moved.items():
        if abs(value - start[address]) > 1e-12:
            count += 1
            low, high = ranges[address]
            far += abs(value - start[address]) / (high - low) if high > low else 0.0
    return (evaluation.distance, count, far)
