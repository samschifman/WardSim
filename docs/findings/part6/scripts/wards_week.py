# SPDX-License-Identifier: Apache-2.0
"""H105 and H109: what a measured week of a set-up holds, for the paper check.

    uv run python docs/findings/part6/scripts/wards_week.py <index.json>... [--json out]

Counts per run, then the mean over the seeds and each seed's own, by set-up. A measure a set-up
does not have reads 0 or blank. The unit and service names are the clinical hospital's.
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

HOUR, DAY = 3600.0, 86400.0
EVENTS = {
    "concern", "call_made", "call_not_made", "review_asked", "review_made", "consequence_stays",
    "unplanned_critical_care", "came_to_harm_assumed", "care_done", "fit_to_go", "said_fit",
    "left_hospital", "came_back", "judged_ready_early", "point", "arrived_in_unit",
    "no_longer_fit", "declined_by_all",
}  # fmt: skip
POINTS = {"admitted to a ward", "admitted-to-critical-care", "discharge-ordered"}
HOLDS = (
    "therapy-assessment", "specialist-advice", "insurance-authorisation", "facility-place",
    "family-ready", "laboratory-test", "discharge-medicines", "ride-home",
)  # fmt: skip
WARDS = ("medical-ward", "surgical-ward")


def med(values: list[float]) -> float | None:
    return round(st.median(values), 2) if values else None


def read(bundle: str) -> dict[str, Any]:
    identity = json.loads((Path(bundle) / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    n: Counter[str] = Counter()
    when: dict[str, dict[str, float]] = defaultdict(dict)
    requests: dict[str, dict[str, Any]] = {}
    left: list[dict[str, Any]] = []
    held: dict[str, float] = {}
    occupied: Counter[str] = Counter()

    def free(place: str, t: float) -> None:
        kind = "icu" if place.startswith("icu") else "wards"
        occupied[kind] += max(0.0, min(t, hi) - max(held.pop(place), lo))

    for name in ("opening.ndjson", "log.ndjson"):
        for line in (Path(bundle) / name).open():
            if '"kind":"truth"' not in line:
                continue
            place = '"entityKind":"place"' in line
            request = '"entityKind":"request"' in line
            if not place and not request and '"event":"' not in line:
                continue
            e = json.loads(line)
            p, t = e["payload"], float(e["simTime"])
            after = p.get("after")
            if request and after:
                requests[p["entityId"]] = after
                continue
            if place and after:
                if after.get("place_kind") not in ("bed", "icu-bed"):
                    continue
                if after["status"] == "held":
                    held.setdefault(p["entityId"], t)
                elif p["entityId"] in held:
                    free(p["entityId"], t)
                continue
            event = p.get("event")
            if event not in EVENTS or name.startswith("opening"):
                continue
            who = str(p.get("subject") or "")
            if event == "point":
                event = str(p.get("point"))
                if event == "admitted-to-ward":
                    n["admitted to a ward"] += 1
            elif event == "arrived_in_unit":
                event = f"in:{p.get('unit')}"
            elif event == "call_made":
                n[f"calls: {p.get('why')}"] += 1
            elif event == "left_hospital":
                left.append({**p, "t": t})
            elif event == "came_back":
                n[f"came back: {p.get('why')}"] += 1
            n[event] += 1
            when[who][event] = t
    for place in list(held):
        free(place, hi)
    out: dict[str, Any] = {
        k: v for k, v in n.items() if k in EVENTS or k in POINTS or ":" in k and "in:" not in k
    }
    out["beds held, wards (mean)"] = round(occupied["wards"] / (hi - lo), 1)
    out["beds held, icu (mean)"] = round(occupied["icu"] / (hi - lo), 1)
    for service in ("inpatient-bed-placement", "critical-care-stay", *HOLDS):
        mine = [r for r in requests.values() if r["service"] == service and r["opened"] >= lo]
        out[f"asked: {service}"] = len(mine)
        if service == "critical-care-stay":
            waits = [
                (t - r["opened"]) / HOUR
                for r in mine
                if (t := when[r["subject"]].get("in:icu-1", 0.0)) >= r["opened"]
            ]
        else:
            waits = [(r["closed"] - r["opened"]) / HOUR for r in mine if r.get("closed")]
        out[f"hours: {service}"] = med(waits)
        if service == "inpatient-bed-placement" and waits:
            out["ward-bed waits over 4 h"] = round(sum(w > 4 for w in waits) / len(waits), 3)
    if left:
        out["left: signs out"] = round(sum(bool(x["signs"]) for x in left) / len(left), 3)
        out["left: care to do"] = round(sum(x["care_left"] > 0 for x in left) / len(left), 3)
        out["left: days of care to do, all"] = round(sum(x["care_left"] for x in left) / DAY, 2)
        gaps: dict[str, list[float]] = defaultdict(list)
        for x in left:
            mine2 = when[x["subject"]]
            for a, label in (
                ("fit_to_go", "fit to gone, h"),
                ("said_fit", "called fit to gone, h"),
                ("discharge-ordered", "order to gone, h"),
            ):
                if a in mine2 and (a != "fit_to_go" or x["fit"]):
                    gaps[label].append((x["t"] - mine2[a]) / HOUR)
            if "discharge-ordered" in mine2:
                gaps["order written, hour of day"].append(mine2["discharge-ordered"] % DAY / HOUR)
            gaps["left, hour of day"].append(x["t"] % DAY / HOUR)
        out.update({k: med(v) for k, v in gaps.items()})
        fit = gaps["fit to gone, h"]
        out["fit to gone, h (mean)"] = round(st.fmean(fit), 1) if fit else None
        out["gone a day or more after fit"] = (
            round(sum(v >= 24 for v in fit) / len(left), 3) if fit else None
        )
        out["left before noon"] = round(
            sum(v < 12 for v in gaps["left, hour of day"]) / len(left), 3
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("indexes", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    found: dict[str, dict[str, dict[str, Any]]] = {}
    for path in args.indexes:
        index = json.loads(path.read_text())
        runs = index["runs"]
        bundles = {str(r["seed"]): r["bundle"] for r in runs}
        with ProcessPoolExecutor(5) as pool:
            rows = dict(zip(bundles, pool.map(read, bundles.values()), strict=True))
        found[index["runSet"]["name"]] = rows
    names = sorted({k for rows in found.values() for r in rows.values() for k in r})
    print("| | " + " | ".join(found) + " |\n|---|" + "---|" * len(found))
    for name in names:
        cells = []
        for rows in found.values():
            values = [r.get(name) for r in rows.values()]
            have = [float(v) for v in values if v is not None]
            mean = st.fmean(have) if have else 0.0
            cells.append(f"{mean:.3g} ({', '.join(f'{v:g}' for v in have)})" if have else "")
        print(f"| {name} | " + " | ".join(cells) + " |")
    if args.json:
        args.json.write_text(json.dumps(found, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
