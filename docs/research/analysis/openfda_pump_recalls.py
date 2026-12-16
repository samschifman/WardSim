# SPDX-License-Identifier: Apache-2.0
"""Count FDA infusion-pump recall events (product code FRN) by year initiated.

Input: JSON lines from ``https://api.fda.gov/device/recall.json?search=product_code:FRN``
(fetched 2026-12-07). A recall event (``res_event_number``) can cover several products. The
openFDA recall record does not carry the recall class (I/II/III), so all classes are counted.

Writes two tables under ``F6/`` beneath the output directory.
"""

from __future__ import annotations

import collections
import csv
import json
import statistics

from _common import output_dir, parser


def main() -> None:
    args = parser(__doc__ or "", "path to frn.jsonl").parse_args()
    out = output_dir(args.out) / "F6"
    out.mkdir(parents=True, exist_ok=True)

    with open(args.input) as fh:
        recs = [json.loads(line) for line in fh]
    ev: dict[str, tuple[str, str]] = {}
    for r in recs:
        k = r.get("res_event_number")
        y = (r.get("event_date_initiated") or "")[:4]
        if k and y:
            ev.setdefault(k, (y, r.get("root_cause_description", "")))
    by = collections.Counter(y for y, _ in ev.values())
    prod = collections.Counter((r.get("event_date_initiated") or "")[:4] for r in recs)

    with open(out / "infusion_pump_recalls_by_year.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "recall_events", "product_recalls"])
        for year in range(2012, 2026):
            w.writerow([year, by.get(str(year), 0), prod.get(str(year), 0)])
    yrs = [by.get(str(year), 0) for year in range(2015, 2025)]
    print(
        "events 2015-2024 per year:",
        yrs,
        "mean",
        statistics.mean(yrs),
        "median",
        statistics.median(yrs),
        "min",
        min(yrs),
        "max",
        max(yrs),
    )

    rc = collections.Counter(c for y, c in ev.values() if "2015" <= y <= "2024")
    with open(out / "infusion_pump_recall_root_causes_2015_2024.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["root_cause", "events"])
        for cause, count in rc.most_common():
            w.writerow([cause, count])
    print(rc.most_common(8))
    print("total records", len(recs), "events", len(ev))


if __name__ == "__main__":
    main()
