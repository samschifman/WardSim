# SPDX-License-Identifier: Apache-2.0
"""Judging against a standard (part 3, H67).

A figure is compared with one of this judge's measures only when their specifications match in
every field; otherwise it is ``not_comparable``, with the fields that differ named. A measure this
judge supplies and the standard has no figure for is ``no_figure``: reported, never counted for or
against. What cannot be computed — too few cases, nothing to compute from, a mechanism that is off
— is said so, and given no value to be compared.
"""

from __future__ import annotations

import hashlib
import json
import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wardsim_contracts.judgement import (
    DescribedMeasure,
    DescribedScenario,
    Judged,
    JudgeDescription,
    JudgeIdentity,
    Judgement,
    MeasureJudgement,
    Reference,
)
from wardsim_contracts.standard import (
    Figure,
    MeasureSpec,
    Part,
    Standard,
    StandardError,
    differing_fields,
    load_standard,
)

from . import NAME, __version__
from .bundles import Bundle, open_bundle
from .measures import Definitions, MeasureDefinition, Result, load_definitions, measure_entries

#: Where this judge's own measure definitions are, beside its package.
MEASURES = Path(__file__).resolve().parents[1] / "measures"


class JudgingError(ValueError):
    """Something this judge refuses to judge, with the reason."""


#: Part 5 (H95): what every judgement of a demonstration set-up, or of the clinical model, says.
DEMONSTRATION_NOTE = (
    "demonstration: these runs use a set-up made to show a difference in a short run, busier "
    "and sicker than any hospital it was calibrated to; nothing here is a claim about a real "
    "hospital"
)
NOT_REVIEWED_NOTE = (
    "the clinical model of these runs is not clinically reviewed; figures about harm rest on "
    "the assumption of decision 419"
)


def canonical_digest(data: Any) -> str:
    text = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def definitions_digest(definitions: Definitions) -> str:
    return canonical_digest(definitions.model_dump(mode="json"))


def identity_of(definitions: Definitions) -> JudgeIdentity:
    return JudgeIdentity(
        name=NAME, version=__version__, measures_digest=definitions_digest(definitions)
    )


def describe(definitions: Definitions) -> JudgeDescription:
    return JudgeDescription(
        name=NAME,
        version=__version__,
        measures_digest=definitions_digest(definitions),
        commands=("describe", "standard", "population", "baseline", "scenario"),
        measures=tuple(
            DescribedMeasure(
                name=d.name,
                description=d.description,
                spec=d.spec,
                role=d.role if d.role in ("guard", "throughput") else "outcome",
                part=_part_of(d),
                mechanism=d.mechanism,
                worse=d.worse,
            )
            for d in definitions.measures
        ),
        scenarios=_scenarios(),
    )


def _scenarios() -> tuple[DescribedScenario, ...]:
    from .scenario_judging import described

    return described()


def _part_of(definition: MeasureDefinition) -> Part:
    return "who_arrives" if definition.binding.entity == "sample" else "what_happens"


# ------------------------------------------------------------------ standards


@dataclass(frozen=True)
class Resolved:
    """A standard with what it extends laid under it: each figure and the standard it is from."""

    standard: Standard
    chain: tuple[str, ...]
    figures: tuple[tuple[Part, Figure, str], ...]
    digest: str


def resolve_standard(folder: Path) -> Resolved:
    """A standard and, if it extends another, the parent's figures it lets stand in."""
    folder = Path(folder)
    standard = load_standard(folder)
    own = [(part, f, standard.standard) for part, f in standard.figures()]
    chain = [standard.standard]
    data: list[Any] = [standard.model_dump(mode="json")]
    if standard.extends:
        parent_folder = folder.parent / standard.extends
        if not parent_folder.is_dir():
            raise StandardError(f"{folder} extends '{standard.extends}', which is not beside it")
        parent = resolve_standard(parent_folder)
        chain.extend(parent.chain)
        data.append(parent.digest)
        mine = {f.id for _, f, _ in own}
        fills = {fill.figure: fill.use for fill in standard.fills}
        for part, figure, origin in parent.figures:
            if figure.id in mine or fills.get(figure.id) == "none":
                continue
            own.append((part, figure, origin))
    return Resolved(standard, tuple(chain), tuple(own), canonical_digest(data))


# ------------------------------------------------------------------- bundles


def open_set(paths: Sequence[Path]) -> list[Bundle]:
    """Bundles of one configuration and one run specification, each a different seed."""
    bundles = [open_bundle(p) for p in paths]
    if not bundles:
        raise JudgingError("no bundles to judge")
    specs = {b.identity.run_spec_digest for b in bundles}
    if len(specs) > 1:
        raise JudgingError(
            "the bundles are not one configuration and one run specification "
            f"({len(specs)} different specifications); judge each set apart"
        )
    seeds = [b.identity.seed for b in bundles]
    if len(set(seeds)) != len(seeds):
        raise JudgingError(f"two bundles have the same seed: {sorted(seeds)}")
    return sorted(bundles, key=lambda b: b.identity.seed)


def measure_bundles(
    bundles: Sequence[Bundle], definitions: Definitions
) -> dict[int, dict[str, Result]]:
    found: dict[int, dict[str, Result]] = {}
    for bundle in bundles:
        identity = bundle.identity
        window = (identity.measured_from, identity.measured_to)
        found[identity.seed] = measure_entries(bundle.entries(), definitions, window)
    return found


def mechanism_on(expression: str | None, mechanisms: Iterable[str]) -> bool:
    """``name`` (present), or ``plugin:<family>!=<impl>`` (bound to something else)."""
    if expression is None:
        return True
    have = set(mechanisms)
    if "!=" in expression:
        family, impl = expression.split("!=", 1)
        bound = [m for m in have if m.startswith(f"{family}=")]
        return bool(bound) and all(m != f"{family}={impl}" for m in bound)
    return expression in have


# ------------------------------------------------------------------- judging


def summarise(
    definition: MeasureDefinition,
    results: dict[int, dict[str, Result]],
    mechanisms: Iterable[str],
    fewest: int,
) -> MeasureJudgement:
    """A measure over the seeds, without a reference: its values, and whether it can be used."""
    by_seed = {str(s): r[definition.name].value for s, r in results.items()}
    cases = {str(s): r[definition.name].cases for s, r in results.items()}
    base: dict[str, Any] = {
        "name": definition.name,
        "description": definition.description,
        "role": definition.role if definition.role in ("guard", "throughput") else "outcome",
        "part": _part_of(definition),
        "unit": definition.spec.unit,
        "worse": definition.worse,
        "by_seed": by_seed,
        "cases": cases,
    }
    if not mechanism_on(definition.mechanism, mechanisms):
        return MeasureJudgement(
            **base,
            status="inactive",
            reason=f"the configuration does not turn on '{definition.mechanism}'",
        )
    values = [v for v in by_seed.values() if v is not None]
    if not values:
        return MeasureJudgement(**base, status="unavailable", reason="nothing to compute from")
    if len(values) < len(by_seed):
        missing = sorted(s for s, v in by_seed.items() if v is None)
        return MeasureJudgement(
            **base, status="unavailable", reason=f"nothing to compute from on seeds {missing}"
        )
    least = min(cases.values())
    stats = _stats(values)
    # A rate, a count or a level is over the window's time: none seen is a value, not too few.
    if least < fewest and definition.spec.form in ("duration", "share", "day-share"):
        return MeasureJudgement(
            **base,
            **stats,
            status="too_few",
            reason=f"{least} cases on one seed; {fewest} are needed",
        )
    return MeasureJudgement(**base, **stats, status="compared")


def _stats(values: list[float]) -> dict[str, float | None]:
    return {
        "mean": statistics.fmean(values),
        "spread": statistics.stdev(values) if len(values) > 1 else 0.0,
        "low": min(values),
        "high": max(values),
    }


def against(judged: MeasureJudgement, figure: Figure, origin: str) -> MeasureJudgement:
    low, high = figure.band
    update: dict[str, Any] = {
        "figure_id": figure.id,
        "figure": figure.figure,
        "band": figure.band,
        "from_standard": origin,
    }
    if judged.mean is not None:
        mean = judged.mean
        update["difference"] = mean - figure.figure
        width = high - low
        outside = max(low - mean, 0.0, mean - high)
        update["outside_band"] = outside / width if width > 0 else (0.0 if outside == 0 else 1.0)
    return judged.model_copy(update=update)


def closest(figure: Figure, definitions: Definitions) -> tuple[MeasureDefinition | None, list[str]]:
    """The judge's measure that matches a figure in every field, or the nearest and what differs."""
    best: tuple[MeasureDefinition | None, list[str]] = (None, ["form"])
    for definition in definitions.measures:
        differ = differing_fields(definition.spec, figure.measure)
        if not differ:
            return definition, []
        if best[0] is None or len(differ) < len(best[1]):
            best = (definition, differ)
    return best


def judge_against_standard(
    standard_dir: Path,
    bundle_paths: Sequence[Path],
    definitions: Definitions | None = None,
) -> Judgement:
    definitions = definitions or load_definitions(MEASURES)
    resolved = resolve_standard(standard_dir)
    bundles = open_set(bundle_paths)
    mechanisms = bundles[0].identity.mechanisms
    if "demonstration" in mechanisms:
        raise JudgingError(
            "these runs use a demonstration set-up, made busier and sicker than any hospital it "
            "was calibrated to: it is no basis for a claim about a real hospital, and is not "
            "judged against a standard (a paired judgement of two arms is)"
        )
    results = measure_bundles(bundles, definitions)
    by_name = {d.name: d for d in definitions.measures}
    entries: list[MeasureJudgement] = []
    used: set[str] = set()
    figures = [(p, f, o) for p, f, o in resolved.figures if p == "what_happens"]
    for _part, figure, origin in figures:
        if figure.measure.cohort.population != definitions.setting.population:
            entries.append(
                MeasureJudgement(
                    name=figure.id,
                    description=figure.description,
                    role=figure.role,
                    status="not_comparable",
                    reason=f"the figure is of {figure.measure.cohort.population}, "
                    f"this hospital's patients are {definitions.setting.population}",
                    figure_id=figure.id,
                    figure=figure.figure,
                    band=figure.band,
                    from_standard=origin,
                    differing_fields=("cohort.population",),
                )
            )
            continue
        definition, differ = closest(figure, definitions)
        if definition is None or differ:
            entries.append(
                MeasureJudgement(
                    name=figure.id,
                    description=figure.description,
                    role=figure.role,
                    status="not_comparable",
                    reason=(
                        f"no measure of this judge matches it; the nearest, "
                        f"'{definition.name}', differs in {', '.join(differ)}"
                        if definition is not None
                        else "no measure of this judge matches it"
                    ),
                    figure_id=figure.id,
                    figure=figure.figure,
                    band=figure.band,
                    from_standard=origin,
                    differing_fields=tuple(differ),
                )
            )
            continue
        used.add(definition.name)
        judged = summarise(definition, results, mechanisms, figure.fewest_cases)
        judged = judged.model_copy(update={"role": figure.role})
        entries.append(against(judged, figure, origin))
    for name in sorted(by_name):
        if name in used or _part_of(by_name[name]) != "what_happens":
            continue
        judged = summarise(by_name[name], results, mechanisms, 1)
        status = "no_figure" if judged.status == "compared" else judged.status
        entries.append(
            judged.model_copy(
                update={
                    "status": status,
                    "reason": judged.reason or "the standard has no figure for this measure",
                }
            )
        )
    judged_things = tuple(
        Judged(
            role="run",
            seed=b.identity.seed,
            digest=str(b.identity.simulation_digest),
            path=str(b.path),
        )
        for b in bundles
    )
    judge = identity_of(definitions)
    reference = Reference(
        kind="standard",
        standard=resolved.standard.standard,
        digest=resolved.digest,
        chain=resolved.chain,
    )
    with_figure = sum(1 for e in entries if e.figure_id is not None)
    coverage = {
        "measures": sum(1 for d in definitions.measures if _part_of(d) == "what_happens"),
        "figures": len(figures),
        "figuresCompared": sum(1 for e in entries if e.status == "compared"),
        "measuresWithFigure": len(used),
        "entriesWithFigure": with_figure,
    }
    return Judgement(
        judge=judge,
        reference=reference,
        judged=judged_things,
        identity=judgement_identity(judge, reference, judged_things),
        coverage=coverage,
        measures=tuple(entries),
        notes=(
            f"{len(bundles)} seeds; the spread is the standard deviation across seeds",
            *((NOT_REVIEWED_NOTE,) if "clinical" in mechanisms else ()),
        ),
    )


def judgement_identity(judge: JudgeIdentity, reference: Reference, judged: Iterable[Judged]) -> str:
    """What actually happened (each bundle's simulation digest, its role and seed), who judged,
    and against what. The path a bundle was read from is left out."""
    return canonical_digest(
        {
            "judge": judge.model_dump(mode="json", by_alias=True),
            "reference": reference.model_dump(mode="json", by_alias=True, exclude={"chain"}),
            "judged": sorted([j.role, j.seed, j.digest] for j in judged),
        }
    )


def write_judgement(judgement: Judgement, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(judgement.model_dump(mode="json", by_alias=True), indent=2, sort_keys=True)
        + "\n"
    )


def specs_differ(a: MeasureSpec, b: MeasureSpec) -> list[str]:
    return differing_fields(a, b)
