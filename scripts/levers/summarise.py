# SPDX-License-Identifier: Apache-2.0
"""Summarise lever pairs: for each lever and measure, one of three results (LEVER_AUDIT.md §3).

* **moved** — the 95% interval of the paired differences excludes zero;
* **took effect, not shown** — the script's writes had effects in the run (the gateway said so, or
  another measure moved), the interval spans 0;
* **no effect** — none of the script's writes had an effect.

Usage: ``uv run python scripts/levers/summarise.py <name>... --out <file.md> --json <file.json>``
reading ``working/levers/<name>.pair.json`` and ``<name>.index.json``.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

WORK = Path("working/levers")


def tally(name: str) -> dict[str, Counter[str]]:
    index = json.loads((WORK / f"{name}.index.json").read_text())
    writes: Counter[str] = Counter()
    effects: Counter[str] = Counter()
    failures = 0
    for run in index["runs"]:
        bundle = Path(run["bundle"])
        found = bundle.parent / f"lever-tally-{bundle.name}.json"
        if found.is_file():
            t = json.loads(found.read_text())
            writes.update(t["writes"])
            effects.update(t["effects"])
            failures += len(t["failures"])
        # A record overwrite has no trigger effect for the gateway to name; staff misled by it
        # leave `passed_over_on_record` in the log (LEVER_AUDIT.md §2.1).
        log = bundle / "log.ndjson"
        if log.is_file():
            with log.open() as lines:
                misled = sum(1 for line in lines if "passed_over_on_record" in line)
            if misled:
                effects["passed over on the record"] += misled
    return {"writes": writes, "effects": effects, "failures": Counter({"failures": failures})}


def fmt(x: float | None) -> str:
    if x is None:
        return "-"
    return f"{x:.3g}"


def summarise(name: str) -> tuple[list[dict[str, object]], dict[str, Counter[str]]]:
    pair = json.loads((WORK / f"{name}.pair.json").read_text())
    t = tally(name)
    # The gateway names only the trigger's effects (a message delivered, a service asked, a place
    # held); a record overwrite has none to name, though staff read it (LEVER_AUDIT.md §2.1). A
    # measure that moved shows the writes took effect whatever the replies said.
    took = sum(v for k, v in t["effects"].items()) or any(m.get("shown") for m in pair["measures"])
    rows = []
    for m in pair["measures"]:
        if m.get("status") != "compared" or m.get("interval") is None:
            result = m.get("status", "-")
        elif m.get("shown"):
            result = "moved"
        elif took:
            result = "took effect, not shown"
        else:
            result = "no effect"
        diff = m.get("difference")
        mean = m.get("mean")
        base = None if diff is None or mean is None else mean - diff
        interval = m.get("interval") or {}
        rows.append(
            {
                "lever": name,
                "measure": m["name"],
                "role": m.get("role"),
                "baseline": base,
                "difference": diff,
                "low": interval.get("low"),
                "high": interval.get("high"),
                "result": result,
            }
        )
    return rows, t


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--matrix", type=Path, help="a measures x levers table of the results")
    args = parser.parse_args()
    lines, everything = [], []
    for name in args.names:
        if not (WORK / f"{name}.pair.json").is_file():
            lines.append(f"## {name}\n\nnot judged (no pair file)\n")
            continue
        rows, t = summarise(name)
        everything.extend(rows)
        lines.append(f"## {name}\n")
        lines.append(
            f"Writes over the five runs: {dict(t['writes'])}; with an effect: "
            f"{dict(t['effects'])}; failed rounds: {t['failures']['failures']}\n"
        )
        lines.append("| Measure | Role | Baseline mean | Difference | 95% interval | Result |")
        lines.append("|---|---|---|---|---|---|")
        for r in rows:
            lines.append(
                f"| {r['measure']} | {r['role']} | {fmt(r['baseline'])} | {fmt(r['difference'])} "
                f"| {fmt(r['low'])} to {fmt(r['high'])} | **{r['result']}** |"
                if r["result"] == "moved"
                else f"| {r['measure']} | {r['role']} | {fmt(r['baseline'])} | "
                f"{fmt(r['difference'])} | {fmt(r['low'])} to {fmt(r['high'])} | {r['result']} |"
            )
        lines.append("")
    text = "\n".join(lines)
    if args.out:
        args.out.write_text(text)
    else:
        print(text)
    if args.json:
        args.json.write_text(json.dumps(everything, indent=1))
    if args.matrix:
        args.matrix.write_text(
            matrix(everything, [n for n in args.names if n in {r["lever"] for r in everything}])
        )


def mark(row: dict[str, object]) -> str:
    """One cell: + or - (moved, the sign of the difference), . (took effect, not shown),
    0 (no effect), n/a (not compared on one side or both)."""
    if row["result"] == "moved":
        return "**+**" if float(row["difference"]) > 0 else "**-**"  # type: ignore[arg-type]
    if row["result"] == "took effect, not shown":
        return "."
    if row["result"] == "no effect":
        return "0"
    return "n/a"


def matrix(rows: list[dict[str, object]], levers: list[str]) -> str:
    measures = list(dict.fromkeys(str(r["measure"]) for r in rows))
    cell = {(r["measure"], r["lever"]): mark(r) for r in rows}
    out = ["| Measure | " + " | ".join(levers) + " |", "|---|" + "---|" * len(levers)]
    for m in measures:
        out.append(f"| {m} | " + " | ".join(cell.get((m, lv), "-") for lv in levers) + " |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
