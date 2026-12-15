# SPDX-License-Identifier: Apache-2.0
"""H62: how long a hospital needs from empty before its occupancy is steady.

    uv run python docs/full-hospital/findings/scripts/h62_warmup.py <place-kind> <bundle>...

For each bundle (run from empty), the time-weighted share of places of the given kind that are
held, day by day. Printed as JSON: one row per day, a column per seed, and the mean.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DAY = 86400.0


def daily_occupancy(bundle: Path, kind: str) -> list[float]:
    held: dict[str, bool] = {}
    places: set[str] = set()
    area: list[float] = []
    last = 0.0

    def advance(to: float) -> None:
        nonlocal last
        while last < to:
            day = int(last // DAY)
            end = min(to, (day + 1) * DAY)
            while len(area) <= day:
                area.append(0.0)
            area[day] += (end - last) * sum(held.values())
            last = end

    for name in ("opening.ndjson", "log.ndjson"):
        path = bundle / name
        if not path.exists():
            continue
        with path.open() as fh:
            for line in fh:
                entry = json.loads(line)
                payload = entry["payload"]
                if entry["kind"] != "truth" or payload.get("entityKind") != "place":
                    continue
                after = payload.get("after") or {}
                if after.get("place_kind") != kind and payload.get("change") != "delete":
                    continue
                advance(float(entry["simTime"]))
                pid = str(payload["entityId"])
                if payload.get("change") == "delete":
                    held.pop(pid, None)
                    continue
                places.add(pid)
                held[pid] = after.get("status") not in ("free", None)
    days = len(area)
    return [round(area[d] / (DAY * max(1, len(places))), 4) for d in range(days)]


def main() -> int:
    kind = sys.argv[1]
    columns = {str(b): daily_occupancy(Path(b), kind) for b in sys.argv[2:]}
    days = min(len(c) for c in columns.values())
    rows = []
    for day in range(days):
        values = [c[day] for c in columns.values()]
        rows.append({"day": day + 1, "bySeed": values, "mean": round(sum(values) / len(values), 4)})
    print(json.dumps({"placeKind": kind, "days": rows}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
