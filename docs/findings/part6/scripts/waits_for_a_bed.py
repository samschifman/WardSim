# SPDX-License-Identifier: Apache-2.0
"""H99 checks 2 and 3: who waits long for a bed, for a ward or for intensive care, and how full
intensive care is.

    uv run python docs/findings/part6/scripts/waits_for_a_bed.py <index.json>... [--json out]

A wait is a step of the emergency visit (or of a theatre's recovery): ready until finished, or
until the measured period ends. The names are the reference hospital's.
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

HOUR, DAY = 3600.0, 86400.0
WAITS = {"await-bed": "ward", "await-critical-care-bed": "intensive care"}
UNIT, ROLE = "icu-1", "critical-care-nurse"


def read(bundle: str) -> dict[str, Any]:
    identity = json.loads((Path(bundle) / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    steps: dict[str, tuple[str, float, float | None]] = {}
    full: list[int] = []
    patients, nxt = 0, lo
    for name in ("opening.ndjson", "log.ndjson"):
        with (Path(bundle) / name).open() as lines:
            for line in lines:
                if '"entityKind":"step"' not in line and '"entityKind":"staffing"' not in line:
                    continue
                entry = json.loads(line)
                while name == "log.ndjson" and entry["simTime"] > nxt and nxt <= hi:
                    full.append(patients)
                    nxt += HOUR
                after = entry["payload"].get("after") or {}
                if after.get("role") == ROLE:
                    patients = after["patients"]
                elif after.get("name") in WAITS and after.get("ready_since") is not None:
                    steps[entry["payload"]["entityId"]] = (
                        WAITS[after["name"]],
                        after["ready_since"],
                        after.get("finished"),
                    )
    out: dict[str, Any] = {"seed": identity["seed"], "intensive care, patients": st.fmean(full)}
    for kind in WAITS.values():
        waits = [
            ((hi if end is None else end) - ready) / HOUR
            for k, ready, end in steps.values()
            if k == kind and ready >= lo
        ]
        out[kind] = {
            "n": len(waits),
            "median h": round(st.median(waits), 2) if waits else None,
            "over 4 h": sum(w > 4 for w in waits),
        }
    return out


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
            print(r)


if __name__ == "__main__":
    main()
