# SPDX-License-Identifier: Apache-2.0
"""H118: how full the hospital is, where and when, and how long a bed is waited for on every route.

    uv run python docs/findings/part6/scripts/beds_week.py <index.json>... [--json out]

A bed is *held* when a patient has it or it is kept for one; *kept* is the second alone. A wait runs
from the bed being wanted to the patient's work in it beginning, but for recovery, where the bed is
asked for before the operation: there it runs from the patient being ready to leave recovery. One
still waiting at the end counts with the time so far. The names are the reference hospital's.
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
KINDS = {"bed", "icu-bed"}
WARD_PLACE, ICU_PLACE = "inpatient-bed-placement", "critical-care-bed-placement"
STAY, ICU_STAY = "inpatient-stay", "critical-care-stay"
WANTED = ('"entityKind":"place"', '"entityKind":"request"', '"entityKind":"case"',
          '"entityKind":"step"', '"entityKind":"staffing"', '"event":"')  # fmt: skip
EVENTS = {
    "placed_outside_service",
    "departed",
    "booking_cancelled",
    "arrived_in_unit",
    "left_unseen",
}
STEPS = {"admission", "recovering", "await-bed", "operation", "find-bed", "leave-recovery"}


def quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def read(bundle: str) -> dict[str, Any]:
    identity = json.loads((Path(bundle) / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    beds: dict[str, dict[str, Any]] = {}
    requests: dict[str, dict[str, Any]] = {}
    cases: dict[str, dict[str, Any]] = {}
    steps: dict[str, dict[str, Any]] = {}
    unstaffed: dict[str, int] = {}
    n: Counter[str] = Counter()
    unit_hours: dict[str, list[int]] = defaultdict(list)  # every hour of the week, by unit
    kept: list[int] = []
    nothing_free: Counter[str] = Counter()
    closed: list[int] = []
    total: Counter[str] = Counter()
    nxt = lo

    def sample() -> None:
        by_unit: Counter[str] = Counter()
        ready: Counter[str] = Counter()
        for b in beds.values():
            by_unit[b["unit"]] += b["status"] == "held"
            ready[b["unit"]] += b["status"] == "free" and b["state"] == "clean"
        for u in total:
            unit_hours[u].append(by_unit[u])
            # Beds clean and empty that a nurse has room for.
            nothing_free[u] += ready[u] - unstaffed.get(u, 0) <= 0
        kept.append(sum(str(b.get("owner")).startswith("reserved:") for b in beds.values()))
        closed.append(sum(unstaffed.values()))

    for name in ("opening.ndjson", "log.ndjson"):
        measured = name == "log.ndjson"
        with (Path(bundle) / name).open() as lines:
            for line in lines:
                if not any(w in line for w in WANTED) or '"kind":"record"' in line:
                    continue
                entry = json.loads(line)
                p, t = entry["payload"], float(entry["simTime"])
                if measured and not total:
                    total.update(b["unit"] for b in beds.values())
                while measured and t > nxt and nxt < hi:
                    sample()
                    nxt += HOUR
                kind, after, eid = p.get("entityKind"), p.get("after"), str(p.get("entityId"))
                if kind == "place" and after and after.get("place_kind") in KINDS:
                    beds[eid] = after
                elif kind == "request" and after:
                    requests[eid] = after
                elif kind == "case" and after:
                    cases[eid] = after
                elif kind == "step" and after and after["name"] in STEPS:
                    steps[eid] = after
                elif kind == "staffing" and after and "critical" not in after["role"]:
                    unstaffed[after["unit"]] = after["not_staffed"]
                elif measured and p.get("event") in EVENTS:
                    n[p["event"]] += 1
    wards = [u for u in total if u != "icu-1"]
    waits: dict[str, list[float]] = defaultdict(list)
    still: Counter[str] = Counter()
    case_of = {c["request"]: cid for cid, c in cases.items() if c.get("request")}

    def add(route: str, since: float, until: float | None) -> None:
        still[route] += until is None
        waits[route].append(((until if until is not None else hi) - since) / HOUR)

    for rid, r in requests.items():
        if not lo <= r["opened"] < hi:
            continue
        case = r.get("case") or case_of.get(rid)
        began = steps.get(f"{case}/admission", {}).get("started") if case else None
        origin = str(r.get("from_unit") or "")
        if r["service"] in (WARD_PLACE, ICU_PLACE):
            where = "ward" if r["service"] == WARD_PLACE else "intensive care"
            if origin == "theatres-1":
                mine = [c for c, v in cases.items() if v["subject"] == r["subject"]
                        and v["unit"] == "theatres-1"]  # fmt: skip
                ready = steps.get(f"{mine[0]}/recovering", {}).get("finished") if mine else None
                if ready is not None:
                    got = r.get("closed")
                    add("recovery to ward", ready, max(ready, got) if got is not None else None)
            else:
                add(f"emergency to {where}: bed found", r["opened"], r.get("closed"))
        elif r["service"] == STAY:
            if origin == "icu-1":
                add("intensive care to ward", r["opened"], began)
            elif not origin:
                add("direct admission to ward", r["opened"], began)
        elif r["service"] == ICU_STAY and origin.startswith(("medical-ward", "surgical-ward")):
            if r.get("status") == "done" and began is None:
                n["ward to intensive care: ended without going"] += 1
            else:
                add("ward to intensive care", r["opened"], began)
    size = {k: total[k] for k in total}
    out: dict[str, Any] = {
        "wards held": st.fmean(sum(unit_hours[u][i] for u in wards) for i in range(len(kept)))
        / sum(size[u] for u in wards),
        "beds kept for someone (mean)": st.fmean(kept),
        "beds closed for want of a nurse (mean)": st.fmean(closed),
        "patients placed off their service, a day": n["placed_outside_service"] / 7,
        "patients gone, a day": n["departed"] / 7,
        "ward to intensive care: ended without going": n[
            "ward to intensive care: ended without going"
        ],
        "operations called off": n["booking_cancelled"],
    }
    for u in sorted(size):
        out[f"held: {u}"] = st.fmean(unit_hours[u]) / size[u]
        out[f"hours with no usable bed: {u}"] = nothing_free[u] / len(kept)
    for h in range(0, 24, 3):
        at = [sum(unit_hours[u][i] for u in wards) for i in range(len(kept)) if i % 24 == h]
        out[f"wards held at {h:02d}:00"] = st.fmean(at) / sum(size[u] for u in wards)
    placed = len(waits["emergency to ward: bed found"]) + len(waits["recovery to ward"])
    out["share of placements off their service"] = n["placed_outside_service"] / max(1, placed)
    for route, values in waits.items():
        out[f"{route}: patients"] = len(values)
        out[f"{route}: median h"] = st.median(values)
        out[f"{route}: 90th h"] = quantile(values, 0.9)
        out[f"{route}: over 4 h"] = sum(v > 4 for v in values) / len(values)
        out[f"{route}: hours in all"] = sum(values)
        out[f"{route}: still waiting"] = still[route]
    return {k: round(float(v), 3) for k, v in out.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("indexes", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    found: dict[str, dict[str, dict[str, Any]]] = {}
    for path in args.indexes:
        index = json.loads(path.read_text())
        bundles = {str(r["seed"]): r["bundle"] for r in index["runs"]}
        with ProcessPoolExecutor(5) as pool:
            rows = dict(zip(bundles, pool.map(read, bundles.values()), strict=True))
        found[index["runSet"]["name"]] = rows
    names = sorted({k for rows in found.values() for r in rows.values() for k in r})
    print("| | " + " | ".join(found) + " |\n|---|" + "---|" * len(found))
    for name in names:
        cells = []
        for rows in found.values():
            have = [r[name] for r in rows.values() if name in r]
            each = ", ".join(f"{v:.3g}" for v in have)
            cells.append(f"{st.fmean(have):.3g} ({each})" if have else "")
        print(f"| {name} | " + " | ".join(cells) + " |")
    if args.json:
        args.json.write_text(json.dumps(found, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
