# SPDX-License-Identifier: Apache-2.0
"""H99 check 1: which episodes and notes of concern are the same in both arms of a seed.

    uv run python docs/findings/part6/scripts/across_arms.py <baseline.index.json> <test.index.json>

Reads the two run-set indexes' bundles and nothing else. An episode is matched by patient and
kind (a patient has each kind once), a note of concern by patient and by moment.
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

EPS = 1e-6  # seconds: "the same to the second" is far looser than this


def bundles(index: Path) -> dict[int, Path]:
    found = json.loads(index.read_text())
    return {r["seed"]: Path(r["bundle"]) for r in found["runs"] if r.get("bundle")}


def read(bundle: Path) -> dict[str, Any]:
    """Episodes begun, notes, looks, when each patient left and what each still had to come."""
    out: dict[str, Any] = {
        "episodes": {},
        "notes": [],
        "looks": Counter(),
        "asked": Counter(),
        "left": {},
        "pending": {},
        "patients": set(),
        "drawn": {},
    }
    wanted = ('"episode_began"', '"concern"', '"measured"', '"departed"', '"entityKind":"patient"')
    for name in ("opening.ndjson", "log.ndjson"):
        with (bundle / name).open() as lines:
            for line in lines:
                if '"kind":"truth"' not in line or not any(w in line for w in wanted):
                    continue
                entry = json.loads(line)
                p, t = entry["payload"], entry["simTime"]
                event, who = p.get("event"), p.get("subject")
                if event == "episode_began":
                    out["episodes"][(who, p["episode"])] = (t, p["begins"])
                elif event == "concern":
                    out["notes"].append((who, t))
                elif event == "measured":
                    out["looks"][who] += 1
                    out["asked"][who] += p.get("why") == "asked"
                elif event == "departed":
                    out["left"][p["patient"]] = t
                elif p.get("entityKind") == "patient" and p.get("after"):
                    a = p["after"]
                    out["patients"].add(a["id"])
                    for kind, at in ((a.get("clinical") or {}).get("pending") or {}).items():
                        out["pending"].setdefault((a["id"], kind), at)
                    for e in (a.get("clinical") or {}).get("episodes") or ():
                        shape = {"pace": e.get("pace"), **(e.get("sizes") or {})}
                        out["drawn"].setdefault((a["id"], e["kind"]), shape)
    return out


def close(x: dict[str, float], y: dict[str, float]) -> bool:
    """Equal but for the last digits of a float: a baseline is made on the host and its test in a
    container, whose mathematics libraries round differently in the last place."""
    return x.keys() == y.keys() and all(math.isclose(x[k], y[k], rel_tol=1e-9) for k in x)


def why_absent(key: tuple[str, str], at: float, other: dict[str, Any]) -> str:
    who, _kind = key
    if who not in other["patients"]:
        return "patient not there at all"
    left = other["left"].get(who)
    if left is not None and left <= at:
        return "had left the hospital by the onset"
    return "other"


def main(base: Path, test: Path) -> None:
    a_all, b_all = bundles(base), bundles(test)
    total: Counter[tuple[str, str]] = Counter()
    by_kind: Counter[tuple[str, str, str]] = Counter()
    moved: list[float] = []
    notes: Counter[str] = Counter()
    drawn: Counter[str] = Counter()
    for seed in sorted(set(a_all) & set(b_all)):
        a, b = read(a_all[seed]), read(b_all[seed])
        print(
            f"seed {seed}: patients {len(a['patients'])}/{len(b['patients'])}, only in one "
            f"{len(a['patients'] ^ b['patients'])}; looks {sum(a['looks'].values())}/"
            f"{sum(b['looks'].values())}, asked {sum(a['asked'].values())}/"
            f"{sum(b['asked'].values())}; notes {len(a['notes'])}/{len(b['notes'])}"
        )
        for key in sorted(set(a["episodes"]) | set(b["episodes"])):
            x, y = a["episodes"].get(key), b["episodes"].get(key)
            begins = (x or y)[1]
            if x and y:
                same = close(a["drawn"][key], b["drawn"][key])
                drawn["same size and pace" if same else "different size or pace"] += 1
                if abs(x[0] - y[0]) <= EPS:
                    what = "same"
                else:
                    what = "moved"
                    moved.append(abs(x[0] - y[0]) / 3600)
                    print("  moved", key, begins, x[0], y[0])
            else:
                at, _ = x or y
                why = why_absent(key, at, b if x else a)
                what = f"one arm only: {why}"
                print("  ", "baseline" if x else "test", "only", key, begins, round(at), why)
            total[(begins, what)] += 1
            by_kind[(begins, key[1], what)] += 1
        na, nb = Counter(a["notes"]), Counter(b["notes"])
        notes["baseline"] += len(a["notes"])
        notes["test"] += len(b["notes"])
        notes["same patient and moment"] += sum((na & nb).values())
        pa, pb = {w for w, _ in a["notes"]}, {w for w, _ in b["notes"]}
        notes["patients in both"] += len(pa & pb)
        notes["patients in baseline only"] += len(pa - pb)
        notes["patients in test only"] += len(pb - pa)
    print("\nepisodes", *(f"{k}: {n}" for k, n in sorted(total.items())), sep="\n  ")
    print("by kind", *(f"{k}: {n}" for k, n in sorted(by_kind.items())), sep="\n  ")
    print("drawn, of those in both arms", dict(drawn))
    print("hours moved", [round(m, 2) for m in sorted(moved)])
    print("notes of concern", dict(notes))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
