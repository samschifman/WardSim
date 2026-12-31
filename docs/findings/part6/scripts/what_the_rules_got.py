# SPDX-License-Identifier: Apache-2.0
"""H139: judgements of several rules against one baseline, side by side.

    uv run python docs/findings/part6/scripts/what_the_rules_got.py <pair judgement.json>...

One row a measure: the baseline's mean, then each rule's paired difference with its 95% half-width,
in bold where the judge's interval shows one. ``-`` is a measure missing on either side.
"""

from __future__ import annotations

import json
import sys
from typing import Any


def cell(measure: dict[str, Any]) -> str:
    difference, interval = measure.get("difference"), measure.get("interval") or {}
    if difference is None:
        mean = measure.get("mean")
        return "-" if mean is None else f"(is {mean:.3g})"
    if interval.get("low") is None:
        return f"{difference:+.3g}"
    text = f"{difference:+.3g} (±{(interval['high'] - interval['low']) / 2:.2g})"
    return f"**{text}**" if measure.get("shown") else text


def main() -> None:
    judged = [json.loads(open(p).read()) for p in sys.argv[1:]]
    tables = [
        {m["name"]: m for m in (*j["measures"], *(j.get("shared") or ()))} for j in judged
    ]  # fmt: skip
    for name, first in tables[0].items():
        base = first.get("baselineMean")
        row = [cell(t[name]) for t in tables]
        print(
            f"| `{name}`, {first['unit']} | {'-' if base is None else f'{base:.3g}'} | "
            + " | ".join(row)
            + " |"
        )


if __name__ == "__main__":
    main()
