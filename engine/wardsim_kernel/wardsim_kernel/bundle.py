# SPDX-License-Identifier: Apache-2.0
"""The run bundle: a run as a folder you can zip and hand to someone (ARCHITECTURE §5.4, §11).

Layout::

    <run id>/
      manifest.json      the run manifest as given, the seed as used, and provenance
      parameters.json    the resolved parameter set (every parameter after extension and override)
      log.ndjson         the run log, one entry per line
      log.parquet        the same log, written when the run ends (if pyarrow is installed)
      measures.json      neutral measures, written when the run ends
      snapshots/         named snapshots of the whole kernel

The bundle is the durable record of a run. A database keeps only the list of runs.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Any

from wardsim_kernel.recorder import LogEntry

MANIFEST = "manifest.json"
PARAMETERS = "parameters.json"
LOG = "log.ndjson"
LOG_PARQUET = "log.parquet"
MEASURES = "measures.json"
SNAPSHOTS = "snapshots"


def canonical_json(data: Any) -> str:
    """JSON with sorted keys and no spare whitespace: the form that is hashed."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def content_hash(data: Any) -> str:
    """SHA-256 of the canonical JSON of ``data``."""
    return hashlib.sha256(canonical_json(data).encode()).hexdigest()


@dataclass(frozen=True)
class PackageRef:
    """One content package a run was made from. The hash is its identity; the version a label."""

    kind: str
    id: str
    version: str
    hash: str

    def to_dict(self) -> dict[str, str]:
        return {"kind": self.kind, "id": self.id, "version": self.version, "hash": self.hash}


#: The version of the run log's form (H37). 1: before H37 — entries do not say what they involve
#: and agent writes carry no request id. 2: every entry about the world names what it involves,
#: and an agent's write carries the request id the events it causes name.
LOG_FORMAT_VERSION = 2


@dataclass(frozen=True)
class Provenance:
    """What a run was made from. The seed and the resolved-parameter hash are its identity."""

    run_id: str
    seed: int
    #: True if the operator gave no seed and one was drawn.
    seed_drawn: bool
    #: The run manifest exactly as it was given.
    manifest: dict[str, Any] = field(default_factory=dict)
    packages: tuple[PackageRef, ...] = ()
    vocabularies: dict[str, str] = field(default_factory=dict)
    resolved_parameters_hash: str = ""
    engine_version: str = ""
    #: If the run started from a snapshot: which, what it was made from, and what differs.
    started_from: dict[str, Any] | None = None
    #: The form of the run log (H37); a bundle written before it says nothing, which reads as 1.
    log_format: int = LOG_FORMAT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "runId": self.run_id,
            "seed": self.seed,
            "seedDrawn": self.seed_drawn,
            "manifest": self.manifest,
            "packages": [p.to_dict() for p in self.packages],
            "vocabularies": self.vocabularies,
            "resolvedParametersHash": self.resolved_parameters_hash,
            "engineVersion": self.engine_version,
            "startedFrom": self.started_from,
            "logFormat": self.log_format,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Provenance:
        return cls(
            run_id=str(data["runId"]),
            seed=int(data["seed"]),
            seed_drawn=bool(data.get("seedDrawn", False)),
            manifest=dict(data.get("manifest", {})),
            packages=tuple(PackageRef(**p) for p in data.get("packages", [])),
            vocabularies=dict(data.get("vocabularies", {})),
            resolved_parameters_hash=str(data.get("resolvedParametersHash", "")),
            engine_version=str(data.get("engineVersion", "")),
            started_from=data.get("startedFrom"),
            log_format=int(data.get("logFormat", 1)),
        )

    def identity(self) -> tuple[int, str]:
        """What must match for a replay: the seed and the resolved parameter set."""
        return (self.seed, self.resolved_parameters_hash)


class BundleError(Exception):
    """A bundle that is missing, damaged, or not the one expected."""


class RunBundle:
    """Reads and writes one run's folder."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._log: IO[str] | None = None

    # ------------------------------------------------------------------ writing

    @classmethod
    def create(
        cls, path: Path, provenance: Provenance, parameters: dict[str, Any] | None = None
    ) -> RunBundle:
        """Start a bundle for a new run. Refuses to write over an existing one."""
        path = Path(path)
        if (path / MANIFEST).exists():
            raise BundleError(f"a run bundle already exists at {path}")
        (path / SNAPSHOTS).mkdir(parents=True, exist_ok=True)
        parameters = parameters or {}
        if not provenance.resolved_parameters_hash:
            provenance = Provenance(
                **{
                    **provenance.__dict__,
                    "resolved_parameters_hash": content_hash(parameters),
                }
            )
        (path / MANIFEST).write_text(json.dumps(provenance.to_dict(), indent=2, sort_keys=True))
        (path / PARAMETERS).write_text(json.dumps(parameters, indent=2, sort_keys=True))
        bundle = cls(path)
        bundle._log = (path / LOG).open("a", encoding="utf-8")
        return bundle

    def append(self, entry: LogEntry) -> None:
        """Write one log entry. This makes the bundle a :class:`~recorder.LogSink`."""
        if self._log is None:
            self._log = (self.path / LOG).open("a", encoding="utf-8")
        self._log.write(canonical_json(entry.to_dict()) + "\n")

    def flush(self) -> None:
        if self._log is not None:
            self._log.flush()

    def write_snapshot(self, name: str, snapshot: dict[str, Any]) -> Path:
        self.flush()
        target = self.path / SNAPSHOTS / f"{name}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(canonical_json(snapshot))
        return target

    def write_measures(self, measures: dict[str, Any]) -> None:
        (self.path / MEASURES).write_text(json.dumps(measures, indent=2, sort_keys=True))

    def close(self, *, parquet: bool = True) -> None:
        """Finish the bundle: close the log and, if possible, write it as Parquet too — once,
        however often it is closed (A3)."""
        if self._log is None:
            return
        self._log.close()
        self._log = None
        if parquet:
            self.write_parquet()

    def write_parquet(self, *, batch: int = 20_000) -> bool:
        """Write the log as Parquet beside the NDJSON. False if pyarrow is not installed.

        Written a batch of entries at a time, so a long run's log is never held whole (H27).
        """
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
        except ImportError:
            return False
        names = ("seq", "simTime", "wallTime", "kind", "visibility", "actor", "cause", "payload")
        schema = pa.schema(
            [
                ("seq", pa.int64()),
                ("simTime", pa.float64()),
                ("wallTime", pa.float64()),
                ("kind", pa.string()),
                ("visibility", pa.string()),
                ("actor", pa.string()),
                ("cause", pa.int64()),
                ("payload", pa.string()),
            ]
        )
        columns: dict[str, list[Any]] = {name: [] for name in names}
        with pq.ParquetWriter(self.path / LOG_PARQUET, schema) as writer:

            def flush() -> None:
                writer.write_table(pa.table(columns, schema=schema))
                for values in columns.values():
                    values.clear()

            count = 0
            for entry in self.log():
                row = entry.to_dict()
                row["payload"] = canonical_json(row["payload"])
                for name, values in columns.items():
                    values.append(row[name])
                count += 1
                if count % batch == 0:
                    flush()
            if count % batch or count == 0:
                flush()
        return True

    # ------------------------------------------------------------------ reading

    @property
    def provenance(self) -> Provenance:
        try:
            return Provenance.from_dict(json.loads((self.path / MANIFEST).read_text()))
        except FileNotFoundError as exc:
            raise BundleError(f"{self.path} is not a run bundle: no {MANIFEST}") from exc

    @property
    def parameters(self) -> dict[str, Any]:
        data: dict[str, Any] = json.loads((self.path / PARAMETERS).read_text())
        return data

    @property
    def measures(self) -> dict[str, Any]:
        target = self.path / MEASURES
        data: dict[str, Any] = json.loads(target.read_text()) if target.exists() else {}
        return data

    def log(self) -> Iterator[LogEntry]:
        """Every entry of the run log, in order."""
        self.flush()
        target = self.path / LOG
        if not target.exists():
            return
        with target.open(encoding="utf-8") as fh:
            for number, line in enumerate(fh, start=1):
                if not line.strip():
                    continue
                try:
                    yield LogEntry.from_dict(json.loads(line))
                except (ValueError, KeyError) as exc:
                    raise BundleError(f"{target}: line {number} is damaged") from exc

    def snapshots(self) -> list[str]:
        folder = self.path / SNAPSHOTS
        return sorted(p.stem for p in folder.glob("*.json")) if folder.exists() else []

    def read_snapshot(self, name: str) -> dict[str, Any]:
        target = self.path / SNAPSHOTS / f"{name}.json"
        if not target.exists():
            raise BundleError(f"no snapshot named '{name}' in {self.path}")
        data: dict[str, Any] = json.loads(target.read_text())
        return data

    def summary(self) -> dict[str, Any]:
        """What ``wardsim run inspect`` shows."""
        prov = self.provenance
        count, last_sim, kinds = 0, 0.0, {}  # type: ignore[var-annotated]
        for entry in self.log():
            count += 1
            last_sim = entry.sim_time
            kinds[entry.kind.value] = kinds.get(entry.kind.value, 0) + 1
        return {
            "runId": prov.run_id,
            "seed": prov.seed,
            "seedDrawn": prov.seed_drawn,
            "packages": [p.to_dict() for p in prov.packages],
            "resolvedParametersHash": prov.resolved_parameters_hash,
            "engineVersion": prov.engine_version,
            "entries": count,
            "entriesByKind": dict(sorted(kinds.items())),
            "lastSimTime": last_sim,
            "snapshots": self.snapshots(),
            "hasParquet": (self.path / LOG_PARQUET).exists(),
        }


def diff_logs(a: RunBundle, b: RunBundle) -> dict[str, Any]:
    """Compare two runs' logs entry for entry, ignoring wall-clock time.

    Returns ``{"identical": True, "entries": n}``, or the first place they differ.
    """
    left, right = a.log(), b.log()
    index = 0
    while True:
        x, y = next(left, None), next(right, None)
        if x is None and y is None:
            return {"identical": True, "entries": index}
        index += 1
        if x is None or y is None:
            return {
                "identical": False,
                "firstDifference": index,
                "reason": "one log is longer",
                "a": x.comparable() if x else None,
                "b": y.comparable() if y else None,
            }
        if x.comparable() != y.comparable():
            return {
                "identical": False,
                "firstDifference": index,
                "reason": "entries differ",
                "a": x.comparable(),
                "b": y.comparable(),
            }
