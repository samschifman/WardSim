# SPDX-License-Identifier: Apache-2.0
"""What a measurement shows, and the scores added up from it (part 5, H90).

A *reading* is the patient's own resting value (drawn once, by name, shifted by their
background), plus a weight times each hidden dimension at that moment, plus noise drawn for that
patient, reading and moment, with an occasional artefact. Measured twice at one moment it shows
the same. A *score* is a table over readings that content defines as its source publishes it;
the engine adds up its parts. Only what was measured reaches the record: the panel, the score,
never the dimensions behind them.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from wardsim_content.schema import ReadingDef, Score, ScoreBand

from wardsim_world.entities import Patient, Request

if TYPE_CHECKING:
    from wardsim_world.world import World

Value = float | str


@dataclass(frozen=True)
class Scored:
    """A score added up: its total, the highest points any one part gave, and each part's."""

    total: float
    top_part: float
    parts: Mapping[str, float]


def _whole(value: float) -> float | int:
    return int(value) if float(value).is_integer() else value


def band_points(bands: tuple[ScoreBand, ...], value: Value) -> float:
    for band in bands:
        if band.value is not None:
            if isinstance(value, str) and value == band.value:
                return band.points
            continue
        if isinstance(value, str):
            continue
        if band.below is None or value < band.below:
            return band.points
    raise ValueError(f"no band of the score takes the value {value!r}")


def add_up(score: Score, panel: Mapping[str, Value], background: tuple[str, ...]) -> Scored:
    """A score over a panel: each reading's points from the first part for it whose conditions
    hold, added. A reading that is missing gives nothing."""
    parts: dict[str, float] = {}
    have = set(background)
    for part in score.parts:
        if part.reading not in panel or part.reading in parts:
            continue
        if part.background is not None and part.background not in have:
            continue
        if any(panel.get(r) != v for r, v in part.when.items()):
            continue
        parts[part.reading] = band_points(part.bands, panel[part.reading])
    return Scored(sum(parts.values()), max(parts.values(), default=0.0), parts)


class Readings:
    """Readings and scores in a running world. Off unless content names readings."""

    def __init__(self, world: World) -> None:
        self.world = world
        model = world.population.clinical if world.population is not None else None
        self.defs: dict[str, ReadingDef] = {r.reading: r for r in model.readings} if model else {}
        self.scores: dict[str, Score] = {s.score: s for s in world.hospital.scores}

    @property
    def on(self) -> bool:
        return bool(self.defs)

    def resting(self, patient: Patient, name: str) -> float:
        w, spec = self.world, self.defs[name]
        value = w.params.number(spec.resting[6:], "reading", patient.id, name, "resting")
        for background in w.states.background(patient):
            ref = spec.shifts.get(background)
            if ref is not None:
                value += w.params.number(ref[6:], "reading", patient.id, name, "shift", background)
        return value

    def number(self, patient: Patient, name: str, at: float) -> float:
        """The number a measurement of ``name`` shows at ``at``, before banding."""
        w, spec = self.world, self.defs[name]
        value = self.resting(patient, name)
        dims = w.states.values(patient, at)
        for dimension, ref in sorted(spec.per_dimension.items()):
            weight = w.params.number(ref[6:], "reading", patient.id, name, "weight", dimension)
            value += weight * dims.get(dimension, 0.0)
        moment = int(round(at))
        if spec.noise is not None:
            sigma = w.params.number(spec.noise[6:], "reading", patient.id, name, "noise-size")
            value += sigma * float(
                w.rng.named("reading", patient.id, name, "noise", moment).normal()
            )
        if spec.artefact is not None and spec.artefact_size is not None:
            share = w.params.number(spec.artefact[6:], "reading", patient.id, name, "artefact")
            if w.rng.uniform("reading", patient.id, name, "artefact", moment) < share:
                value += w.params.number(
                    spec.artefact_size[6:], "reading", patient.id, name, "artefact-size", moment
                )
        if spec.low is not None:
            value = max(spec.low, value)
        if spec.high is not None:
            value = min(spec.high, value)
        if spec.precision > 0:
            value = round(value / spec.precision) * spec.precision
            value = round(value, max(0, -int(math.floor(math.log10(spec.precision)))))
        return value

    def read(self, patient: Patient, name: str, at: float) -> Value:
        spec = self.defs[name]
        number = self.number(patient, name, at)
        if not spec.bands:
            return number
        for band in spec.bands:
            if band.below is None or number < band.below:
                return band.value
        return spec.bands[-1].value

    def panel(self, patient: Patient, at: float | None = None) -> dict[str, Value]:
        when = self.world.clock.now if at is None else at
        return {name: self.read(patient, name, when) for name in sorted(self.defs)}

    def score(self, name: str, patient: Patient, panel: Mapping[str, Value]) -> Scored:
        return add_up(self.scores[name], panel, self.world.states.background(patient))

    @staticmethod
    def context(panel: Mapping[str, Value], scored: Scored | None) -> dict[str, Any]:
        """Placeholders for a template: ``{reading:<name>}``, ``{score}``, ``{score-part:<name>}``
        — and ``{reading-is:<name>:<value>}``, ``"yes"`` when a banded reading reads so."""
        out: dict[str, Any] = {f"reading:{k}": v for k, v in panel.items()}
        for k, v in panel.items():
            if isinstance(v, str):
                out[f"reading-is:{k}:{v}"] = "yes"
        if scored is not None:
            # Points are whole numbers when the table's are: written as such, so a field the
            # record holds as an integer gets 7, not 7.0 (review of part 5).
            out["score"] = _whole(scored.total)
            out["score-top-part"] = _whole(scored.top_part)
            out.update({f"score-part:{k}": _whole(v) for k, v in scored.parts.items()})
        return out

    # ----------------------------------------------------------------- measuring

    def measured(
        self,
        patient: Patient,
        case: Any,
        by: str | None,
        score: str | None,
        documents_as: str | None,
        why: str,
    ) -> Scored | None:
        """Someone measured the patient: the panel at this moment, its score, the log, and the
        record as content's template says. Returns the score, for the calling rule."""
        w = self.world
        now = w.clock.now
        panel = self.panel(patient, now)
        scored = self.score(score, patient, panel) if score and score in self.scores else None
        last: dict[str, Any] = {"at": now}
        if scored is not None:
            last.update(score=scored.total, top=scored.top_part)
        w.states._store(patient, last=last)
        w.note(
            "measured",
            subject=patient.id,
            unit=case.unit,
            person=by,
            why=why,
            readings=dict(panel),
            **({"score": scored.total, "top_part": scored.top_part} if scored else {}),
        )
        w.leaving.measured(patient.id, panel)
        if documents_as:
            context = self.context(panel, scored)
            # What in the record asked for this set, if something did (an agent's Task): the
            # template may name it (``basedOn``). Given only when there is one, so a set nobody
            # asked for is noted and written exactly as before (0.10.1).
            asked = w.truth.get(Request, case.request) if getattr(case, "request", None) else None
            if asked is not None and asked.origin:
                context["origin"] = asked.origin
            w._document(documents_as, case, author=by or "", **context)
        return scored
