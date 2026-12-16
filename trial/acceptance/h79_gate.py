# SPDX-License-Identifier: Apache-2.0
"""H79's gate (decision T7), on the real stack: run by hand, not by ``make ci``.

    uv run python trial/acceptance/h79_gate.py --out working/part4-h79

A system that behaves as the sample does (it **is** the sample: follows its timers, a round every
fifteen minutes, one write for each new patient) runs seven simulated days on the runner's own
stack with filtering on and the default tail (1.5 s). From the run's log: its wall time, the share
of it spent in tails, and the late leases. "Seen up to N" is built only if tails are more than a
fifth of the wall time, or any lease arrives late (T7).
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import yaml
from wardsim_contracts.bundle import read_entries

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "samples" / "early-beds"


def tail_share(bundle: Path) -> dict[str, float]:
    """Wall seconds spent in each clock state, from the clock's state changes; late leases."""
    spent: dict[str, float] = {}
    state, since, first, last = None, None, None, None
    late = answered = 0
    path = bundle / "log.ndjson"
    for entry in read_entries(path if path.exists() else bundle / "log.ndjson.gz"):
        wall = float(entry.get("wallTime") or 0.0)
        first = wall if first is None else first
        last = wall
        payload = entry.get("payload") or {}
        if entry.get("kind") != "clock":
            continue
        if payload.get("event") == "state_changed":
            if state is not None and since is not None:
                spent[state] = spent.get(state, 0.0) + wall - since
            state, since = str(payload.get("state")), wall
        elif payload.get("event") == "lease_answers":
            answered += 1
            late += 1 if payload.get("late") else 0
    total = (last or 0.0) - (first or 0.0)
    return {
        "wallSeconds": round(total, 1),
        "tailSeconds": round(spent.get("tail", 0.0), 1),
        "tailShare": round(spent.get("tail", 0.0) / total, 3) if total else 0.0,
        "holdingSeconds": round(spent.get("holding", 0.0), 1),
        "leasesAnswering": answered,
        "lateLeases": late,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--days", default="7d")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    spec = yaml.safe_load((SAMPLE / "trial-short.yaml").read_text())
    spec["name"] = "h79-gate-test-instrument"
    spec["seeds"] = [11]
    spec["run"]["length"] = args.days
    spec["run"]["warmUp"] = "14d"
    spec["clock"] = {"tailSeconds": 1.5}
    spec["limits"] = {"minimumSeeds": 1}
    spec["arms"][1]["attached"]["state"] = {"mode": "none", "fresh": "process"}
    path = SAMPLE / "h79-gate.yaml"
    path.write_text("# SPDX-License-Identifier: Apache-2.0\n" + yaml.safe_dump(spec))
    subprocess.run(["uv", "run", "wardsim-trial", "run", str(path), "--yes"], cwd=ROOT, check=False)
    record = SAMPLE / "trials" / spec["name"]
    ledger = json.loads((record / "ledger.json").read_text())
    result = {}
    for entry in ledger["entries"]:
        outcome = entry.get("outcome") or {}
        if outcome.get("bundle"):
            result = {"outcome": outcome["outcome"], **tail_share(Path(outcome["bundle"]))}
    result["seenEarned"] = bool(result) and (
        result.get("tailShare", 0) > 0.2 or result.get("lateLeases", 0) > 0
    )
    (out / "gate.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
