# SPDX-License-Identifier: Apache-2.0
"""H82 and H83's acceptance (part 4): the lever audit's ``baseline``, ``mark-or`` and
``bed-early`` run sets made again on this build, headless, and judged by the part-4 judge.

    uv run python trial/acceptance/levers_again.py --out working/part4-levers

The audit's own bundles were not kept (its run sets name ``working/levers/``), so they are made
again. Warm-ups are kept in one folder, so the three sets make each warm-up once. Writes the
indexes, the judgements, their reports and ``summary.json`` into ``--out``.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RUNSETS = ROOT / "docs" / "full-hospital" / "findings" / "levers" / "runsets"


def run_set(name: str, out: Path, baseline_index: Path | None) -> Path:
    data = yaml.safe_load((RUNSETS / f"{name}.yaml").read_text())
    if baseline_index is not None and data.get("declaredDifference"):
        data["declaredDifference"]["baseline"] = str(baseline_index)
    file = out / f"{name}.yaml"
    file.write_text(yaml.safe_dump(data, sort_keys=False))
    index = out / f"{name}.index.json"
    subprocess.run(
        [
            "uv",
            "run",
            "wardsim",
            "run",
            "set",
            str(file),
            "--runs-dir",
            str(out / "runs"),
            "--index",
            str(index),
            "--parallel",
            "5",
            "--content-dir",
            str(ROOT / "content"),
        ],
        cwd=ROOT,
        check=False,
        env={**os.environ, "WARDSIM_WARM_UP_CACHE": str(out / "warm-ups")},
    )
    return index


def judge(base: Path, test: Path, out: Path, name: str) -> None:
    subprocess.run(
        [
            "uv",
            "run",
            "wardsim-judge",
            "baseline",
            "--baseline",
            str(base),
            "--run",
            str(test),
            "--out",
            str(out / f"{name}.judgement.json"),
            "--report",
            str(out / f"{name}.md"),
        ],
        cwd=ROOT,
        check=False,
    )


def tasks_written(out: Path, name: str) -> dict[str, int]:
    """What the lever wrote, from the tallies it leaves beside its bundles."""
    found: dict[str, int] = {}
    index = json.loads((out / f"{name}.index.json").read_text())
    for run in index.get("runs", []):
        bundle = Path(run.get("bundle") or "")
        tally = bundle.parent / f"lever-tally-{bundle.name}.json"
        if tally.exists():
            for kind, n in json.loads(tally.read_text()).get("writes", {}).items():
                found[kind] = found.get(kind, 0) + int(n)
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    base = run_set("baseline", out, None)
    summary: dict[str, object] = {}
    for name in ("bed-early", "mark-or"):
        test = run_set(name, out, base)
        judge(base, test, out, name)
        summary[name] = {"writes": tasks_written(out, name)}
        (out / "summary.json").write_text(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
