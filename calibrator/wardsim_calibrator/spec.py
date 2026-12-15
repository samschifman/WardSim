# SPDX-License-Identifier: Apache-2.0
"""A calibration's specification (part 3, §4.6): what it may move, what it aims at, how it ends,
and what it may cost. Everything a calibration does is decided here, before it runs anything.

Run length and the numbers of seeds may be left out: 14 days, five seeds in each of the tuning,
validation and final sets and three for screening, drawn from the calibrator's own seed
(assumption y). A count or an explicit list may be given instead.
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Seeds(_Model):
    """A count (drawn from the calibrator's seed) or an explicit list."""

    count: int | None = Field(None, ge=1)
    seeds: tuple[int, ...] | None = None


class Tunable(_Model):
    """One value the search may move: an address naming one number that is already a
    parameter, and why it is expected to drive a required measure."""

    address: str
    drives: str = ""
    why: str = ""
    #: Narrower than its range in content, if given; never wider.
    low: float | None = None
    high: float | None = None


class Term(_Model):
    """A required measure: a figure of the standard, by id, and its weight."""

    figure: str
    weight: float = Field(1.0, gt=0)


class Disqualifier(_Model):
    """A guard with a limit, applied to the mean over the seeds judged. A disqualifying guard is
    always required: not compared is out."""

    measure: str
    #: The mean may not be above (``max``) or below (``min``) this.
    max: float | None = None
    min: float | None = None
    why: str = ""

    @model_validator(mode="after")
    def _has_a_limit(self) -> Disqualifier:
        if self.max is None and self.min is None:
            raise ValueError(f"disqualifier {self.measure} needs a max or a min")
        return self


class Stopping(_Model):
    """When to stop searching: no candidate lowered the distance by more than ``improvement`` in
    ``rounds`` rounds; or every required measure's mean is inside its band."""

    improvement: float = 0.01
    rounds: int = Field(2, ge=1)
    #: The smallest step, as a share of a value's range, before the search gives up on it.
    smallest_step: float = 0.03


class Budget(_Model):
    """An allowance, not part of what is asked: left out of the calibration's identity."""

    runs: int = Field(gt=0)
    parallel: int = Field(4, ge=1)
    #: How many of the best candidates are validated, and how many rounds of revision.
    validated: int = Field(3, ge=1)
    revisions: int = Field(2, ge=0)
    #: How long one run set may take, in minutes, before the calibrator ends it and scores the
    #: candidate as out, without trying it again (CHANGES_NEEDED 18.9). Left out, the
    #: simulator's own limits apply.
    run_limit_minutes: float | None = Field(None, gt=0)
    #: Once judged, a run keeps only what a judge reads and its identity, with the two logs
    #: gzipped: a run of the conditions hospital is 2.6 GB as written, and a calibration makes
    #: hundreds (decision 345).
    trim_runs: bool = True


class Common(_Model):
    name: str
    description: str = ""
    #: The standard's folder, and the judge's command.
    standard: str
    judge: tuple[str, ...] = ("uv", "run", "wardsim-judge")
    simulator: tuple[str, ...] = ("uv", "run", "wardsim")
    seed: int = 1


class HospitalSpec(Common):
    """Stage two: the hospital, with the population fixed by stage one."""

    stage: Literal["hospital"] = "hospital"
    #: Stage one's population result, by path: which population to run on, and what is frozen.
    population_result: str
    hospital: str
    behaviour: str
    manifest: str
    length: str = "14d"
    warm_up: str = "28d"
    start: str | None = None
    #: A shortlist to screen, and the most the search may tune (decision A3).
    shortlist: tuple[Tunable, ...]
    most_tuned: int = Field(12, ge=1)
    required: tuple[Term, ...]
    disqualifiers: tuple[Disqualifier, ...] = ()
    tuning: Seeds = Field(default_factory=lambda: Seeds(count=5))
    validation: Seeds = Field(default_factory=lambda: Seeds(count=5))
    final: Seeds = Field(default_factory=lambda: Seeds(count=5))
    screening: int = Field(3, ge=1)
    #: How far validation and final distance may exceed tuning distance.
    margin: float = 0.5
    stopping: Stopping = Field(default_factory=Stopping)
    budget: Budget
    #: Names of what is written: the hospital and behaviour packages, and the configuration.
    writes: str | None = None


class SetsWhat(_Model):
    """A figure one setting determines: the figure, the setting's address, and the conversion."""

    figure: str
    address: str
    #: Setting = figure × factor (e.g. a share given in percent: 0.01; a count a year to a
    #: day: 1/365).
    factor: float = 1.0
    #: The unit of the figure and of the setting, for preflight to check the conversion.
    figure_unit: str
    setting_unit: str


class PopulationSpec(Common):
    """Stage one: the population, with no simulation."""

    stage: Literal["population"] = "population"
    population: str
    start: str
    days: float = 28.0
    #: How many bookings to draw for each booked source.
    bookings: dict[str, int] = Field(default_factory=dict)
    sets_what: tuple[SetsWhat, ...] = ()
    #: Values the fit may move, for figures no one setting determines.
    fit: tuple[Tunable, ...] = ()
    required: tuple[Term, ...] = ()
    held_back: tuple[str, ...] = ()
    generating: Seeds = Field(default_factory=lambda: Seeds(count=3))
    checking: Seeds = Field(default_factory=lambda: Seeds(count=3))
    stopping: Stopping = Field(default_factory=Stopping)
    budget: Budget = Field(default_factory=lambda: Budget(runs=200))
    #: The name of the package written, if one is: ``<population>-<standard>-arrivals``.
    writes: str | None = None


def load_spec(path: Path) -> HospitalSpec | PopulationSpec:
    data = yaml.safe_load(Path(path).read_text())
    if data.get("stage") == "population":
        return PopulationSpec.model_validate(data)
    return HospitalSpec.model_validate(data)


def spec_digest(spec: HospitalSpec | PopulationSpec) -> str:
    """The specification's digest, leaving out the budget and parallelism (allowances)."""
    data = spec.model_dump(mode="json", exclude={"budget"})
    text = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def draw_seeds(spec_seed: int, sets: dict[str, Seeds]) -> dict[str, tuple[int, ...]]:
    """Seeds for each set, distinct across sets: listed ones as given, the rest drawn from the
    calibrator's own seed in a fixed order."""
    rng = random.Random(spec_seed)
    taken: set[int] = {s for one in sets.values() if one.seeds for s in one.seeds}
    found: dict[str, tuple[int, ...]] = {}
    for name in sorted(sets):
        one = sets[name]
        if one.seeds:
            found[name] = tuple(one.seeds)
            continue
        drawn: list[int] = []
        while len(drawn) < (one.count or 5):
            seed = rng.randrange(1, 2**31)
            if seed not in taken:
                taken.add(seed)
                drawn.append(seed)
        found[name] = tuple(drawn)
    return found


def as_dict(spec: HospitalSpec | PopulationSpec) -> dict[str, Any]:
    return spec.model_dump(mode="json", by_alias=True)
