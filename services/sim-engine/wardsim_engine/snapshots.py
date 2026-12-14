# SPDX-License-Identifier: Apache-2.0
"""Snapshots a run can start from, and the rules for when one may be loaded.

A snapshot is the whole of a run's state as plain data, with what it was made from. A **warm-up**
is an ordinary run with no agents, from empty, for the length its manifest states; the snapshot
taken at its end lets later runs begin in a hospital that is already busy. Nothing here tests
whether the hospital is "busy enough": that would be a target.

Loading rules (development plan §5.6):

- a different **hospital** package, or a different vocabulary version: refused;
- a different **population**: loaded, and recorded — the patients in the building keep the course
  they were drawn, and the new population governs who arrives next;
- a different **behaviour**: loaded, and recorded.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.bundle import canonical_json
from wardsim_kernel.bundle import content_hash as _hash

from wardsim_kernel import PackageRef

DEFAULT_SNAPSHOTS_DIR = Path("working") / "snapshots"
#: The name a run's starting snapshot has inside that run's bundle.
START = "start"
#: The name a warm-up's final snapshot has inside the warm-up's bundle.
END = "end"


class SnapshotRefused(ValueError):
    """A snapshot that may not be loaded for this run."""


def default_snapshots_dir() -> Path:
    return Path(os.environ.get("WARDSIM_SNAPSHOTS_DIR", str(DEFAULT_SNAPSHOTS_DIR)))


def snapshot_hash(snapshot: dict[str, Any]) -> str:
    """The identity of a snapshot: everything but which run happened to produce it."""
    return _hash({k: v for k, v in snapshot.items() if k != "producedBy"})


class SnapshotStore:
    """Named snapshots in a directory, one JSON file each."""

    def __init__(self, directory: Path | None = None) -> None:
        self.directory = directory or default_snapshots_dir()

    def path(self, name: str) -> Path:
        if not name or "/" in name or name.startswith("."):
            raise SnapshotRefused(f"'{name}' is not a snapshot name")
        return self.directory / f"{name}.json"

    def names(self) -> list[str]:
        if not self.directory.is_dir():
            return []
        return sorted(p.stem for p in self.directory.glob("*.json"))

    def save(self, name: str, snapshot: dict[str, Any]) -> Path:
        target = self.path(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(canonical_json(snapshot))
        return target

    def load(self, name: str) -> dict[str, Any]:
        target = self.path(name)
        if not target.is_file():
            raise SnapshotRefused(
                f"there is no snapshot named '{name}' in {self.directory}; "
                "make one with `wardsim run warmup <manifest>`"
            )
        data: dict[str, Any] = json.loads(target.read_text())
        return data


def calendar_end(snapshot: dict[str, Any]) -> datetime:
    """The calendar moment the snapshot was taken at: when a run from it starts."""
    start = datetime.fromisoformat(snapshot["calendar"]["start"])
    return start + timedelta(seconds=float(snapshot["simTime"]))


def compare(
    snapshot: dict[str, Any],
    packages: tuple[PackageRef, ...],
    vocabularies: dict[str, str],
) -> dict[str, Any]:
    """What differs between what a snapshot was made from and what a run is made from.

    Raises :class:`SnapshotRefused` where the difference means the snapshot cannot be this
    hospital. Returns the differences that are allowed, to be recorded in the run's bundle.
    """
    made_from = snapshot.get("provenance") or {}
    before = {p["kind"]: p for p in made_from.get("packages", [])}
    now = {p.kind: p for p in packages}
    old_vocab = dict(made_from.get("vocabularies", {}))
    if old_vocab != dict(vocabularies):
        changed = sorted(
            k for k in {*old_vocab, *vocabularies} if old_vocab.get(k) != vocabularies.get(k)
        )
        raise SnapshotRefused(
            "the snapshot was made under different vocabulary versions and cannot be loaded: "
            + ", ".join(f"{k} {old_vocab.get(k)} -> {vocabularies.get(k)}" for k in changed)
        )
    hospital_then, hospital_now = before.get("hospital"), now.get("hospital")
    if hospital_then is None or hospital_now is None:
        raise SnapshotRefused("the snapshot does not say which hospital it was made from")
    if (hospital_then["id"], hospital_then["hash"]) != (hospital_now.id, hospital_now.hash):
        raise SnapshotRefused(
            f"the snapshot was made from hospital '{hospital_then['id']}' "
            f"(version {hospital_then['version']}, {hospital_then['hash'][:12]}) and this run uses "
            f"'{hospital_now.id}' (version {hospital_now.version}, {hospital_now.hash[:12]}): "
            "a snapshot is only loaded into the hospital it was taken in. Run the warm-up again."
        )
    differences: dict[str, Any] = {}
    for kind in ("population", "behaviour"):
        then, new = before.get(kind), now.get(kind)
        if then is None or new is None:
            continue
        if (then["id"], then["hash"]) != (new.id, new.hash):
            differences[kind] = {
                "from": {k: then[k] for k in ("id", "version", "hash")},
                "to": {"id": new.id, "version": new.version, "hash": new.hash},
            }
    if "population" in differences:
        differences["population"]["effect"] = (
            "patients already in the building keep the course they were drawn; "
            "the new population governs who arrives from now on"
        )
    if "behaviour" in differences:
        # No plug-in keeps state of its own in a snapshot yet, so there is nothing to drop.
        differences["behaviour"]["pluginStateDropped"] = []
    return differences
