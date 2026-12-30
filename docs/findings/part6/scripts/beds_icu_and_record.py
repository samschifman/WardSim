# SPDX-License-Identifier: Apache-2.0
"""H118 checks 4 and 5: who got each intensive-care bed while others waited for one, and what the
record said of a bed kept for someone and of a free bed being cleaned.

    uv run python docs/findings/part6/scripts/beds_icu_and_record.py <bundle>...
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

HOUR = 3600.0


def read(bundle: str) -> list[str]:
    identity = json.loads((Path(bundle) / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    stays: dict[str, dict[str, Any]] = {}
    searches: dict[str, dict[str, Any]] = {}
    beds: dict[str, dict[str, Any]] = {}
    statuses: dict[str, tuple[str, str]] = {}
    said: Counter[tuple[str, str]] = Counter()
    given: list[tuple[str, float]] = []
    had: set[str] = set()

    def truth(b: dict[str, Any]) -> str:
        if (b.get("owner") or "").startswith("reserved:"):
            return "kept for someone"
        if b["status"] == "held":
            return "a patient in it"
        return "free, clean" if b["state"] == "clean" else f"free, {b['state']}"

    for name in ("opening.ndjson", "log.ndjson"):
        for line in (Path(bundle) / name).open():
            if '"entityKind":"place"' in line or '"entityKind":"request"' in line:
                e = json.loads(line)
                p, t = e["payload"], float(e.get("simTime", 0.0))
                a = p.get("after")
                if not a:
                    continue
                if p["entityKind"] == "request":
                    if a["service"] == "critical-care-stay":
                        stays[p["entityId"]] = a
                    elif a["service"] == "critical-care-bed-placement":
                        searches[p["entityId"]] = a
                elif a.get("place_kind") in ("bed", "icu-bed"):
                    pid = p["entityId"]
                    beds[pid] = a
                    if a["place_kind"] != "icu-bed":
                        continue
                    owner = str(a.get("owner") or "")
                    if a["status"] != "held" or owner in had:
                        continue
                    had.add(owner)
                    who = owner.removeprefix("reserved:").removeprefix("case/")
                    who = who if owner.startswith("reserved:") else who.rsplit("/", 1)[0]
                    if who in had or who in beds:
                        continue  # the one it was kept for has come; or it is being cleaned
                    had.add(who)
                    if not lo < t <= hi:
                        continue
                    ed = [
                        r
                        for r in searches.values()
                        if r["status"] != "done" and r["subject"] not in had
                    ]
                    ward = [
                        r
                        for r in stays.values()
                        if not r.get("closed")
                        and not str(r.get("from_unit")).startswith("ed-")
                        and r["subject"] not in had
                    ]
                    route = "emergency" if owner.startswith("reserved:") else "ward"
                    waits = [t - r["opened"] for r in (ward if route == "emergency" else ed)]
                    given.append((route, max(waits, default=0.0)))
            elif '"kind":"record"' in line and '"operationalStatus"' in line:
                e = json.loads(line)
                r = e["payload"].get("resource") or {}
                code = (r.get("operationalStatus") or {}).get("code")
                pid = next((b for b in beds if b.replace("/", "-") == r.get("id")), None)
                if code and pid:
                    statuses[pid] = (code, truth(beds[pid]))
                    said[code, truth(beds[pid])] += 1
    contested = [g for g in given if g[1] > 0.25 * HOUR]
    out = [bundle.split("/")[-2], f"  intensive-care beds given in the week: {len(given)}"]
    for route, other in (("emergency", "ward"), ("ward", "emergency")):
        mine = [g for g in given if g[0] == route]
        over = [g for g in contested if g[0] == route]
        longest = max((g[1] for g in over), default=0.0) / HOUR
        out.append(
            f"  to one from the {route}: {len(mine)}; while one from the {other} had waited "
            f"over a quarter hour: {len(over)} (longest such wait {longest:.1f} h)"
        )
    out += [f"  record {c}: {t}: {n}" for (c, t), n in sorted(said.items())]
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as pool:
        for lines in pool.map(read, sys.argv[1:]):
            print("\n".join(lines))
