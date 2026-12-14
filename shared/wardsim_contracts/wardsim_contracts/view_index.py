# SPDX-License-Identifier: Apache-2.0
"""The view index of a run bundle, format 2 (H45; format 2 after the review of part 2): what
the engine writes under ``view/`` and the viewer and the API read. Written by
``wardsim_kernel.view``; these models are its contract, exported as JSON Schema by
``make schema``. A log entry inside a chunk is the run log's own entry (``LogEntry``), except that
a record write carries ``address`` in place of its resource, and ``about``: the patient it is
about, if any. ``entries_after`` reads the files, for the engine and the API alike."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

VIEW_FORMAT = 2
#: Live only: ``view/open/<hour>.ndjson``, the entries of the hour still open, one JSON object a
#: line — ``{"entry": ..., "body": ...}`` — removed once the hour is closed into its chunk.
OPEN = "open"

#: A pointer to a record body: [hour, seq] of the write in view/record/<hour>.json, and the
#: patient (their id in the truth) the resource is about, if any (format 2).
Pointer = tuple[int, int, str | None]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ViewSpan(_Strict):
    firstSeq: int
    lastSeq: int
    simStart: float = Field(
        0.0,
        description="Where simulated time begins: 0, or the moment of the snapshot it began from",
    )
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
    seed: str | None = Field(None, description="The run's seed, as a decimal string (U21)")
    start: str | None = Field(
        None, description="The calendar moment simulated time 0 stands for, ISO 8601"
    )
    live: bool | None = Field(
        None, description="Present and true while the run is still being written (H47)"
    )


class ViewKey(_Strict):
    """``view/keys/<hour>.json``: the state at the start of an hour."""

    hour: int
    seq: int = Field(description="The last entry before the key; 0 if none (format 2)")
    truth: dict[str, dict[str, dict[str, Any]]] = Field(
        description="The live truth: entity kind -> id -> entity"
    )
    record: dict[str, Pointer] = Field(
        description='"Type/id" -> [hour, seq, subject] of the write in view/record/<hour>.json, '
        "for resources about nothing, or about something still in the truth (format 2)"
    )


class LiveKey(_Strict):
    """The state of a run in progress "as of now" (H47): a keyframe, plus the bodies of record
    writes made in the hour still open, which are not on disk yet."""

    hour: int
    seq: int
    simTime: float
    truth: dict[str, dict[str, dict[str, Any]]]
    record: dict[str, Pointer]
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


def entries_after(
    folder: Path, seq: int, *, upto: int | None = None
) -> Iterator[tuple[dict[str, Any], dict[str, Any] | None]]:
    """Every entry of a run's view index after ``seq``, in order, as a chunk holds it, with a
    record write's body: from the closed hours' chunks, then the open hour's file while the run
    is live (A1, A7). What the observer stream sends a watcher who says where they got to."""
    folder = Path(folder)
    # The open hour first, then the index: an hour that closes in between is then in its chunk,
    # not missed between the two (A7).
    opened: list[dict[str, Any]] = []
    for path in sorted((folder / OPEN).glob("*.ndjson"), key=lambda p: int(p.stem)):
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        for line in text.splitlines():
            try:
                opened.append(json.loads(line))
            except ValueError:
                break  # the last line, half written: the next read has it whole
    index = json.loads((folder / "index.json").read_text())
    last = seq
    for hour, _first, final in index.get("hours", []):
        if final <= last:
            continue
        bodies: dict[str, Any] | None = None
        chunk = json.loads((folder / "chunks" / f"{hour}.json").read_text())
        for entry in chunk:
            number = int(entry["seq"])
            if number <= last:
                continue
            if upto is not None and number > upto:
                return
            body = None
            if entry.get("kind") == "record":
                if bodies is None:
                    path = folder / "record" / f"{hour}.json"
                    bodies = json.loads(path.read_text()) if path.is_file() else {}
                body = bodies.get(str(number))
            last = number
            yield entry, body
    for row in opened:
        entry = row["entry"]
        number = int(entry["seq"])
        if number <= last:
            continue
        if upto is not None and number > upto:
            return
        last = number
        yield entry, row.get("body")
