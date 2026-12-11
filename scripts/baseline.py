# SPDX-License-Identifier: Apache-2.0
"""The first unit's baseline: two weeks of the emergency department, and a check against it.

    uv run python scripts/baseline.py            # run, and compare with the committed baseline
    uv run python scripts/baseline.py --write    # run, and replace the committed baseline

Part 2 of the plan (§0) holds every modelling phase to this: the emergency department's measures
stay within the tolerances below of the baseline H27 recorded, or the phase names the change it
made on purpose. The runs are in-process, with the record in memory and a fixed seed, so a run
is the same every time unless the engine or the content changed.

Nothing here judges a measure. The tolerance says how far a number may move before a phase must
explain it, not whether the number is good.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost

from wardsim_record import MemoryBackend

OPERATOR = {"id": "baseline", "role": "operator"}
MANIFESTS = ("ed-two-weeks", "ed-two-weeks-human-limits")
SEED = 27
BASELINE = Path("docs/full-hospital/findings/H27-baseline.json")
#: The units the baseline holds to its figures: the first unit, the emergency department.
WATCHED = ("ed-1",)

#: How far each kind of number may move, relative to the baseline, before a phase must explain
#: it. Counts move least; tails of distributions most. Extremes are recorded and not held.
TOLERANCE = {"count": 0.03, "n": 0.03, "mean": 0.05, "median": 0.05, "p90": 0.08}
#: Below this a number is too small for a relative tolerance to mean anything; it is held to
#: the absolute difference instead (in its own unit: a count, or seconds).
FLOOR = {"count": 5.0, "n": 5.0, "mean": 60.0, "median": 60.0, "p90": 120.0}
NOT_HELD = {"min", "max"}


def run(manifest: str, content: Path) -> dict[str, Any]:
    out = Path(tempfile.mkdtemp(prefix="wardsim-baseline-"))
    host = EngineHost(runs_dir=out / "runs", record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=content)
    made = control.handle("run_create", {"caller": OPERATOR, "manifest": manifest, "seed": SEED})
    if made["status"] != "ok":
        raise SystemExit(json.dumps(made, indent=2))
    control.handle("start", {"caller": OPERATOR})
    while host.state.value != "COMPLETED" or host.bundle is not None:
        time.sleep(0.1)
    return host.measures()


def leaves(tree: Any, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], float]:
    """Every number in a measures tree, by its path."""
    found: dict[tuple[str, ...], float] = {}
    if isinstance(tree, dict):
        for key, value in tree.items():
            found.update(leaves(value, (*path, str(key))))
    elif isinstance(tree, int | float) and not isinstance(tree, bool):
        found[path] = float(tree)
    return found


def compare(base: dict[str, Any], now: dict[str, Any]) -> list[str]:
    """What moved further than its tolerance. Empty if nothing did."""
    moved = []
    old, new = leaves(base), leaves(now)
    for path in sorted(set(old) | set(new)):
        if path[0] not in WATCHED:
            continue  # the baseline watches the first unit; other units are measured in their phase
        name = path[-1]
        if name in NOT_HELD or name not in TOLERANCE:
            continue
        if path not in old:
            continue  # a unit or a measure the baseline did not have: nothing to hold it to
        if path not in new:
            moved.append(
                f"{'/'.join(path)}: only in {'the baseline' if path in old else 'this run'}"
            )
            continue
        a, b = old[path], new[path]
        allowed = max(TOLERANCE[name] * abs(a), FLOOR[name])
        if abs(b - a) > allowed:
            moved.append(f"{'/'.join(path)}: {a:.1f} -> {b:.1f} (allowed {allowed:.1f})")
    return moved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="Replace the committed baseline")
    parser.add_argument("--content-dir", type=Path, default=Path("content"))
    args = parser.parse_args()

    measures = {name: run(name, args.content_dir) for name in MANIFESTS}
    if args.write:
        BASELINE.write_text(
            json.dumps(
                {"seed": SEED, "tolerance": TOLERANCE, "floor": FLOOR, "measures": measures},
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
        print(f"wrote {BASELINE}")
        return 0
    base = json.loads(BASELINE.read_text())["measures"]
    report = {name: compare(base[name], measures[name]) for name in MANIFESTS}
    print(json.dumps(report, indent=2))
    return 0 if not any(report.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
