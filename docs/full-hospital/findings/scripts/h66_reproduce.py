# SPDX-License-Identifier: Apache-2.0
"""H66: the judge's measure library against the outputs pinned in H61.

    uv run python docs/full-hospital/findings/scripts/h66_reproduce.py

Reads the pinned bundles under ``working/pinned/`` and compares, line by line, the judge's
measures with ``findings/pinned/h44-soak_report.md`` (as ``scripts/soak_report.py`` rounded
them) and with the event counts of ``findings/pinned/m12-seed-<n>.json``. Prints a Markdown table
and exits non-zero if anything differs.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from wardsim_contracts.standard import MeasureSpec

from wardsim_judge.bundles import open_bundle
from wardsim_judge.measures import (
    Binding,
    Definitions,
    MeasureDefinition,
    load_definitions,
    measure_entries,
)

ROOT = Path(__file__).resolve().parents[4]
PINNED = ROOT / "docs" / "full-hospital" / "findings" / "pinned"
DAY = 86400.0

#: soak_report line -> (judge measure, how soak_report wrote it)
SOAK = {
    "ED arrivals a day": ("ed-arrivals-per-day", "{:.1f}"),
    "ED arrival to first seen, median": ("ed-arrival-to-first-seen-median", "{:.0f} min"),
    "ED length of stay, sent home, median": ("ed-los-discharged-median", "{:.0f} min"),
    "ED length of stay, admitted, median": ("ed-los-admitted-any-median", "{:.0f} min"),
    "Left without being seen": ("ed-left-unseen-share", "pct"),
    "Decision to leaving the ED, admitted, median": ("ed-boarding-median", "{:.0f} min"),
    "Ward beds occupied": ("ward-occupancy", "pct"),
    "ICU beds occupied": ("icu-occupancy", "pct"),
    "Ward stay, median": ("ward-stay-median", "{:.2f} days"),
    "Laboratory receipt to result, median": ("lab-turnaround-median", "{:.0f} min"),
    "Imaging examination to report, median": ("imaging-turnaround-median", "{:.0f} min"),
    "First cases within 5 minutes of their slot": ("first-case-on-time-share", "pct"),
    "Days the latest operating room ran past 15:30": ("latest-room-past-1530-share", "pct"),
    "Operations cancelled on the day": ("surgery-cancelled-share", "pct"),
    "Recovery, out of theatre to leaving, median": ("recovery-median", "{:.0f} min"),
    "Recovery over three hours": ("recovery-over-three-hours-share", "pct"),
    "Clinic wait from the later of check-in and slot, median": ("clinic-wait-median", "{:.1f} min"),
    "Clinic patients who did not come": ("clinic-not-attended-share", "pct"),
}
#: M12 count (candidate, key) -> the event the log notes
M12 = {
    ("L1 two in step", "out_of_step"): "out_of_step",
    ("I1 calls", "triggers"): "trigger",
    ("I1 calls", "made"): "call_made",
    ("I1 calls", "not_made"): "call_not_made",
    ("I1 calls", "came_to_harm"): "came_to_harm",
}


def fmt(value: float | None, how: str) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.1f}%" if how == "pct" else how.format(value)


#: M12 counted some events only with a field of a given value.
WHERE = {"trigger": {"why": "number"}}


def counts(events: list[str]) -> Definitions:
    return Definitions(
        measures=tuple(
            MeasureDefinition(
                name=e,
                description=e,
                spec=MeasureSpec.model_validate(
                    {"form": "count", "start": f"event:{e}", "statistic": "count", "unit": "count"}
                ),
                binding=Binding(where=WHERE.get(e, {})),
            )
            for e in events
        )
    )


def main() -> int:
    rows: list[tuple[str, str, str, str]] = []
    h44 = next((ROOT / "working" / "pinned" / "h44" / "runs").glob("run-*"))
    found = measure_entries(
        open_bundle(h44).entries(), load_definitions(ROOT / "judge" / "measures"), (7 * DAY, None)
    )
    report = (PINNED / "h44-soak_report.md").read_text()
    for label, (name, how) in SOAK.items():
        line = re.search(rf"^\| {re.escape(label)} \| ([^|]+) \|", report, re.MULTILINE)
        pinned = line.group(1).strip() if line else "?"
        rows.append(("H44, seed 44", label, pinned, fmt(found[name].value, how)))
    events = sorted(set(M12.values()))
    for path in sorted((ROOT / "working" / "pinned" / "conditions").glob("run-*/")):
        bundle = open_bundle(path)
        seed = bundle.identity.seed
        pinned_counts = json.loads((PINNED / f"m12-seed-{seed}.json").read_text())["counts"]
        got = measure_entries(bundle.entries(), counts(events), (0.0, None))
        for (candidate, key), event in M12.items():
            pinned_value = pinned_counts.get(candidate, {}).get(key)
            rows.append(
                (f"M12, seed {seed}", f"{candidate}: {key}", str(pinned_value),
                 str(int(got[event].value or 0)))
            )  # fmt: skip
    print("| Run | Measure | Pinned | Judge |\n|---|---|---|---|")
    differ = 0
    for run, label, pinned, judged in rows:
        mark = "" if pinned == judged else " **differs**"
        differ += 1 if mark else 0
        print(f"| {run} | {label} | {pinned} | {judged}{mark} |")
    print(f"\n{len(rows) - differ} of {len(rows)} reproduced.")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
