# SPDX-License-Identifier: Apache-2.0
"""H105: from scenario judgements, how much five seeds could tell two arms apart.

    uv run python docs/findings/part6/scripts/what_five_seeds_show.py <judgement.json>...

For each measure: the mean, the seeds' own values, and the half-width of a 95% interval (Student's
t, as the judge's). For a judgement of one set-up it is of the mean over the seeds: how well a week
on five seeds knows the hospital's own figure. For a pair it is of the paired differences, which is
what a trial faces: a difference smaller than this would not be shown. Arithmetic about the
hospital: it says nothing of who wins.
"""

from __future__ import annotations

import json
import math
import statistics as st
import sys

T95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262}


def half_width(values: list[float]) -> float | None:
    if len(values) not in T95:
        return None
    return T95[len(values)] * st.stdev(values) / math.sqrt(len(values))


def main() -> None:
    for path in sys.argv[1:]:
        with open(path) as file:
            judgement = json.load(file)
        print(f"\n**{judgement['scenario']}**, {path}\n")
        print("| Measure | Mean | By seed | Half-width | As a share of the mean |")
        print("|---|---|---|---|---|")
        for measure in (*judgement["measures"], *judgement.get("shared", ())):
            by_seed = [v for v in measure["bySeed"].values() if v is not None]
            paired = [v for v in (measure.get("pairedDifferences") or {}).values() if v is not None]
            if not by_seed:
                continue
            mean = measure.get("baselineMean") if paired else st.fmean(by_seed)
            wide = half_width(paired or by_seed)
            share = f"{wide / abs(mean):.0%}" if wide is not None and mean else ""
            shown = ", ".join(f"{v:.3g}" for v in (paired or by_seed))
            width = "" if wide is None else f"{wide:.3g}"
            print(f"| {measure['name']} | {mean or 0:.3g} | {shown} | {width} | {share} |")


if __name__ == "__main__":
    main()
