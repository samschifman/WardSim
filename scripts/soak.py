# SPDX-License-Identifier: Apache-2.0
"""A long-run soak: simulated weeks of the reference hospital with a scripted client attached.

    uv run python scripts/soak.py [--manifest hospital-four-weeks-disrupted] [--days N] [--out DIR]

The run lasts as long as its manifest says; ``--days`` can only cut it short.

It runs in one process with the record kept in memory, so it measures the engine: wall-clock
time, the size of the run bundle, the size of the log and of the truth, and the process's peak
memory. It does not measure a FHIR server's database; for that, run the stack and point
``FHIR_BASE_URL`` at it. The numbers are printed as JSON. Nothing judges them.
"""

from __future__ import annotations

import argparse
import json
import platform
import resource
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_engine.scripted_client import ScriptedClient

from wardsim_record import MemoryBackend

OPERATOR = {"id": "soak", "role": "operator"}


def waiting_for_a_bay(encounter: dict[str, Any]) -> bool:
    places = [str(e["location"]["reference"]) for e in encounter.get("location", [])]
    return encounter.get("status") == "triaged" and not any("treatment-bay" in p for p in places)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=float, default=None, help="Stop early, after this long")
    parser.add_argument("--manifest", default="hospital-four-weeks-disrupted")
    parser.add_argument("--content-dir", type=Path, default=Path("content"))
    parser.add_argument("--every-minutes", type=float, default=30.0)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    out = args.out or Path(tempfile.mkdtemp(prefix="wardsim-soak-"))
    host = EngineHost(runs_dir=out / "runs", record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=args.content_dir)
    made = control.handle(
        "run_create", {"caller": OPERATOR, "manifest": args.manifest, "seed": args.seed}
    )
    if made["status"] != "ok":
        print(json.dumps(made, indent=2))
        return 1
    assert host.clock is not None and host.bundle is not None and host.kernel is not None
    if args.days is not None:
        host.clock.set_horizon(args.days * 86400.0)  # the earlier of this and the manifest's end
    bundle = host.bundle.path
    client = ScriptedClient(
        host,
        control,
        role="emergency-nurse",
        place_kind="treatment-bay",
        is_waiting=waiting_for_a_bay,
        every_seconds=args.every_minutes * 60.0,
    )
    client.start()
    began = time.monotonic()
    control.handle("start", {"caller": OPERATOR})
    by_day: list[dict[str, Any]] = []  # whether memory and the truth stay flat (H44)
    while host.state.value != "COMPLETED" or host.bundle is not None:
        time.sleep(0.2)
        kernel_now = host.kernel
        if kernel_now is not None and kernel_now.clock.now >= 86400.0 * (len(by_day) + 1):
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            by_day.append(
                {
                    "day": len(by_day) + 1,
                    "truthEntities": len(kernel_now.truth),
                    "peakMemoryMb": round(
                        rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024
                    ),
                }
            )
    wall = time.monotonic() - began
    client.stop()

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_mb = peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024
    files = {p.name: p.stat().st_size for p in sorted(bundle.iterdir()) if p.is_file()}
    kernel = host.kernel
    tally = client.tally
    report = {
        "manifest": args.manifest,
        "simulatedDays": round(kernel.clock.now / 86400.0, 2),
        "seed": args.seed,
        "machine": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}",
        "wallSeconds": round(wall, 1),
        "simulatedDaysPerWallMinute": round(kernel.clock.now / 86400.0 / (wall / 60.0), 1),
        "peakMemoryMb": round(peak_mb),
        "logEntries": kernel.recorder.last_seq,
        "truthEntities": len(kernel.truth),
        "recordResources": len(host.record) if host.record is not None else 0,
        "bundleBytes": sum(files.values()),
        "bundleFiles": files,
        "client": {
            "wakes": tally.wakes,
            "reads": tally.reads,
            "questions": tally.questions,
            "replies": tally.replies,
            "placementsTried": tally.placements_tried,
            "placementsMade": tally.placements_made,
            "eventsSeen": tally.events_seen,
            "failures": len(tally.failures),
        },
        "bundle": str(bundle),
        "byDay": by_day,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
