# SPDX-License-Identifier: Apache-2.0
"""H129, checks 2 and 6: the hospital's own urgent reviews and calls, with a review asked for every
patient at night and without, and what an asked review leaves behind.

    uv run python docs/findings/part6/scripts/results_flood.py <index.json>...

The hospital's own review is one whose request came from nobody outside. A review not
begun by the end of the run is counted as waiting until then.
"""

from __future__ import annotations

import json
import statistics as st
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

HOUR = 3600.0
WANTED = (
    '"entityKind":"step"',
    '"entityKind":"request"',
    '"entityKind":"case"',
    '"event":"review_asked"',
    '"event":"call_made"',
)


def read(bundle: str) -> dict[str, Any]:
    root = Path(bundle)
    identity = json.loads((root / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    asked: dict[str, list[float]] = defaultdict(list)
    steps: dict[str, dict[str, Any]] = {}
    outside: dict[str, bool] = {}
    request_of: dict[str, str] = {}
    calls = 0
    with (root / "log.ndjson").open() as lines:
        for line in lines:
            if not any(w in line for w in WANTED):
                continue
            entry = json.loads(line)
            p = entry["payload"]
            if p.get("event") == "review_asked":
                asked[p["subject"]].append(entry["simTime"])
            elif p.get("event") == "call_made":
                calls += 1
            elif p.get("entityKind") == "step" and (after := p.get("after")):
                if after["name"] == "review" and after.get("ready_since") is not None:
                    steps[after["id"]] = after
            elif p.get("entityKind") == "request" and (after := p.get("after")):
                outside[after["id"]] = after.get("origin") is not None
            elif p.get("entityKind") == "case" and (after := p.get("after")):
                if after.get("request"):
                    request_of[after["id"]] = after["request"]
    out: dict[str, Any] = {"calls": calls, "own_asked": sum(len(v) for v in asked.values())}
    kinds: dict[str, list[float]] = {"own day": [], "own night": [], "from outside": []}
    begun: dict[str, int] = defaultdict(int)
    for step in steps.values():
        ready = step["ready_since"]
        if not lo <= ready < hi:
            continue
        own = not outside.get(request_of.get(step["case"], ""), False)
        hour = ready / HOUR % 24
        kind = "from outside"
        if own:
            kind = "own night" if hour >= 19 or hour < 7 else "own day"
        started = step.get("started")
        if started is None and step["status"] == "cancelled":
            continue
        begun[kind] += started is not None
        kinds[kind].append(((started if started is not None else hi) - ready) / HOUR)
    out["waits"], out["begun"] = kinds, dict(begun)
    return out


def main() -> None:
    for index in sys.argv[1:]:
        bundles = [r["bundle"] for r in json.loads(Path(index).read_text())["runs"]]
        with ProcessPoolExecutor(5) as pool:
            seeds = list(pool.map(read, bundles))
        print(f"## {Path(index).name}: {len(seeds)} seeds")
        print("own asked", [s["own_asked"] for s in seeds], "calls", [s["calls"] for s in seeds])
        for kind in ("own day", "own night", "from outside"):
            all_ = sorted(w for s in seeds for w in s["waits"][kind])
            if not all_:
                continue
            medians = [round(st.median(s["waits"][kind]), 2) for s in seeds if s["waits"][kind]]
            print(
                f"{kind}: n {len(all_)}, begun {sum(s['begun'].get(kind, 0) for s in seeds)}, "
                f"median {st.median(all_):.2f} h, p90 {all_[int(0.9 * len(all_))]:.1f}, "
                f"max {all_[-1]:.1f}; by seed {medians}"
            )


if __name__ == "__main__":
    main()
