# SPDX-License-Identifier: Apache-2.0
# ruff: noqa: E501
"""What became of each test result in a run (part 6, stage D; H132 onwards).

Usage: uv run python docs/findings/part6/scripts/results_after.py <bundle dir or index.json>...
Prints, for each run, counts and waits; with --cases N, the first N critical or trouble cases.
"""

from __future__ import annotations

import collections
import json
import statistics as st
import sys
from pathlib import Path

H = 3600.0


def bundles(args: list[str]) -> list[Path]:
    out: list[Path] = []
    for a in args:
        p = Path(a)
        if p.suffix == ".json":
            index = json.loads(p.read_text())
            out += [Path(r["bundle"]) for r in index["runs"]]
        else:
            out.append(p)
    return out


def q(xs: list[float]) -> str:
    if not xs:
        return "-"
    xs = sorted(xs)
    return f"n {len(xs)} median {st.median(xs):.2f} p90 {xs[int(0.9 * (len(xs) - 1))]:.2f} max {xs[-1]:.2f}"


def read(bundle: Path) -> tuple[dict[str, dict], collections.Counter, list[dict]]:
    results: dict[str, dict] = collections.defaultdict(lambda: {"log": []})
    counts: collections.Counter = collections.Counter()
    effects = []
    with (bundle / "log.ndjson").open() as f:
        for line in f:
            if '"event"' not in line:
                continue
            e = json.loads(line)
            p = e.get("payload") or {}
            ev = p.get("event")
            if not ev or ev == "documents":
                continue
            t = e.get("sim", e.get("simTime", e.get("t")))
            if ev.startswith(("result_", "test_", "told_")) or ev == "not_there":
                counts[ev] += 1
                if p.get("result"):
                    r = results[p["result"]]
                    r["log"].append((t, ev, p))
                    r.setdefault("subject", p["subject"])
            elif ev == "effect" or ev == "consequence":
                effects.append({"t": t, **p})
            elif ev in ("review_made", "review_asked", "call_made", "answered_without_coming"):
                counts[ev] += 1
    return results, counts, effects


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cases = 0
    if "--cases" in sys.argv:
        cases = int(args.pop())
    for bundle in bundles(args):
        results, counts, effects = read(bundle)
        print("==", bundle)
        print(dict(counts))
        waits = collections.defaultdict(list)
        shown = []
        for rid, r in results.items():
            at = {}
            for t, ev, p in r["log"]:
                at.setdefault(ev, (t, p))
            if "result_back" not in at:
                continue
            tb, p = at["result_back"]
            kind = (
                "trouble"
                if p["shows"]
                else "critical"
                if p["critical"]
                else ("flagged" if p["flags"] else "unremarkable")
            )
            counts["back:" + kind + (":critical" if p["critical"] else "")] += 1
            waits["taken->back"].append((tb - p["taken"]) / H)
            if "result_seen" in at:
                waits[kind + " back->seen"].append((at["result_seen"][0] - tb) / H)
            if "result_acted_on" in at:
                waits[kind + " back->acted"].append((at["result_acted_on"][0] - tb) / H)
            if kind in ("trouble", "critical"):
                shown.append((rid, r))
        print({k: v for k, v in counts.items() if k.startswith("back:")})
        for k, xs in sorted(waits.items()):
            print("  ", k, q(xs))
        for rid, r in shown[:cases]:
            print("--", rid)
            for t, ev, p in r["log"]:
                extra = {
                    k: v for k, v in p.items() if k not in ("event", "subject", "result", "unit")
                }
                print(f"   {t / H:8.2f} {ev:18} {extra}")
            for e in effects:
                if e.get("subject") == r["subject"]:
                    print(
                        f"   {e['t'] / H:8.2f} ** { ({k: v for k, v in e.items() if k not in ('t', 'subject')}) }"
                    )


if __name__ == "__main__":
    main()
