# SPDX-License-Identifier: Apache-2.0
"""H118 check 2: where the wards' bed-days come from: who comes to a ward a day, by the way they
came, and how long they stay (of those who left in the week).

    uv run python docs/findings/part6/scripts/beds_flow.py <bundle>...
"""

from __future__ import annotations

import json
import statistics as st
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

DAY = 86400.0


def read(bundle: str) -> dict[str, float]:
    identity = json.loads((Path(bundle) / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    began: dict[str, float] = {}
    came: Counter[str] = Counter()
    stays: dict[str, list[float]] = defaultdict(list)
    for name in ("opening.ndjson", "log.ndjson"):
        for line in (Path(bundle) / name).open():
            if '"entityKind":"case"' not in line or '"inpatient-stay"' not in line:
                continue
            e = json.loads(line)
            a, t = e["payload"].get("after"), float(e.get("simTime", 0.0))
            if not a or a.get("service") != "inpatient-stay":
                continue
            way = str(a["subject"]).split("/")[1]
            if a["id"] not in began:
                began[a["id"]] = float(a.get("started") or t)
                came[way] += lo < began[a["id"]] <= hi
            if a["status"] == "done" and a["id"] in began and lo < t <= hi:
                stays[way].append((t - began.pop(a["id"])) / DAY)
                began[a["id"]] = t
    out = {f"came a day: {w}": n / 7 for w, n in came.items()}
    out |= {f"days' stay, mean: {w}": st.mean(v) for w, v in stays.items()}
    every = [x for v in stays.values() for x in v]
    out |= {"came a day: all": sum(came.values()) / 7, "days' stay, mean: all": st.mean(every),
            "days' stay, median: all": st.median(every)}  # fmt: skip
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(read, sys.argv[1:]))
    for name in sorted({k for r in rows for k in r}):
        found = [r.get(name, 0.0) for r in rows]
        print(f"| {name} | {st.mean(found):.2f} ({', '.join(f'{x:.2f}' for x in found)}) |")
