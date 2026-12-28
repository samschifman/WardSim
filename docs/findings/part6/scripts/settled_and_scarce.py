# SPDX-License-Identifier: Apache-2.0
"""H99 checks 2 and 3: does a set-up settle, and how scarce are its team and its ward nurses.

    uv run python docs/findings/part6/scripts/settled_and_scarce.py <index.json>... [--json out]

Reads each run-set index's bundles, one process each, and prints a table by set-up. The unit and
service names are the clinical hospital's; nothing here is the simulator's.
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

HOUR, DAY = 3600.0, 86400.0
TEAM, BED, WARD_ROLE = "rapid-response", "inpatient-bed-placement", "ward-nurse"
WANTED = (
    '"entityKind":"staffing"',
    '"entityKind":"request"',
    '"entityKind":"step"',
    '"entityKind":"person"',
    '"entityKind":"case"',
    '"admitted-to-ward"',
)


def quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))] if ordered else 0.0


def read(bundle: str) -> dict[str, Any]:
    identity = json.loads((Path(bundle) / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    hours = int((hi - lo) / HOUR)
    staffing: dict[str, dict[str, Any]] = {}
    nurses: dict[str, tuple[bool, int]] = {}
    beds: dict[str, tuple[float, float]] = {}
    calls: dict[str, float] = {}
    case_service: dict[str, str] = {}
    service: dict[str, str] = {}
    steps: dict[str, tuple[float, float, float | None, str]] = {}
    admitted: set[str] = set()
    census: list[int] = []
    waiting: list[int] = []
    people: list[int] = []
    load: list[list[int]] = []
    by_ward: list[dict[str, int]] = []
    nxt = lo

    def sample() -> None:
        census.append(sum(s["patients"] for s in staffing.values()))
        people.append(sum(s["people"] for s in staffing.values()))
        by_ward.append({k.split("/")[1]: s["patients"] for k, s in staffing.items()})
        waiting.append(sum(1 for a, b in beds.values() if a <= nxt < b))
        load.append(sorted(n for on, n in nurses.values() if on))

    for name in ("opening.ndjson", "log.ndjson"):
        with (Path(bundle) / name).open() as lines:
            for line in lines:
                if '"kind":"truth"' not in line or not any(w in line for w in WANTED):
                    continue
                e = json.loads(line)
                p, t = e["payload"], e["simTime"]
                while name == "log.ndjson" and nxt <= t and nxt <= hi and t > lo:
                    sample()
                    nxt += HOUR
                if p.get("point") == "admitted-to-ward":
                    if t >= lo:
                        admitted.add(p["subject"])
                    continue
                after, eid, kind = p.get("after") or {}, p.get("entityId"), p.get("entityKind")
                if not after:
                    continue
                if kind == "staffing" and after["role"] == WARD_ROLE:
                    staffing[eid] = after
                elif kind == "person" and WARD_ROLE in after["roles"]:
                    nurses[eid] = (after["on_shift"], len(after["responsible"]))
                elif kind == "request":
                    service[eid] = after["service"]
                    if after["service"] == BED:
                        closed = after["closed"]
                        beds[eid] = (after["opened"], closed if closed is not None else 9e99)
                    elif after["service"] == TEAM and after["opened"] >= lo:
                        calls[eid] = after["opened"]
                elif kind == "case" and after.get("request"):
                    case_service[eid] = service.get(after["request"], "")
                elif kind == "step" and after.get("started") is not None:
                    began, ready = after["started"], after.get("ready_since")
                    if ready is None or began < lo:
                        continue
                    who = (
                        "team"
                        if case_service.get(after["case"]) == TEAM
                        else (
                            "ward" if any(f"/{WARD_ROLE}/" in w for w in after["workers"]) else ""
                        )
                    )
                    if who:
                        first = steps.get(eid)
                        steps[eid] = (
                            first[0] if first else ready,
                            first[1] if first else began,
                            after.get("finished"),
                            who,
                        )
    while len(census) <= hours:
        sample()
        nxt += HOUR
    team = sorted(
        (r, b, f if f is not None else hi) for r, b, f, w in steps.values() if w == "team"
    )
    queued = [b - r for r, b, _ in team if sum(1 for _, x, y in team if x <= r < y) >= 2]
    ward = [b - r for r, b, _, w in steps.values() if w == "ward"]
    opened = sorted(calls.values())
    close = sum(1 for a, b in zip(opened, opened[1:], strict=False) if b - a <= 1800)
    waits = [min(b, hi) - a for a, b in beds.values() if a >= lo]
    flat = [n for hour in load for n in hour]
    return {
        "bundle": bundle,
        "seed": identity["seed"],
        "days": hours / 24,
        "census at each midnight": [census[i] for i in range(0, hours + 1, 24)],
        "wards at the end": by_ward[-1],
        "wait for a bed at each midnight": [waiting[i] for i in range(0, hours + 1, 24)],
        "patients per nurse, by day": [
            round(sum(census[d : d + 24]) / max(1, sum(people[d : d + 24])), 2)
            for d in range(0, hours, 24)
        ],
        "patients per nurse, by hour of day": [
            round(sum(census[h::24]) / max(1, sum(people[h::24])), 2) for h in range(24)
        ],
        "share of nurse-hours at five patients": sum(n >= 5 for n in flat) / max(1, len(flat)),
        "share of nurse-hours at none": sum(n == 0 for n in flat) / max(1, len(flat)),
        "ward admissions": len(admitted),
        "bed waits h median": st.median(waits) / HOUR if waits else 0.0,
        "bed waits h p90": quantile(waits, 0.9) / HOUR,
        "bed waits over 4 h": sum(w > 4 * HOUR for w in waits) / max(1, len(waits)),
        "calls": len(opened),
        "calls within 30 min of another": close,
        "team hours": sum(min(f, hi) - b for _, b, f in team) / HOUR,
        "attendance min median": st.median((f - b) / 60 for _, b, f in team) if team else 0.0,
        "call to bedside min median": st.median((b - r) / 60 for r, b, _ in team) if team else 0.0,
        "calls that found both busy": len(queued),
        "their waits min": [round(q / 60, 1) for q in queued],
        "ward work waited min median": st.median(ward) / 60 if ward else 0.0,
        "ward work waited min p90": quantile(ward, 0.9) / 60,
        "ward work waited over 30 min": sum(w > 1800 for w in ward) / max(1, len(ward)),
        "ward steps": len(ward),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("index", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    found = {
        i.name.split(".")[0]: [
            r["bundle"] for r in json.loads(i.read_text())["runs"] if r.get("bundle")
        ]
        for i in args.index
    }
    with ProcessPoolExecutor(6) as pool:
        flat = [(n, pool.submit(read, str(b))) for n, bs in found.items() for b in bs]
        out: dict[str, list[dict[str, Any]]] = {}
        for n, f in flat:
            out.setdefault(n, []).append(f.result())
    if args.json:
        args.json.write_text(json.dumps(out, indent=1) + "\n")
    for n, runs in out.items():
        print(f"\n== {n}")
        for key in runs[0]:
            if key in ("bundle", "seed", "days"):
                continue
            values = [r[key] for r in runs]
            if isinstance(values[0], float | int):
                shown = "  ".join(f"{v:.2f}" for v in values)
                print(f"{key}: {st.fmean(values):.2f}  ({shown})")
            else:
                print(key, *(f"   {v}" for v in values), sep="\n")


if __name__ == "__main__":
    main()
