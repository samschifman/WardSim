# SPDX-License-Identifier: Apache-2.0
"""The view index of a run bundle, format 1 (H45): what the engine writes under ``view/`` and
the viewer and the API read. Written by ``wardsim_kernel.view``; these models are its contract,
exported as JSON Schema by ``make schema``. A log entry inside a chunk is the run log's own entry
(``LogEntry``), except that a record write carries ``address`` in place of its resource."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

VIEW_FORMAT = 1


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ViewSpan(_Strict):
    firstSeq: int
    lastSeq: int
    simEnd: float


class ViewIndex(_Strict):
    """``view/index.json``."""

    format: int = Field(VIEW_FORMAT, description="The view index format")
    run: str
    keyEveryHours: int = Field(description="Simulated hours between keyframes")
    span: ViewSpan
    hours: list[tuple[int, int, int]] = Field(
        description="Each simulated hour with entries: [hour, first seq, last seq]"
    )
    keys: list[int] = Field(description="The hours that have a keyframe, from 0")
    units: list[str]
    seed: int | None = Field(None, description="The run's seed")
    start: str | None = Field(
        None, description="The calendar moment simulated time 0 stands for, ISO 8601"
    )
    live: bool | None = Field(
        None, description="Present and true while the run is still being written (H47)"
    )


class ViewKey(_Strict):
    """``view/keys/<hour>.json``: the state at the start of an hour."""

    hour: int
    truth: dict[str, dict[str, dict[str, Any]]] = Field(
        description="The live truth: entity kind -> id -> entity"
    )
    record: dict[str, tuple[int, int]] = Field(
        description='"Type/id" -> [hour, seq] of the write in view/record/<hour>.json'
    )


class LiveKey(_Strict):
    """The state of a run in progress "as of now" (H47): a keyframe, plus the bodies of record
    writes made in the hour still open, which are not on disk yet."""

    hour: int
    seq: int
    simTime: float
    truth: dict[str, dict[str, dict[str, Any]]]
    record: dict[str, tuple[int, int]]
    pending: dict[str, dict[str, Any]] = Field(
        description="seq -> resource, for record writes of the open hour"
    )
    keyEveryHours: int | None = None
    keys: list[int] | None = Field(None, description="The keyframes on disk so far")
    seed: int | None = None
    start: str | None = None


class ViewSeries(_Strict):
    """``view/series.json``: places held, by unit and kind, every ``step`` seconds."""

    step: float
    held: dict[str, dict[str, list[int]]]
    behind: list[int] | None = Field(
        None, description="Places whose Location says other than the truth, each step (H53)"
    )
    strips: list[dict[str, Any]] | None = Field(
        None, description="The layout's overview strips with their values, each step (H54)"
    )
    activity: list[int] | None = Field(None, description="Log entries in each step (H54)")
    agents: list[int] | None = Field(None, description="Agents' writes in each step (H54)")
    shifts: list[int] | None = Field(None, description="People coming on or off shift (H54)")


class CatalogueItem(_Strict):
    id: str
    unit: str | None = None
    kind: str | None = None
    roles: list[str] | None = None
    ref: str = Field(description="The reference of the thing's FHIR resource")


class ViewCatalogue(_Strict):
    """``view/catalogue.json``: what exists in the run and does not move."""

    units: list[str]
    places: list[CatalogueItem]
    people: list[CatalogueItem]
    devices: list[CatalogueItem]
