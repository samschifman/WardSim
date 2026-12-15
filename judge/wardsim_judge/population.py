# SPDX-License-Identifier: Apache-2.0
"""Judging population samples against who arrives (part 3, H69).

A sample has no hospital: no points, no places. A who-arrives measure is a share or a rate over
the sample's patients — how many arrive a day from a source; the share whose journey asks for a
service, whose needs have a value, who arrive in an hour or on a weekday; the share of bookings
not kept. Its specification is matched with a standard's figure field for field, as any other.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from datetime import datetime, timedelta
from pathlib import Path

from wardsim_contracts.judgement import Judged, Judgement, MeasureJudgement, Reference
from wardsim_contracts.population import PopulationSample, SampledPatient

from .judging import (
    MEASURES,
    against,
    closest,
    identity_of,
    judgement_identity,
    resolve_standard,
    summarise,
)
from .measures import Definitions, MeasureDefinition, Result, Setting, load_definitions

DAY = 86400.0


def open_samples(paths: Sequence[Path]) -> list[PopulationSample]:
    found = [PopulationSample.model_validate_json(Path(p).read_text()) for p in paths]
    if not found:
        raise ValueError("no samples to judge")

    def shape(s: PopulationSample) -> tuple[object, ...]:
        i = s.identity
        return (
            i.population,
            i.package_hash,
            i.parameters_digest,
            i.start,
            i.days,
            tuple(sorted(i.bookings.items())),
        )

    if len({shape(s) for s in found}) > 1:
        raise ValueError("the samples are not of one population, start, length and overrides")
    seeds = [s.identity.seed for s in found]
    if len(set(seeds)) != len(seeds):
        raise ValueError(f"two samples have the same seed: {sorted(seeds)}")
    return sorted(found, key=lambda s: s.identity.seed)


def _need(patient: SampledPatient, need: str, acuity_need: str | None) -> str:
    return patient.acuity if need == acuity_need else patient.needs.get(need, "")


def _numerator(
    definition: MeasureDefinition,
    patient: SampledPatient,
    at: datetime | None,
    acuity_need: str | None,
) -> bool:
    """Does a patient count in a share's numerator? ``need:<need>=<a>|<b>``, or
    ``arrived@month=<n>`` / ``@hour=<h>`` / ``@weekday=<d>`` (the standards' convention), or a
    binding's services."""
    numerator = definition.spec.numerator or ""
    if numerator.startswith("need:"):
        need, _, values = numerator[5:].partition("=")
        return _need(patient, need, acuity_need) in values.split("|")
    if numerator.startswith("arrived@"):
        if at is None:
            return False
        what, _, value = numerator[8:].partition("=")
        have = {"month": at.month, "hour": at.hour, "weekday": at.weekday()}.get(what)
        return have is not None and str(have) == value
    b = definition.binding
    if b.numerator_services:
        return bool(set(b.numerator_services) & set(patient.services))
    return False


def measure_sample(
    sample: PopulationSample, definition: MeasureDefinition, setting: Setting
) -> Result:
    spec = definition.spec
    cohort = spec.cohort
    sources = set(cohort.sources)
    start = datetime.fromisoformat(sample.identity.start)
    acuity_need = setting.acuity_need

    def will_pass(patient: SampledPatient, point: str) -> bool:
        rule = setting.sample_points.get(point)
        if rule is None:
            raise ValueError(f"a sample cannot say whether a patient passes '{point}'")
        return all(_need(patient, n, acuity_need) in v for n, v in rule.items())

    def in_cohort(source: str, patient: SampledPatient) -> bool:
        if sources and source not in sources:
            return False
        if cohort.service and cohort.service not in patient.services:
            return False
        for need, values in cohort.needs.items():
            if _need(patient, need, acuity_need) not in values:
                return False
        if any(not will_pass(patient, p) for p in cohort.passed):
            return False
        return not any(will_pass(patient, p) for p in cohort.not_passed)

    if spec.form == "rate":
        came = [a for a in sample.arrivals if in_cohort(a.source, a.patient)]
        return Result(len(came) / sample.identity.days, len(came))
    if spec.form == "share" and spec.booking_status:
        chosen = [b for b in sample.bookings if in_cohort(b.source, b.patient)]
        field = {"not_attended": "no_show", "cancelled": "cancelled"}.get(spec.booking_status)
        if field is None or not chosen:
            return Result(None, len(chosen))
        missed = sum(1 for b in chosen if getattr(b, field))
        return Result(missed / len(chosen), len(chosen))
    if spec.form == "share":
        people: list[tuple[SampledPatient, datetime | None]] = [
            (a.patient, start + timedelta(seconds=a.at))
            for a in sample.arrivals
            if in_cohort(a.source, a.patient)
        ]
        people += [(b.patient, None) for b in sample.bookings if in_cohort(b.source, b.patient)]
        if not people:
            return Result(None, 0)
        hits = sum(1 for patient, at in people if _numerator(definition, patient, at, acuity_need))
        return Result(hits / len(people), len(people))
    return Result(None, 0)


def judge_population(
    standard_dir: Path, sample_paths: Sequence[Path], definitions: Definitions | None = None
) -> Judgement:
    definitions = definitions or load_definitions(MEASURES)
    own = Definitions(
        setting=definitions.setting,
        measures=tuple(d for d in definitions.measures if d.binding.entity == "sample"),
    )
    resolved = resolve_standard(standard_dir)
    samples = open_samples(sample_paths)
    results = {
        s.identity.seed: {d.name: measure_sample(s, d, own.setting) for d in own.measures}
        for s in samples
    }
    entries: list[MeasureJudgement] = []
    used: set[str] = set()
    figures = [(f, o) for p, f, o in resolved.figures if p == "who_arrives"]
    for figure, origin in figures:
        definition, differ = closest(figure, own)
        if definition is None or differ:
            entries.append(
                MeasureJudgement(
                    name=figure.id,
                    description=figure.description,
                    part="who_arrives",
                    status="not_comparable",
                    reason="no measure of this judge matches it"
                    + (
                        f"; the nearest, '{definition.name}', differs in {', '.join(differ)}"
                        if definition is not None
                        else ""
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
        judged = summarise(definition, results, (), figure.fewest_cases)
        entries.append(against(judged.model_copy(update={"part": "who_arrives"}), figure, origin))
    for definition in own.measures:
        if definition.name in used:
            continue
        judged = summarise(definition, results, (), 1)
        entries.append(
            judged.model_copy(
                update={
                    "part": "who_arrives",
                    "status": "no_figure" if judged.status == "compared" else judged.status,
                    "reason": judged.reason or "the standard has no figure for this measure",
                }
            )
        )
    judged_things = tuple(
        Judged(role="sample", seed=s.identity.seed, digest=s.identity.digest, path=str(p))
        for s, p in zip(
            samples, sorted(sample_paths, key=lambda q: _seed_of(Path(q))), strict=False
        )
    )
    judge = identity_of(definitions)
    reference = Reference(
        kind="standard",
        standard=resolved.standard.standard,
        digest=resolved.digest,
        chain=resolved.chain,
    )
    return Judgement(
        judge=judge,
        reference=reference,
        judged=judged_things,
        identity=judgement_identity(judge, reference, judged_things),
        coverage={
            "measures": len(own.measures),
            "figures": len(figures),
            "figuresCompared": sum(1 for e in entries if e.status == "compared"),
            "measuresWithFigure": len(used),
        },
        measures=tuple(entries),
        notes=(f"{len(samples)} population samples; no hospital was run",),
    )


def _seed_of(path: Path) -> int:
    data = json.loads(Path(path).read_text())
    return int(data["identity"]["seed"])


def sample_digest(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
