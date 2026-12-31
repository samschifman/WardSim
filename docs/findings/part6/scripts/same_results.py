# SPDX-License-Identifier: Apache-2.0
"""H132: whether a blood test reads the same in two arms of one seed.

    uv run python docs/findings/part6/scripts/same_results.py <baseline index> <test index>

A test is named by its patient, its occasion and which it is of that occasion. Its value may differ
only by what the patient's own state had become when the blood was taken.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

Key = tuple[str, str, int]


def read(bundle: str) -> dict[Key, dict[str, Any]]:
    found: dict[Key, dict[str, Any]] = {}
    with (Path(bundle) / "log.ndjson").open() as lines:
        for line in lines:
            if '"entityKind":"result"' not in line:
                continue
            after = json.loads(line)["payload"].get("after")
            if after and after.get("values"):
                found[after["subject"], after["occasion"], after["which"]] = after
    return found


def main() -> None:
    base, test = (json.loads(Path(p).read_text())["runs"] for p in sys.argv[1:3])
    bundles = {r["seed"]: r["bundle"] for r in base}
    print("seed | occasion | in both | the same, to the digit | most apart (hours, values)")
    for run in test:
        one, other = read(bundles[run["seed"]]), read(run["bundle"])
        for occasion in ("admission", "daily", "after-review", "recheck"):
            keys = [k for k in one.keys() & other.keys() if k[1] == occasion]
            same = [k for k in keys if one[k]["values"] == other[k]["values"]]
            apart = [
                (abs(one[k]["taken"] - other[k]["taken"]) / 3600.0, k[0])
                for k in keys
                if k not in set(same)
            ]
            only = len([k for k in one.keys() ^ other.keys() if k[1] == occasion])
            print(
                f"{run['seed']} | {occasion} | {len(keys)} (in one only: {only}) | {len(same)} | "
                f"{max(apart) if apart else '-'}"
            )


if __name__ == "__main__":
    main()
