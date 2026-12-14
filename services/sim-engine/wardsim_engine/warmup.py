# SPDX-License-Identifier: Apache-2.0
"""The warm-up run: from empty, with no agents, for the length its manifest states.

It is an ordinary run made from an ordinary run manifest. The only thing special about it is that
a snapshot is taken when it ends. How long it runs is stated, never decided by looking at how
full the hospital has become.
"""

from __future__ import annotations

import time
from datetime import timedelta
from pathlib import Path
from typing import Any

from wardsim_content.offsets import parse_duration
from wardsim_contracts.run_state import RunState

from wardsim_content import RunManifest
from wardsim_kernel import ClockSettings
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
    return host.last_snapshot, bundle_path


def warm_up_for(content_dir: Path, manifest: RunManifest, seed: int) -> dict[str, Any]:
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
    snapshot, _ = run_warm_up(settings_from_manifest(content_dir, before, seed=seed))
    return snapshot
