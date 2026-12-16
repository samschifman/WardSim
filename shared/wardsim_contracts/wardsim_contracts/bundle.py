# SPDX-License-Identifier: Apache-2.0
"""The run bundle contract (part 3, H61): what the simulator writes and what a judge may read.

A run bundle is a folder. A judge needs nothing of the engine to read one: this module says which
files there are, the form of a log entry, how the opening state of the measured period is given,
which fields of an entry are execution details, and how a run's identities are taken. It uses the
standard library and pydantic only, so an outsider that imports ``wardsim_contracts`` and nothing
else of WardSim's can open a bundle.

Files of a bundle (``BUNDLE_FORMAT`` 3)::

    identity.json      who made the run and what it was: see :class:`BundleIdentity`
    manifest.json      the run manifest as given, the seed as used, and provenance
    parameters.json    the resolved parameter set
    opening.ndjson     the opening state of the measured period, as log entries (may be empty)
    log.ndjson         the run log, one entry per line
    log.parquet        the same log, if pyarrow was installed
    measures.json      the simulator's own neutral measures
    snapshots/         named snapshots of the whole kernel (the engine's own form)

Only ``identity.json``, ``opening.ndjson`` and ``log.ndjson`` are part of this contract; the
others may be read but their form is the engine's.
"""

from __future__ import annotations

import gzip
import hashlib
import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

#: The form of a bundle this contract describes. Bundles written before part 3 have no
#: ``identity.json`` and are of form 2; ``wardsim run convert`` brings them to this one.
BUNDLE_FORMAT = 3

IDENTITY = "identity.json"
OPENING = "opening.ndjson"
LOG = "log.ndjson"

#: Kinds of log entry that say what happened in the simulated world. Everything else — the run's
#: lifecycle, the clock's pacing, the operator's calls — is an execution detail.
SIMULATION_KINDS = frozenset({"truth", "record", "message", "disruption", "agent_request", "timer"})
#: Fields of a log entry that are execution details: they say when, where or in what order a
#: run happened to be written, not what happened in it.
EXECUTION_FIELDS = frozenset({"seq", "wallTime", "cause"})
#: Fields of a record entry's payload that are execution details: the record server's own count
#: of versions, which depends on how writes were batched to it, not on the run (H76 on the real
#: stack: two changes in one instant may reach HAPI as one write or two).
RECORD_EXECUTION_FIELDS = frozenset({"version"})
#: Execution details of a bundle's identity: two runs that differ only in these are the same run.
#: How a value was arrived at (package ids and hashes, overrides, ``calibrated`` entries) is one;
#: the value is not.
EXECUTION_IDENTITY_FIELDS = frozenset(
    {"runId", "createdAt", "host", "wallSeconds", "packages", "overrides", "runSpecDigest"}
)
#: Significant figures numbers are hashed to: the same on every platform (CI, 14 Dec 2026).
DIGEST_SIGNIFICANT_FIGURES = 10


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, frozen=True)


class LogEntryEnvelope(_Model):
    """One entry of the run log or of the opening state.

    ``kind`` ``truth`` entries change the world's truth: ``payload`` holds ``change`` (``create``,
    ``update`` or ``delete``), ``entityKind``, ``entityId``, ``before`` and ``after``; or they
    note something that happened, with ``payload.event`` naming it (``point``, ``departed`` …).
    """

    seq: int
    sim_time: float = Field(alias="simTime")
    wall_time: float = Field(alias="wallTime")
    kind: str
    visibility: Literal["observable", "internal"]
    actor: str = ""
    cause: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class BundleIdentity(_Model):
    """``identity.json``: who made a run and what it was (§4.5 of the part 3 plan)."""

    bundle_format: int = Field(BUNDLE_FORMAT, alias="bundleFormat")
    run_id: str = Field(alias="runId")
    #: The simulator build: its version and a digest of its source.
    build: str
    #: A digest of the effective run specification: packages and resolved parameters, calendar
    #: start, length, warm-up, every enabled disruption script's contents, and what is attached.
    run_spec_digest: str = Field(alias="runSpecDigest")
    seed: int
    #: The effective run specification itself, in plain form, so a pairing can say what differs.
    run_spec: dict[str, Any] = Field(alias="runSpec")
    #: Mechanisms the configuration turns on (plug-in bindings and capabilities). A measure that
    #: depends on one that is absent is ``inactive``, never zero.
    mechanisms: tuple[str, ...] = ()
    #: What is attached to the run: empty for nothing.
    attached: tuple[str, ...] = ()
    #: The simulated seconds the measured period runs between.
    measured_from: float = Field(0.0, alias="measuredFrom")
    measured_to: float | None = Field(None, alias="measuredTo")
    #: Written when the run is closed: a digest of the opening entries and the simulation entries
    #: of the log, leaving out execution details. "The same run".
    simulation_digest: str | None = Field(None, alias="simulationDigest")
    entries: int | None = None
    #: Written with the digest: true when the run's clock reached the end of the run, false
    #: when it was stopped or failed first. A run is reused, or judged, only when it completed;
    #: a bundle sealed before this field existed has none.
    completed: bool | None = None
    #: How it came to be in this form: ``written`` by the simulator, or ``converted`` from form 2.
    origin: Literal["written", "converted"] = "written"


class BundleFormatError(Exception):
    """A folder that is not a run bundle of the form this contract describes."""


def steady(value: Any) -> Any:
    """``value`` with every number written to ten significant figures."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, float):
        return format(value, f".{DIGEST_SIGNIFICANT_FIGURES}g")
    if isinstance(value, dict):
        return {str(k): steady(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [steady(v) for v in value]
    return value


def canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest_of(data: Any) -> str:
    """SHA-256 of the canonical JSON of ``data`` with its numbers steadied."""
    return hashlib.sha256(canonical(steady(data)).encode()).hexdigest()


def is_simulation_entry(entry: dict[str, Any]) -> bool:
    return str(entry.get("kind")) in SIMULATION_KINDS


def simulation_part(entry: dict[str, Any]) -> dict[str, Any]:
    """What of an entry must be the same in two executions of the same run."""
    part = {k: v for k, v in entry.items() if k not in EXECUTION_FIELDS}
    payload = part.get("payload")
    if part.get("kind") == "record" and isinstance(payload, dict):
        part["payload"] = {k: v for k, v in payload.items() if k not in RECORD_EXECUTION_FIELDS}
    return part


def simulation_digest(
    opening: Iterable[dict[str, Any]], log: Iterable[dict[str, Any]]
) -> tuple[str, int]:
    """The simulation digest of a run: its opening entries, then its log's simulation entries,
    each without execution details and with numbers steadied. Returns the digest and the number
    of entries it covers."""
    h = hashlib.sha256()
    count = 0
    for part, entries in (("opening", opening), ("log", log)):
        h.update(part.encode())
        for entry in entries:
            if not is_simulation_entry(entry):
                continue
            h.update(canonical(steady(simulation_part(entry))).encode())
            h.update(b"\n")
            count += 1
    return h.hexdigest(), count


def run_completed(log: Iterable[dict[str, Any]]) -> bool:
    """Whether a run log shows the run completed: its clock's last change of state is to
    ``finished`` (a run stopped or failed first ends ``stopped``, or not at all)."""
    last: str | None = None
    for entry in log:
        if entry.get("kind") == "clock":
            payload = entry.get("payload") or {}
            if payload.get("event") == "state_changed":
                last = payload.get("state")
    return last == "finished"


def read_entries(path: Path) -> Iterator[dict[str, Any]]:
    """Entries of an NDJSON file, one at a time; the file may be kept gzipped, as
    ``<name>.gz``, by whoever keeps the bundle (a calibration trims its runs once judged)."""
    packed = path.with_name(path.name + ".gz")
    if not path.exists() and packed.exists():
        with gzip.open(packed, "rt", encoding="utf-8") as fh:
            yield from _entries(packed, fh)
        return
    if not path.exists():
        return
    with path.open(encoding="utf-8") as fh:
        yield from _entries(path, fh)


def _entries(path: Path, fh: Iterable[str]) -> Iterator[dict[str, Any]]:
    for number, line in enumerate(fh, start=1):
        if not line.strip():
            continue
        try:
            yield json.loads(line)
        except ValueError as exc:
            raise BundleFormatError(f"{path}: line {number} is damaged") from exc


def open_identity(bundle: Path) -> BundleIdentity:
    """The identity of a bundle of this contract's form, or a refusal naming the conversion."""
    target = Path(bundle) / IDENTITY
    if not (Path(bundle) / LOG).exists() and not (Path(bundle) / (LOG + ".gz")).exists():
        raise BundleFormatError(f"{bundle} is not a run bundle: no {LOG}")
    if not target.exists():
        raise BundleFormatError(
            f"{bundle} is a run bundle of an older form (no {IDENTITY}); bring it to form "
            f"{BUNDLE_FORMAT} with `wardsim run convert {bundle}`, which changes no entry"
        )
    identity = BundleIdentity.model_validate_json(target.read_text())
    if identity.bundle_format != BUNDLE_FORMAT:
        raise BundleFormatError(
            f"{bundle} is of bundle form {identity.bundle_format}; this reader knows form "
            f"{BUNDLE_FORMAT}"
        )
    return identity


def spec_difference(a: dict[str, Any], b: dict[str, Any], prefix: str = "") -> list[str]:
    """The paths at which two run specifications differ, sorted."""
    paths: list[str] = []
    for key in sorted(set(a) | set(b)):
        here = f"{prefix}{key}"
        x, y = a.get(key), b.get(key)
        if isinstance(x, dict) and isinstance(y, dict):
            paths.extend(spec_difference(x, y, here + "."))
        elif steady(x) != steady(y):
            paths.append(here)
    return paths
