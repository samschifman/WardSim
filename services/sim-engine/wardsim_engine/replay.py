# SPDX-License-Identifier: Apache-2.0
"""Replay: run a logged run again with no agents attached, and get the same world (§11).

A run's log holds every agent action and the simulated time it arrived. Feeding those back in at
the same points reproduces the run exactly — which gives demo recordings, and lets a judge
re-examine a run without paying for the agents again.

**What "the same" means.** The *world log* is every entry about the world: truth changes, record
changes, agent writes, timers, disruptions and messages. Entries about real time — clock holds,
leases, the run's own lifecycle — are left out: a replay does not wait for anyone, so it has
none of the holds the original had, and it is much quicker. Two runs are the same when their
world logs are equal entry for entry.

**How an action is put back in the same place.** An agent's action originally arrived while the
clock held at some instant, after everything at that instant had settled. The replay applies each
action when its own world log has reached exactly the point the original's had when the action
arrived. If the two logs ever differ before that point, the action is never applied and the
difference is reported.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wardsim_content import RunManifest
from wardsim_kernel import BundleError, EntryKind, LogEntry, RunBundle
from wardsim_record import NoServerBackend

from .control import ControlFace, settings_from_manifest
from .gateway import GatewayFace
from .host import EngineHost
from .snapshots import START

WORLD_KINDS = frozenset(
    {
        EntryKind.TRUTH,
        EntryKind.RECORD,
        EntryKind.AGENT_REQUEST,
        EntryKind.TIMER,
        EntryKind.DISRUPTION,
        EntryKind.MESSAGE,
    }
)


def in_world_log(entry: LogEntry) -> bool:
    """Is this entry about the world, rather than about real time or the run's lifecycle?"""
    if entry.kind in WORLD_KINDS:
        # A read changes nothing and is reported whenever it happens to arrive.
        return not (entry.kind is EntryKind.AGENT_REQUEST and entry.payload.get("kind") == "read")
    if entry.kind is EntryKind.CONTROL:
        return entry.payload.get("action") == "timer_set" and entry.payload.get("status") == "ok"
    return False


def world_log(entries: list[LogEntry]) -> list[dict[str, Any]]:
    """The world log in comparable form: numbered by position, with real time left out."""
    kept = [e for e in entries if in_world_log(e)]
    position = {e.seq: i for i, e in enumerate(kept)}
    out = []
    for i, entry in enumerate(kept):
        # What only a live gateway knows — its trace and request ids — is not the world's.
        payload = {
            k: v for k, v in entry.payload.items() if k not in ("runId", "traceparent", "requestId")
        }
        out.append(
            {
                "position": i,
                "simTime": entry.sim_time,
                "kind": entry.kind.value,
                "visibility": entry.visibility.value,
                "actor": entry.actor,
                "cause": position.get(entry.cause) if entry.cause is not None else None,
                "payload": payload,
            }
        )
    return out


@dataclass(frozen=True)
class ReplayResult:
    identical: bool
    entries: int
    bundle: Path
    seconds: float
    #: Where the two world logs first differ, if they do.
    first_difference: int | None = None
    original: dict[str, Any] | None = None
    replayed: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "identical": self.identical,
            "entries": self.entries,
            "bundle": str(self.bundle),
            "seconds": round(self.seconds, 3),
            "firstDifference": self.first_difference,
            "original": self.original,
            "replayed": self.replayed,
        }


def replay(bundle_path: Path, content_dir: Path, runs_dir: Path) -> ReplayResult:
    """Run a bundle's run again without its agents. Refuses if it cannot be the same run."""
    original = RunBundle(bundle_path)
    provenance = original.provenance
    entries = list(original.log())  # a damaged line raises here, with the line number
    ended = [
        e
        for e in entries
        if e.kind is EntryKind.RUN and e.payload.get("event") in ("completed", "stopped")
    ]
    if not ended:
        raise BundleError(
            f"{bundle_path}: the log is truncated — it does not reach the end of the run — "
            "and cannot be replayed"
        )
    if "run" not in provenance.manifest:
        raise BundleError(f"{bundle_path}: the run was not made from a run manifest")
    manifest_data = {k: v for k, v in provenance.manifest.items() if k != "plugins"}
    manifest = RunManifest.model_validate(manifest_data)
    try:
        began_from = original.read_snapshot(START) if START in original.snapshots() else None
        settings = settings_from_manifest(
            content_dir, manifest, seed=provenance.seed, snapshot=began_from
        )
    except ValueError as exc:
        raise BundleError(f"the content this run was made from cannot be loaded: {exc}") from exc
    recorded = {(p.kind, p.id): p.hash for p in provenance.packages}
    present = {(p.kind, p.id): p.hash for p in settings.packages}
    if recorded != present:
        changed = sorted(
            f"{kind} '{name}'"
            for (kind, name) in recorded
            if present.get((kind, name)) != recorded[(kind, name)]
        )
        raise BundleError(
            "the content has changed since this run was made, so it cannot be replayed: "
            + ", ".join(changed)
        )

    # The actions to put back, each with the point in the world log at which it arrived.
    kept = [e for e in entries if in_world_log(e)]
    actions = [
        (i, e)
        for i, e in enumerate(kept)
        if e.kind is EntryKind.CONTROL
        or (e.kind is EntryKind.AGENT_REQUEST and e.payload.get("kind") == "write")
    ]

    host = EngineHost(runs_dir=runs_dir, record_backend=NoServerBackend())
    control = ControlFace(host, content_dir=content_dir)
    gateway = GatewayFace(host)
    count = [0]
    pending = list(actions)

    def counted(entry: LogEntry) -> None:
        if in_world_log(entry):
            count[0] += 1

    host.add_entry_listener(counted)

    def apply(entry: LogEntry) -> None:
        if entry.kind is EntryKind.CONTROL:
            body = dict(entry.payload.get("body") or {})
            control.handle(
                "timer_set",
                {**body, "caller": {"id": entry.actor, "role": entry.payload.get("role")}},
            )
        else:
            body = {
                "method": entry.payload.get("method"),
                "path": entry.payload.get("path"),
                "changes": entry.payload.get("changes", []),
            }
            gateway._apply(body, entry.actor)

    def pump(_sim_time: float = 0.0) -> bool:
        """After each instant settles: put back the action that arrived at this point, if any."""
        clock = host.clock
        if pending and pending[0][0] == count[0] and clock is not None:
            _, entry = pending.pop(0)
            clock.inject(lambda: apply(entry))
        return False

    started = time.monotonic()
    host.create_run(settings)
    assert host.clock is not None and host.bundle is not None
    replay_path = host.bundle.path
    host.clock.add_settle_hook(pump)
    # Actions that arrived before the run started (a timer set in advance) go back first.
    while pending and pending[0][0] == count[0] and pending[0][1].kind is EntryKind.CONTROL:
        apply(pending.pop(0)[1])
    pump()
    stop_at = ended[0].sim_time if ended[0].payload.get("event") == "stopped" else None
    if stop_at is not None:
        host.clock.set_horizon(stop_at)
    host.start()
    deadline = time.monotonic() + 3600
    while (
        host.state.value == "RUNNING" or host.bundle is not None
    ) and time.monotonic() < deadline:
        time.sleep(0.01)
    elapsed = time.monotonic() - started

    before = world_log(entries)
    after = world_log(list(RunBundle(replay_path).log()))
    for i, (x, y) in enumerate(zip(before, after, strict=False)):
        if x != y:
            return ReplayResult(False, i, replay_path, elapsed, i, x, y)
    if len(before) != len(after):
        i = min(len(before), len(after))
        return ReplayResult(
            False,
            i,
            replay_path,
            elapsed,
            i,
            before[i] if i < len(before) else None,
            after[i] if i < len(after) else None,
        )
    return ReplayResult(True, len(before), replay_path, elapsed)
