# SPDX-License-Identifier: Apache-2.0
"""H127: from scenario judgements of pairs run for one day, which measures a trial of one day over
two seeds could show at all.

    uv run python docs/findings/part6/scripts/what_one_day_shows.py <pair judgement.json>...

For each measure: how much a day holds (the baseline's mean over the seeds, and the spread between
seeds); how far the paired differences spread, pooled over the pairs given; and from that the
smallest difference two seeds could show as a rule: the half-width of the judge's 95% interval over
two, at that spread. Arithmetic about the hospital: it says nothing of who wins.
"""

from __future__ import annotations

import json
import math
import statistics as st
import sys
from collections import defaultdict

T95_TWO_SEEDS = 12.706


def main() -> None:
    base: dict[str, list[float]] = {}
    squares: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for path in sys.argv[1:]:
        with open(path) as file:
            judgement = json.load(file)
        for m in (*judgement["measures"], *judgement.get("shared", ())):
            paired = {k: v for k, v in (m.get("pairedDifferences") or {}).items() if v is not None}
            before = [v for v in (m.get("baselineBySeed") or {}).values() if v is not None]
            if len(before) < 2 or len(paired) < 2:
                continue
            base[m["name"]] = before
            found = list(paired.values())
            squares[m["name"]].append((len(found) - 1, st.variance(found)))
    print("| Measure | A day | Between seeds (SD) | Pairs differ by (SD) | Two seeds could show |")
    print("|---|---|---|---|---|")
    for name, values in base.items():
        free = sum(n for n, _ in squares[name])
        spread = math.sqrt(sum(n * v for n, v in squares[name]) / free)
        mean = st.fmean(values)
        least = T95_TWO_SEEDS * spread / math.sqrt(2)
        share = f" ({least / abs(mean):.0%} of a day's)" if mean else ""
        shown = f"{least:.3g}{share}" if spread else "no pair differed"
        print(f"| {name} | {mean:.3g} | {st.stdev(values):.3g} | {spread:.3g} | {shown} |")


if __name__ == "__main__":
    main()
