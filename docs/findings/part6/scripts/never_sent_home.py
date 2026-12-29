# SPDX-License-Identifier: Apache-2.0
"""H110: ward patients whose discharge is ready to be done and is not, as a run ends.

    uv run python docs/findings/part6/scripts/never_sent_home.py <index.json>...

By seed: patients on the wards, how many of them have a discharge nobody has begun for a day or
more, and the longest, in days. See ``CHANGES_NEEDED.md`` 37.9. The step's name is the reference
hospital's.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

DAY = 86400.0


def read(bundle: str) -> tuple[int, int, float]:
    end = json.loads((Path(bundle) / "identity.json").read_text())["measuredTo"]
    patients: dict[str, dict[str, Any]] = {}
    waiting: dict[str, dict[str, Any]] = {}
    for name in ("opening.ndjson", "log.ndjson"):
        with (Path(bundle) / name).open() as log:
            for line in log:
                patient = '"entityKind":"patient"' in line
                if not patient and not ('"entityKind":"step"' in line and '/discharge"' in line):
                    continue
                after = json.loads(line)["payload"].get("after")
                if after:
                    (patients if patient else waiting)[after["id"]] = after
    there = {
        p["id"]
        for p in patients.values()
        if p["status"] == "in_care" and "-ward-" in (p.get("unit") or "")
    }
    days = [
        (end - s["ready_since"]) / DAY
        for s in waiting.values()
        if s["status"] == "ready" and s["case"].split("/", 1)[1].rsplit("/", 1)[0] in there
    ]
    late = [d for d in days if d >= 1]
    return len(there), len(late), max(late, default=0.0)


def main() -> None:
    print("| Set-up | Seed | On the wards | Ready a day or more, not begun | Longest, days |")
    print("|---|---|---|---|---|")
    for path in sys.argv[1:]:
        index = json.loads(Path(path).read_text())
        with ProcessPoolExecutor(5) as pool:
            rows = pool.map(read, [r["bundle"] for r in index["runs"]])
            for run, (there, late, longest) in zip(index["runs"], rows, strict=True):
                name = index["runSet"]["name"]
                print(f"| {name} | {run['seed']} | {there} | {late} | {longest:.1f} |")


if __name__ == "__main__":
    main()
