# SPDX-License-Identifier: Apache-2.0
"""How often an expected day of leaving was right on the day, counted from both ends (0.13.1;
findings/part6/beds-0.13.1.md).

    uv run python docs/findings/part6/scripts/how_right_the_dates_are.py <run-set index>...

Of the patients who left the hospital from a ward on a day, after that morning's dates were
written: how many had a date, and had that day's. Of the patients that morning's dates said would
go that day: how many did, by midnight. Whole days of the measured period only."""

from __future__ import annotations

import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from wardsim_judge.bundles import open_bundle

DAY = 86400.0


def one(path: str) -> Counter[str]:
    bundle = open_bundle(Path(path))
    said: dict[int, dict[str, int]] = {}
    wrote_at: dict[int, float] = {}
    gone: dict[str, float] = {}
    on_ward: dict[str, str] = {}
    for entry in bundle.log():
        p, t = entry.get("payload"), float(entry.get("simTime", 0.0))
        if not isinstance(p, dict):
            continue
        day = int(t // DAY)
        if p.get("event") == "expected_to_leave":
            said.setdefault(day, {})[str(p["subject"])] = round(float(p["days"]))
            wrote_at.setdefault(day, t)
        elif p.get("entityKind") == "patient" and (after := p.get("after")):
            who = str(after["id"])
            if after.get("departed") is not None and who not in gone:
                gone[who] = float(after["departed"])
                on_ward[who] = str((p.get("before") or {}).get("unit") or "")
    n: Counter[str] = Counter()
    for day, dates in said.items():
        left = {
            w
            for w, t in gone.items()
            if int(t // DAY) == day and t >= wrote_at[day] and "-ward-" in on_ward[w]
        }
        n["left"] += len(left)
        n["left, with a date"] += len(left & set(dates))
        n["left, with that day's"] += sum(dates.get(w) == 0 for w in left)
        today = {w for w, ahead in dates.items() if ahead == 0}
        n["said today"] += len(today)
        n["said today, and left"] += len(
            today & {w for w, t in gone.items() if int(t // DAY) == day}
        )
    return n


def main() -> None:
    for index in sys.argv[1:]:
        runs = json.loads(Path(index).read_text())["runs"]
        with ProcessPoolExecutor() as pool:
            found = list(pool.map(one, [r["bundle"] for r in runs]))
        for run, n in [
            *zip([r["seed"] for r in runs], found, strict=True),
            ("all", sum(found, Counter())),
        ]:
            a = n["left, with that day's"]
            print(
                f"{Path(index).name:18} seed {run}: {dict(n)} |"
                f" of who left {a / max(1, n['left']):.0%},"
                f" of who left with a date {a / max(1, n['left, with a date']):.0%},"
                f" of those said today {n['said today, and left'] / max(1, n['said today']):.0%}"
            )


if __name__ == "__main__":
    main()
