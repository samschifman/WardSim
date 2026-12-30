# SPDX-License-Identifier: Apache-2.0
"""H127: what a fixed rule asked of the hospital, and what became of each ask, from the runs' logs.

uv run python docs/findings/part6/scripts/what_the_rules_asked.py <run-set index>...
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def main() -> None:
    print("| Set | Seed | Done | Refused, and why |")
    print("|---|---|---|---|")
    for path in sys.argv[1:]:
        index = Path(path)
        for run in json.loads(index.read_text())["runs"]:
            bundle = Path(run["bundle"])
            log = (bundle if bundle.is_absolute() else index.parent / bundle) / "log.ndjson"
            done: Counter[str] = Counter()
            refused: Counter[str] = Counter()
            with log.open() as lines:
                for line in lines:
                    if '"placing_' not in line:
                        continue
                    found = json.loads(line)["payload"]
                    if found.get("event") == "placing_done":
                        done[found["act"]] += 1
                    elif found.get("event") == "placing_refused":
                        refused[f"{found['act']}: {found['why']}"] += 1
            print(
                f"| {index.name.split('.')[0]} | {run['seed']} | {dict(done)} | {dict(refused)} |"
            )


if __name__ == "__main__":
    main()
