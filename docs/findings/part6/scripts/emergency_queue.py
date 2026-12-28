# SPDX-License-Identifier: Apache-2.0
"""H99 check 2: is the emergency department level too? Patients there at each midnight.

    uv run python docs/findings/part6/scripts/emergency_queue.py <index.json>... [--json out]

For each bundle, at the start of the measured period and each midnight after: patients in the
emergency department (an emergency-care case in hand), those of them with no room yet, and those
treated and waiting for a ward bed. The names are the reference hospital's.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

DAY = 86400.0
SERVICE, ROOMING, BED = "emergency-care", "rooming", "inpatient-bed-placement"
OVER = {"done", "cancelled"}


def read(bundle: str) -> dict[str, Any]:
    identity = json.loads((Path(bundle) / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    held: dict[str, set[str]] = {"here": set(), "no room": set(), "for a bed": set()}
    rows: dict[str, list[int]] = {k: [] for k in held}
    nxt = lo

    def sample() -> None:
        for k, ids in held.items():
            rows[k].append(len(ids))

    for name in ("opening.ndjson", "log.ndjson"):
        with (Path(bundle) / name).open() as lines:
            for line in lines:
                if name == "log.ndjson":
                    if '"kind":"truth"' not in line:
                        continue
                if '"entityKind":"' not in line:
                    continue
                entry = json.loads(line)
                if name == "log.ndjson":
                    while entry["simTime"] > nxt and nxt <= hi:
                        sample()
                        nxt += DAY
                p = entry["payload"]
                kind, after = p["entityKind"], p.get("after") or {}
                eid, over = p["entityId"], after.get("status") in OVER or not p.get("after")
                if kind == "case" and (after.get("service") == SERVICE or eid in held["here"]):
                    into = "here"
                elif kind == "step" and (after.get("name") == ROOMING or eid in held["no room"]):
                    into, over = "no room", over or after.get("status") != "ready"
                elif kind == "request" and (
                    after.get("service") == BED or eid in held["for a bed"]
                ):
                    into = "for a bed"
                else:
                    continue
                (held[into].discard if over else held[into].add)(eid)
    while nxt <= hi:
        sample()
        nxt += DAY
    return {"seed": identity["seed"], "bundle": bundle, **rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("index", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    jobs = [
        (i.name.split(".")[0], str(r["bundle"]))
        for i in args.index
        for r in json.loads(i.read_text())["runs"]
        if r.get("bundle")
    ]
    out: dict[str, list[dict[str, Any]]] = {}
    with ProcessPoolExecutor(6) as pool:
        for (name, _), found in zip(jobs, pool.map(read, [b for _, b in jobs]), strict=True):
            out.setdefault(name, []).append(found)
    if args.json:
        args.json.write_text(json.dumps(out, indent=1) + "\n")
    for name, runs in out.items():
        print(f"\n== {name}")
        for r in runs:
            print(f"seed {r['seed']}: in it {r['here']}; no room yet {r['no room']}")


if __name__ == "__main__":
    main()
