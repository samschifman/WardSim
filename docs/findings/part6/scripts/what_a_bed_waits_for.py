# SPDX-License-Identifier: Apache-2.0
r"""What the hours of scenario 5's ``bed-wait`` are made of (0.13.1; findings/part6/beds-0.13.1.md).

    uv run python docs/findings/part6/scripts/what_a_bed_waits_for.py \
        <run-set index>... [--json out.json]

Each wait the judge counts, split at every moment into: the search itself (somebody is at it);
waiting for the office, a bed that would do standing ready; and waiting for a bed. Also how long
searches took, how busy the office was by hour, how long an ask waited to be looked at, and how
often an expected day of leaving was right, counted from both ends. One process a run."""

from __future__ import annotations

import argparse
import json
import os
import statistics as st
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from wardsim_judge.bundles import open_bundle
from wardsim_judge.scenarios.scenario_5 import _Watch, load_scenario

HOUR, DAY = 3600.0, 86400.0
OFFICE = "bed-manager"
SEARCH, LOOK = "find-bed", "look"


def quantiles(xs: list[float]) -> dict[str, float]:
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    at = lambda q: xs[min(len(xs) - 1, int(q * len(xs)))]  # noqa: E731
    return {
        "n": len(xs),
        "mean": st.fmean(xs),
        "p50": at(0.5),
        "p90": at(0.9),
        "p99": at(0.99),
        "max": xs[-1],
    }


def one(path: str) -> dict[str, Any]:
    bundle = open_bundle(Path(path))
    start, end = bundle.identity.measured_from, bundle.identity.measured_to
    watch = _Watch(load_scenario(), start, end)
    begun: dict[str, tuple[float, float | None]] = {}  # request -> its search began, ended
    of_case: dict[str, str] = {}
    steps: dict[str, tuple[str, float, float | None]] = {}
    ready: dict[tuple[str, str], list[tuple[float, bool]]] = defaultdict(list)
    busy: dict[str, tuple[float, str | None]] = {}
    spells: list[tuple[float, float, str]] = []
    looks: list[float] = []
    last = start
    for entry in bundle.entries():
        t = watch.see(entry)
        last = max(last, t)
        p = entry.get("payload")
        if not isinstance(p, dict):
            continue
        after, kind = p.get("after"), p.get("entityKind")
        if not after:
            continue
        if kind == "place":
            for key, pool in watch.pools.items():
                some = bool(pool.beds)
                if not ready[key] or ready[key][-1][1] != some:
                    ready[key].append((t, some))
        elif kind == "request" and after.get("case"):
            of_case[str(after["case"])] = str(after["id"])
        elif (
            kind == "step"
            and after.get("started") is not None
            and after.get("name") in (SEARCH, LOOK)
        ):
            steps[str(after["id"])] = (str(after["case"]), after["started"], after.get("finished"))
            if (
                after["name"] == LOOK
                and after.get("finished")
                and start <= after["finished"] <= end
            ):
                looks.append((after["started"] - after["ready_since"]) / HOUR)
        elif kind == "person" and OFFICE in (after.get("roles") or ()):
            who = str(after["id"])
            if who in busy:
                spells.append((busy[who][0], t, str(busy[who][1])))
            if after.get("on_shift"):
                doing = after.get("step") or ""
                name = str(doing).rsplit("/", 1)[-1] if doing else after.get("status")
                busy[who] = (t, name)
            else:
                busy.pop(who, None)
    close = watch.close(last)
    spells += [(since, close, str(what)) for since, what in busy.values()]
    for case, began, ended in steps.values():
        if case in of_case and steps:
            begun.setdefault(of_case[case], (began, ended))
    split, by_route = Counter(), defaultdict(Counter)
    for rid, wait in watch.waits.items():
        got = watch.hours(wait, close)
        if got is None or got[1] <= 0:
            continue
        upto = min(wait.until if wait.until is not None else close, close)
        since = upto - got[1] * HOUR
        search = min(max(begun[rid][0], since), upto) if rid in begun else upto
        key = next((k for k, v in watch.pools.items() if v is watch._pool_of(wait)), None)
        parts = Counter({"search": upto - search})
        changes = ready.get(key, []) if key else []
        had = 0.0
        for i, (t, some) in enumerate(changes):
            a, b = max(t, since), min(changes[i + 1][0] if i + 1 < len(changes) else close, search)
            if some and b > a:
                had += b - a
                for from_, to, what in spells:
                    parts["office " + what] += max(0.0, min(b, to) - max(a, from_))
        parts["bed"] = search - since - had
        for name, seconds in parts.items():
            split[name] += seconds / HOUR
            by_route[wait.route][name] += seconds / HOUR
    by_hour: dict[str, list[float]] = defaultdict(lambda: [0.0] * 24)
    for since, to, what in spells:
        t, to = max(since, start), min(to, close)
        while t < to:
            nxt = min(to, (t // HOUR + 1) * HOUR)
            by_hour[what][int(t % DAY // HOUR)] += (nxt - t) / HOUR
            t = nxt
    lengths = [
        (ended - began) / 60
        for _, (began, ended) in begun.items()
        if ended and start <= ended <= close
    ]
    return {
        "run": path,
        "days": (close - start) / DAY,
        "split": dict(split),
        "by_route": {k: dict(v) for k, v in by_route.items()},
        "lengths": lengths,
        "looks": looks,
        "by_hour": dict(by_hour),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("index", nargs="+")
    ap.add_argument("--json")
    args = ap.parse_args()
    out: dict[str, Any] = {}
    todo = [
        (f, r["seed"], r["bundle"])
        for f in args.index
        for r in json.loads(Path(f).read_text())["runs"]
    ]
    with ProcessPoolExecutor(min(10, os.cpu_count() or 1)) as pool:
        for (name, seed, _), got in zip(todo, pool.map(one, [b for *_, b in todo]), strict=True):
            out[f"{Path(name).name.split('.')[0]}/{seed}"] = got
            s = got["split"]
            print(
                f"{Path(name).name.split('.')[0]:10} seed {seed}:",
                f"bed-wait {sum(s.values()):7.1f} h =",
                {k: round(v, 1) for k, v in s.items()},
                "| search min",
                {k: round(v, 1) for k, v in quantiles(got["lengths"]).items()},
                "| looks h",
                {k: round(v, 2) for k, v in quantiles(got["looks"]).items()},
                "| office h/day",
                {k: round(sum(v) / got["days"], 1) for k, v in got["by_hour"].items()},
                flush=True,
            )
    if args.json:
        Path(args.json).write_text(json.dumps(out))


if __name__ == "__main__":
    main()
