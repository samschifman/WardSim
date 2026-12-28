# SPDX-License-Identifier: Apache-2.0
"""H99 check 4: from a Task an attached system wrote to its request, its case, its steps and the
people's time, and whether the writer's identity is recovered.

    uv run python docs/findings/part6/scripts/who_asked.py <bundle>
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def main(bundle: Path) -> None:
    writes: dict[int, tuple[str, list[str]]] = {}  # seq -> identity, resources written
    requests: dict[str, dict] = {}  # request id -> what is known
    cases: dict[str, str] = {}  # case -> request
    steps: Counter[str] = Counter()
    seconds: Counter[str] = Counter()
    cause_on: Counter[str] = Counter()
    begun: dict[str, tuple[float, str]] = {}
    with (bundle / "log.ndjson").open() as lines:
        for line in lines:
            e = json.loads(line)
            p = e.get("payload") or {}
            t, kind = e["simTime"], p.get("entityKind")
            if e["kind"] == "agent_request" and p.get("kind") == "write":
                made = [f"{c['type']}/{c['id']}" for c in p["changes"]]
                writes[e["seq"]] = (e["actor"], made)
                continue
            if e.get("cause") in writes:
                cause_on[f"{e['kind']}:{p.get('event') or kind or p.get('resourceType')}"] += 1
            after = p.get("after") or {}
            if kind == "request" and p.get("change") == "create" and after.get("origin"):
                origin, writer = after["origin"], writes.get(e.get("cause") or -1)
                by_origin = next((w for w, made in writes.values() if origin in made), None)
                requests[p["entityId"]] = {
                    "origin": origin,
                    "service": after["service"],
                    "opened": t,
                    "by cause": writer[0] if writer else None,
                    "by origin": by_origin,
                    "entry": e["actor"],
                }
            elif kind == "case" and after.get("request") in requests:
                cases[p["entityId"]] = after["request"]
            elif kind == "step" and after.get("case") in cases:
                sid, owner = p["entityId"], str(after.get("owner"))
                steps[f"cause on the entry: {e.get('cause') is not None}"] += 1
                if after.get("status") == "in_progress":
                    begun.setdefault(sid, (after.get("started") or t, owner))
                elif after.get("status") == "done" and sid in begun:
                    began, owner = begun.pop(sid)
                    request = requests[cases[after["case"]]]
                    request.setdefault("steps", []).append((after["name"], owner, began, t))
                    seconds[request["service"]] += t - began
    print("writes", len(writes), Counter(w for w, _ in writes.values()))
    print("entries that carry a write's seq as cause", dict(cause_on))
    print("requests with an origin", len(requests))
    for how in ("by cause", "by origin", "entry"):
        print(" identity", how, Counter(r[how] for r in requests.values()))
    print("requests with a finished step", sum("steps" in r for r in requests.values()))
    print("step entries of those cases", dict(steps))
    print("seconds of work", {k: round(v) for k, v in seconds.items()})
    for rid, r in list(requests.items())[:2]:
        print(json.dumps({"request": rid, **r}, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
