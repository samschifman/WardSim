# SPDX-License-Identifier: Apache-2.0
"""The standard contract (part 3, H65–H67): a reference set of figures, as data.

A standard is a folder (beside the others of its kind) with ``standard.yaml``, ``sources.csv``
and a README, and for a region perhaps ``inputs.yaml``. It holds **outcome goals only** —
figures taken over many patients — never a path, a sequence, a schedule or anything about one
patient: this contract has no place for them and refuses fields it does not know.

Every figure states the measure it speaks to **as a specification, not a name** (§4.3 of the part 3
plan): which patients, where the clock starts and stops, the statistic, what is done with patients
still in care, and the unit. A judge compares a figure with one of its own measures only when
every field matches; otherwise the figure is "not comparable", with the fields that differ.

The same :class:`MeasureSpec` describes a judge's own measures in its ``describe`` output, so two
parties can tell they mean the same measure.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Statistic = Literal["median", "mean", "share", "rate", "count", "level"]
Form = Literal["duration", "share", "rate", "count", "level", "day-share"]
StillInCare = Literal["excluded", "counted-to-end", "not-applicable"]
OpenAtStart = Literal["excluded", "counted-from-start", "not-applicable"]
Role = Literal["outcome", "guard"]
Part = Literal["who_arrives", "what_happens"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, frozen=True)


class Cohort(_Model):
    """Which patients (or places, or people) a measure is over. Every field narrows it; an empty
    cohort is everyone the form counts. Values are names from the shared vocabularies."""

    #: Demand sources patients came from (``walk-in``), or ``any``.
    sources: tuple[str, ...] = ()
    #: Patients who passed this named point (``point-b``): e.g. those who stayed.
    passed: tuple[str, ...] = ()
    #: Patients who did not pass this named point: e.g. those sent home.
    not_passed: tuple[str, ...] = ()
    #: Values of a need: ``{"acuity-need": ["1", "2"]}``.
    needs: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    #: For a level: the kind of place (``room``) or of thing held open, and the service its unit
    #: offers.
    place_kind: str | None = None
    service: str | None = None
    #: Adults only, all ages, and the like: said in words so two parties can compare them.
    population: str = "adults"


class MeasureSpec(_Model):
    """What a figure or a measure is, field by field."""

    form: Form
    cohort: Cohort = Field(default_factory=Cohort)
    #: Where the clock starts and stops, as named points (for a duration); the event counted
    #: (for a count, a rate or a share's numerator). Besides the shared vocabulary's points:
    #: ``booked-start`` (the start of the case's booking), ``later:<a>|<b>`` (whichever came
    #: later), and ``event:<name>`` (a fact the log notes, for a count or a rate).
    start: str | None = None
    stop: str | None = None
    #: For a share: the named point whose passing makes a patient count in the numerator.
    numerator: str | None = None
    statistic: Statistic
    #: For a quantile other than the median: 0.9 and the like.
    quantile: float | None = None
    #: For a share of durations: those at most (or at least) this long, in ``threshold_unit``.
    at_most: float | None = None
    at_least: float | None = None
    threshold_unit: Literal["minutes", "hours", "days"] | None = None
    #: For a ``day-share``: the share of days on which the latest ``stop`` of the cohort's cases
    #: fell after this time of day (``15:30``).
    after_time_of_day: str | None = None
    #: For a share over bookings: the booking status that puts one in the numerator.
    booking_status: str | None = None
    still_in_care: StillInCare = "not-applicable"
    open_at_start: OpenAtStart = "not-applicable"
    unit: Literal["minutes", "hours", "days", "share", "per_day", "per_hour", "count", "none"]

    @model_validator(mode="after")
    def _complete(self) -> MeasureSpec:
        if self.form == "duration" and not (self.start and self.stop):
            raise ValueError("a duration needs the named points its clock starts and stops at")
        if self.form == "duration" and self.still_in_care == "not-applicable":
            raise ValueError("a duration says what is done with patients still in care")
        thresholded = self.at_most is not None or self.at_least is not None
        if self.form == "share" and not (self.numerator or self.booking_status or thresholded):
            raise ValueError("a share names what puts a case in its numerator")
        if thresholded and not (self.start and self.stop and self.threshold_unit):
            raise ValueError("a share of durations needs its clock and the threshold's unit")
        if self.form == "day-share" and not (self.stop and self.after_time_of_day):
            raise ValueError("a day-share names the point and the time of day")
        if self.form in ("rate", "count") and not self.start:
            raise ValueError("a rate or a count names the point it counts")
        if self.form == "level" and not self.cohort.place_kind:
            raise ValueError("a level names the kind of place it is over")
        return self

    def fields(self) -> dict[str, Any]:
        """Every field, flat, for comparing two specifications."""
        data = self.model_dump(mode="json")
        cohort = data.pop("cohort")
        return {**data, **{f"cohort.{k}": v for k, v in cohort.items()}}


def differing_fields(a: MeasureSpec, b: MeasureSpec) -> list[str]:
    """The fields in which two specifications differ: empty means they measure the same thing."""
    left, right = a.fields(), b.fields()
    return sorted(k for k in set(left) | set(right) if left.get(k) != right.get(k))


class Figure(_Model):
    """One figure of a standard."""

    id: str
    description: str
    measure: MeasureSpec
    figure: float
    #: The range inside which a value is as good as the figure: from the source's own spread where
    #: it gives one.
    band: tuple[float, float]
    role: Role = "outcome"
    fewest_cases: int = Field(30, ge=1)
    #: The row of ``sources.csv`` the figure comes from.
    source: str
    note: str = ""

    @model_validator(mode="after")
    def _band_holds_figure(self) -> Figure:
        low, high = self.band
        if not low <= self.figure <= high:
            raise ValueError(
                f"figure {self.id}: {self.figure} is outside its band {list(self.band)}"
            )
        return self


class Fill(_Model):
    """For a standard that extends another: what stands for a figure it has none of."""

    figure: str
    #: ``parent``: the parent's figure stands in; ``none``: the measure has no figure here.
    use: Literal["parent", "none"]
    why: str = ""


class Standard(_Model):
    """``standard.yaml``."""

    contract: Literal["wardsim.standard/1"] = "wardsim.standard/1"
    standard: str
    description: str
    #: What the figures describe, in words: a country, a region, a year.
    place: str
    year: str = ""
    extends: str | None = None
    fills: tuple[Fill, ...] = ()
    who_arrives: tuple[Figure, ...] = ()
    what_happens: tuple[Figure, ...] = ()

    @model_validator(mode="after")
    def _ids_unique(self) -> Standard:
        ids = [f.id for f in (*self.who_arrives, *self.what_happens)]
        twice = sorted({i for i in ids if ids.count(i) > 1})
        if twice:
            raise ValueError(f"figure ids appear twice: {twice}")
        return self

    def figures(self) -> list[tuple[Part, Figure]]:
        return [("who_arrives", f) for f in self.who_arrives] + [
            ("what_happens", f) for f in self.what_happens
        ]


class Input(_Model):
    """One sourced hospital setting that differs in a region (``inputs.yaml``)."""

    address: str
    value: float
    source: str
    note: str = ""


class Inputs(_Model):
    contract: Literal["wardsim.standard-inputs/1"] = "wardsim.standard-inputs/1"
    inputs: tuple[Input, ...] = ()


SOURCE_COLUMNS = ("id", "citation", "url", "opened", "what", "population", "year", "note")


class StandardError(ValueError):
    """A standard that does not keep its contract."""


def load_standard(folder: Path) -> Standard:
    """A standard and its checks: the schema, and that every figure names an opened source."""
    import yaml

    folder = Path(folder)
    path = folder / "standard.yaml"
    if not path.exists():
        raise StandardError(f"{folder} is not a standard: no standard.yaml")
    try:
        standard = Standard.model_validate(yaml.safe_load(path.read_text()))
    except ValueError as exc:
        raise StandardError(f"{path}: {exc}") from exc
    rows = sources_of(folder)
    for _part, figure in standard.figures():
        row = rows.get(figure.source)
        if row is None:
            raise StandardError(
                f"{path}: figure {figure.id} names source '{figure.source}', "
                "which sources.csv does not have"
            )
        if not str(row.get("opened", "")).strip():
            raise StandardError(
                f"{path}: figure {figure.id}'s source '{figure.source}' was not opened"
            )
    return standard


def sources_of(folder: Path) -> dict[str, dict[str, str]]:
    path = Path(folder) / "sources.csv"
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in SOURCE_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise StandardError(f"{path}: columns missing: {missing}")
        return {row["id"]: row for row in reader}


def load_inputs(folder: Path) -> Inputs:
    import yaml

    path = Path(folder) / "inputs.yaml"
    if not path.exists():
        return Inputs()
    return Inputs.model_validate(yaml.safe_load(path.read_text()))
