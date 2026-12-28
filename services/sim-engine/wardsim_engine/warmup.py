# SPDX-License-Identifier: Apache-2.0
"""The warm-up run: from empty, with no agents, for the length its manifest states.

It is an ordinary run made from an ordinary run manifest. The only thing special about it is that
a snapshot is taken when it ends. How long it runs is stated, never decided by looking at how
full the hospital has become.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

from wardsim_content.offsets import parse_duration
from wardsim_contracts.run_state import RunState

from wardsim_content import RunManifest
from wardsim_kernel import ClockSettings, EntryKind, LogEntry
from wardsim_record import MemoryBackend

from .host import EngineHost, RunSettings
from .snapshots import END

#: A warm-up holds the clock for nobody.
UNATTENDED = ClockSettings(tail_seconds=0.0, tail_after_publish=False, quiet_speed=None)


class WarmUpFailed(RuntimeError):
    """A warm-up that did not reach its end, or could not be written down."""


def run_warm_up(
    settings: RunSettings, *, runs_dir: Path | None = None, timeout: float = 3600.0
) -> tuple[dict[str, Any], Path | None]:
    """Run ``settings`` to its end unattended; the final snapshot and its bundle's path."""
    snapshot, bundle_path, _points = warm_up_with_points(
        settings, runs_dir=runs_dir, timeout=timeout
    )
    return snapshot, bundle_path


def warm_up_with_points(
    settings: RunSettings, *, runs_dir: Path | None = None, timeout: float = 3600.0
) -> tuple[dict[str, Any], Path | None, list[dict[str, Any]]]:
    """Run ``settings`` to its end unattended. Returns the final snapshot and its bundle's path.

    The record is kept in memory: a warm-up writes to no record server. The run that starts from
    the snapshot sends the whole record when it begins.
    """
    if settings.length_seconds is None:
        raise WarmUpFailed("a warm-up needs a length")
    if settings.snapshot is not None:
        raise WarmUpFailed("a warm-up starts from an empty hospital, not from a snapshot")
    host = EngineHost(runs_dir=runs_dir, record_backend=MemoryBackend())
    settings = RunSettings(
        **{**settings.__dict__, "clock": UNATTENDED, "snapshot_at_end": END, "disruptions": ()}
    )
    host.create_run(settings)
    bundle_path = host.bundle.path if host.bundle is not None else None
    passed = PointsPassed()
    if host.kernel is not None:
        host.kernel.recorder.subscribe(passed.see)
    host.start()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if host.state is RunState.COMPLETED and host.bundle is None:
            break
        if host.state is RunState.STOPPED:
            raise WarmUpFailed("the warm-up was stopped before it reached its end")
        if host.state is RunState.FAILED:  # R1-19: at once, with its cause
            raise WarmUpFailed(f"the warm-up failed: {host.failure_reason}")
        time.sleep(0.02)
    else:
        host.stop()
        raise WarmUpFailed(f"the warm-up did not finish within {timeout:.0f} seconds")
    if host.last_snapshot is None:
        raise WarmUpFailed("the warm-up ended but no snapshot could be taken; see its run log")
    passed.last = host.last_snapshot
    return host.last_snapshot, bundle_path, passed.entries()


class PointsPassed:
    """The named points each patient passed during a warm-up, kept only while they are there
    (part 3, H61): the opening state of the run that follows says which points a patient already
    in the hospital has passed, and when."""

    def __init__(self) -> None:
        self.by_subject: dict[str, list[dict[str, Any]]] = {}
        self.last: dict[str, Any] | None = None

    def see(self, entry: LogEntry) -> None:
        if entry.kind is not EntryKind.TRUTH:
            return
        payload = entry.payload
        if payload.get("event") == "point" and payload.get("subject"):
            self.by_subject.setdefault(str(payload["subject"]), []).append(entry.to_dict())
        elif payload.get("entityKind") == "patient" and payload.get("change") == "remove":
            self.by_subject.pop(str(payload.get("entityId")), None)

    def entries(self) -> list[dict[str, Any]]:
        present: set[str] = set()
        if self.last is not None:
            for patient in self.last["truth"].get("entities", {}).get("patient", []):
                present.add(str(patient.get("id")))
        return [e for s in sorted(self.by_subject) if s in present for e in self.by_subject[s]]


def warm_up_for(
    content_dir: Path, manifest: RunManifest, seed: int
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The snapshot for a manifest that says ``warm_up``: start empty and run that long first.

    The warm-up uses the manifest's own packages, overrides and seed, and ends at the moment
    the manifest's run starts.
    """
    from .control import settings_from_manifest

    assert manifest.warm_up is not None
    length = manifest.warm_up.length
    before = manifest.model_copy(
        update={
            "warm_up": None,
            "snapshot": None,
            "disruptions": (),
            "length": length,
            "start": manifest.start - timedelta(seconds=parse_duration(length)),
        }
    )
    cache = os.environ.get(WARM_UP_CACHE)
    where = Path(cache) / f"{warm_up_key(content_dir, before, seed)}.json" if cache else None
    if where is not None and where.is_file():
        kept = json.loads(where.read_text())
        return kept["snapshot"], kept["points"]
    snapshot, _, points = warm_up_with_points(
        settings_from_manifest(content_dir, before, seed=seed)
    )
    if where is not None:
        where.parent.mkdir(parents=True, exist_ok=True)
        # Unique, not by process id: two containers may share one, on one mounted folder.
        partial = where.with_suffix(f".{uuid.uuid4().hex}.part")
        partial.write_text(json.dumps({"snapshot": snapshot, "points": points}))
        partial.replace(where)
        # What is read back is what a later run gets: give this run the same.
        kept = json.loads(where.read_text())
        return kept["snapshot"], kept["points"]
    return snapshot, points


#: A folder to keep warm-ups in, by what made them; unset (the default), nothing is kept.
WARM_UP_CACHE = "WARDSIM_WARM_UP_CACHE"


def warm_up_key(content_dir: Path, before: RunManifest, seed: int) -> str:
    """What a warm-up is: the simulator build, the manifest it runs (packages by content
    digest, overrides, start, length) and the seed. The same key, the same warm-up."""
    from wardsim_kernel.bundle import content_hash

    from wardsim_content import ContentLibrary, PackageKind

    from .build import build_identity

    library = ContentLibrary(content_dir)
    packages = [
        library.package(kind, getattr(before, kind.value).id).hash
        for kind in (PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR)
    ]
    return content_hash(
        {
            "build": build_identity(),
            "packages": packages,
            "manifest": before.model_dump(mode="json"),
            "seed": seed,
        }
    )[:24]
