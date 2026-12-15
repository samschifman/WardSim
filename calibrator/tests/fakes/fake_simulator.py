# SPDX-License-Identifier: Apache-2.0
"""A stand-in simulator for the calibrator's tests (part 3, H70): the commands the calibrator
uses, answering from a tiny model so every ending can be produced quickly. Not WardSim.

The model: two settings, ``hospital/a/value`` and ``hospital/b/value``, and a share table
``hospital/t/table/x`` + ``/y`` that keeps its sum. A run of a seed writes ``fake.json`` with
measures m1 = 10a + 2b, m2 = 5b, g = a*b, s = 4*x, each plus a seed's own noise. Every run that
is actually made is counted in ``<runs-dir>/runs.log``, so a test can say nothing ran twice.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

DEFAULTS = {
    "hospital/a/value": 1.0,
    "hospital/b/value": 1.0,
    "hospital/t/table/x": 0.5,
    "hospital/t/table/y": 0.5,
}
ROWS = [
    {
        "address": "hospital/a/value",
        "value": 1.0,
        "type": "level",
        "unit": "none",
        "confidence": "Assumed",
        "movable": True,
        "range": [0.5, 4.0],
        "constraints": [],
    },
    {
        "address": "hospital/b/value",
        "value": 1.0,
        "type": "level",
        "unit": "none",
        "confidence": "Assumed",
        "movable": True,
        "range": [0.5, 3.0],
        "constraints": [],
    },
    {
        "address": "hospital/c/value",
        "value": 1.0,
        "type": "level",
        "unit": "none",
        "confidence": "Assumed",
        "movable": True,
        "range": [0.5, 2.0],
        "constraints": [],
    },
    {
        "address": "hospital/t/table/x",
        "value": 0.5,
        "type": "share",
        "unit": "share",
        "confidence": "Assumed",
        "movable": True,
        "range": [0.1, 0.9],
        "constraints": ["sum:hospital/t/table"],
    },
    {
        "address": "hospital/t/table/y",
        "value": 0.5,
        "type": "share",
        "unit": "share",
        "confidence": "Assumed",
        "movable": True,
        "range": [0.1, 0.9],
        "constraints": ["sum:hospital/t/table"],
    },
    {
        "address": "hospital/beds/value",
        "value": 10.0,
        "type": "count",
        "unit": "none",
        "confidence": "High",
        "movable": False,
        "whyNot": "High confidence",
        "range": None,
        "constraints": [],
    },
]


def noise(seed: int) -> float:
    if seed in json.loads(os.environ.get("FAKE_BAD_SEEDS", "[]")):
        return 6.0
    return ((seed * 7919) % 13 - 6) / 40.0


def measures(values: dict[str, float], seed: int) -> dict[str, float]:
    a, b = values["hospital/a/value"], values["hospital/b/value"]
    x = values["hospital/t/table/x"]
    n = noise(seed)
    return {
        "m1": 10 * a + 2 * b + n,
        "m2": 5 * b + n / 2,
        "g": a * b,
        "s": 4 * x + n / 10,
        "cases": 100.0 if a < float(os.environ.get("FAKE_FEW_ABOVE", "99")) else 2.0,
    }


def run_set(args: list[str]) -> int:
    file = Path(args[0])
    runs_dir = Path(args[args.index("--runs-dir") + 1])
    index = Path(args[args.index("--index") + 1])
    spec = json.loads(file.read_text())
    values = {
        **DEFAULTS,
        **{k: float(v) for k, v in spec.get("overrides", {}).items() if k in DEFAULTS},
    }
    jitter = float(os.environ.get("FAKE_JITTER", "0"))
    if jitter:
        # Every setting changes the run, as in a simulator whose every draw moves: ``c`` then
        # moves m1 by noise alone, differently on each seed (decision 346).
        values["hospital/c/value"] = float(spec.get("overrides", {}).get("hospital/c/value", 1.0))
    key = hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:16]
    runs = []
    # A run that never ends (CHANGES_NEEDED 18.9): past this value of ``a``, a run hangs, or
    # reports the simulator's own limit, as the environment says.
    stuck_above = float(os.environ.get("FAKE_STUCK_ABOVE", "inf"))
    if values["hospital/a/value"] > stuck_above:
        with (runs_dir / "stuck.log").open("a") as log:
            log.write(f"{key}\n")
        if os.environ.get("FAKE_STUCK_HOW") == "hang":
            import time

            time.sleep(600)
        for seed in spec["seeds"]:
            runs.append(
                {
                    "seed": seed,
                    "status": "failed",
                    "error": "the warm-up did not finish within 3600 seconds",
                }
            )
        index.write_text(json.dumps({"runSet": spec, "build": "fake-1", "runs": runs}))
        return 0
    for seed in spec["seeds"]:
        where = runs_dir / key / f"seed-{seed}"
        status = "reused"
        if not (where / "fake.json").exists():
            where.mkdir(parents=True, exist_ok=True)
            found = measures(values, seed)
            if jitter:
                draw = int(hashlib.sha256(f"{key}:{seed}".encode()).hexdigest()[:8], 16)
                found["m1"] += jitter * (draw / 0xFFFFFFFF * 2 - 1)
            (where / "fake.json").write_text(
                json.dumps({"seed": seed, "values": values, "measures": found})
            )
            with (runs_dir / "runs.log").open("a") as log:
                log.write(f"{key} {seed}\n")
            status = "ran"
            stop_after = int(os.environ.get("FAKE_STOP_AFTER", "0"))
            if stop_after:
                count = len((runs_dir / "runs.log").read_text().splitlines())
                if count >= stop_after:
                    Path(os.environ["FAKE_STOP_FILE"]).write_text("stop")
        runs.append({"seed": seed, "status": status, "bundle": str(where)})
    index.write_text(json.dumps({"runSet": spec, "build": "fake-1", "runs": runs}))
    return 0


def main(argv: list[str]) -> int:
    if argv[:2] == ["run", "set"]:
        return run_set(argv[2:])
    if argv[:1] == ["build"]:
        print("fake-1")
        return 0
    if argv[:1] == ["content"]:
        rest = argv[3:] if argv[1] == "--content-dir" else argv[1:]
        content = Path(argv[2]) if argv[1] == "--content-dir" else Path("content")
        if rest[0] == "tunable":
            print(json.dumps(ROWS))
            return 0
        if rest[0] == "describe":
            folder = (
                content
                / {"hospital": "hospitals", "behaviour": "behaviours", "population": "populations"}[
                    rest[1]
                ]
                / rest[2]
            )
            text = (
                "".join(p.read_text() for p in sorted(folder.glob("*.yaml")))
                if folder.is_dir()
                else rest[2]
            )
            print(json.dumps({"hash": hashlib.sha256(text.encode()).hexdigest()}))
            return 0
        if rest[0] == "extend":
            kind, base, new = rest[1], rest[2], rest[3]
            moves = json.loads(Path(rest[rest.index("--moves") + 1]).read_text())
            out = Path(rest[rest.index("--out") + 1])
            out.mkdir(parents=True, exist_ok=True)
            calibration = rest[rest.index("--calibration") + 1]
            header = (
                "# SPDX-License-Identifier: Apache-2.0\n"
                f"# GENERATED by a calibration ({calibration})\n"
            )
            (out / "package.yaml").write_text(
                header + f"id: {new}\nkind: {kind}\nextends: {base}\n"
            )
            lines = "".join(f"- address: {a}\n  value: {v}\n" for a, v in sorted(moves.items()))
            (out / "parameters.yaml").write_text(header + "parameters:\n" + lines)
            print(
                json.dumps(
                    {
                        "package": new,
                        "folder": str(out),
                        "files": ["package.yaml", "parameters.yaml"],
                    }
                )
            )
            return 0
    print(f"fake simulator: unknown command {argv}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
