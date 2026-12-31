# SPDX-License-Identifier: Apache-2.0
# ruff: noqa: E501
"""H129, checks 1, 3 and 4: the wards' doctors by the hour, what hidden trouble there is and when it was acted
on, and how long a ward patient has nobody named in the record.

    uv run python docs/findings/part6/scripts/results_before.py <index.json>... [--json out]

Read from the runs' logs alone. The names are the reference hospital's.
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
TEAMS = ("medicine-team-1", "surgery-team-1")
MINE = {
    "take-up",
    "review",
    "ward-round",
    "see-result",
    "discharge-order",
    "discharge-review",
    "result-told",
}
#: Work that may begin at any hour: what is on the list at night.
ANY_HOUR = {"take-up", "review", "discharge-review", "result-told"}
EVENTS = {"episode_began", "effect", "effect_none", "measured", "unplanned_critical_care", "came_to_harm_assumed",
          "review_asked", "review_not_asked", "review_made", "call_made", "call_not_made", "taken_up", "team_assigned",
          "point", "left_hospital", "consequence_stays"}  # fmt: skip
WANTED = ('"entityKind":"person"', '"entityKind":"step"', '"event":"')


def q(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))] if ordered else float("nan")


def night(second: float) -> bool:
    hour = second / HOUR % 24
    return hour >= 19 or hour < 7


def read(bundle: str) -> dict[str, Any]:
    root = Path(bundle)
    identity = json.loads((root / "identity.json").read_text())
    lo, hi = identity["measuredFrom"], identity["measuredTo"]
    people: dict[str, dict[str, Any]] = {}
    since: dict[str, float] = {}
    busy: dict[str, list[float]] = {t: [0.0] * 24 for t in TEAMS}
    there: dict[str, list[float]] = {t: [0.0] * 24 for t in TEAMS}
    by_work: Counter[str] = Counter()
    steps: dict[str, dict[str, Any]] = {}
    events: dict[str, list[tuple[float, dict[str, Any]]]] = defaultdict(list)

    def spend(person: dict[str, Any], a: float, b: float) -> None:
        if not person["on_shift"] and person["status"] == "free":
            return
        team, a = person["unit"], max(a, lo)
        step = (person.get("step") or "").rsplit("/", 1)[-1]
        while a < b:
            hour = int(a // HOUR) % 24
            end = min(b, (a // HOUR + 1) * HOUR)
            there[team][hour] += end - a
            if person["status"] != "free":
                busy[team][hour] += end - a
                by_work[f"{team}|{step or person['status']}"] += end - a
            a = end

    for name in ("opening.ndjson", "log.ndjson"):
        with (root / name).open() as lines:
            for line in lines:
                if '"kind":"truth"' not in line or not any(w in line for w in WANTED):
                    continue
                entry = json.loads(line)
                p, t = entry["payload"], float(entry["simTime"])
                kind, after = p.get("entityKind"), p.get("after")
                if kind == "person" and after and after["unit"] in TEAMS:
                    pid = after["id"]
                    if pid in people and t > lo:
                        spend(people[pid], since[pid], t)
                    people[pid], since[pid] = after, t
                elif kind == "step" and after and after["name"] in MINE:
                    steps[after["id"]] = after
                elif p.get("event") in EVENTS:
                    events[p["event"]].append((t, p))
    for pid, person in people.items():
        spend(person, since[pid], hi)

    # Reviews: from being asked for to the doctor beginning.
    waits: dict[str, list[float]] = defaultdict(list)
    behind: Counter[str] = Counter()
    work = [s for s in steps.values() if s.get("started") is not None and s.get("workers")]
    for s in steps.values():
        if s["name"] not in ("review", "take-up") or s.get("ready_since") is None:
            continue
        ready = s["ready_since"]
        if not lo <= ready < hi:
            continue
        until = s["started"] if s.get("started") is not None else hi
        if s["status"] == "cancelled" and s.get("started") is None:
            continue
        ward4 = "medical-ward-4" in s["unit"]
        waits[f"{s['name']}|{'night' if night(ready) else 'day'}"].append((until - ready) / HOUR)
        if s["name"] == "review" and not ward4 and s.get("workers"):
            who = s["workers"][0]
            for o in work:
                if (
                    o["workers"][0] == who
                    and o["started"] <= ready < (o.get("finished") or hi)
                    and o is not s
                ):
                    behind[o["name"]] += 1
                    break
            else:
                behind["nothing, or not in hand"] += 1
    # The list: work ready and not begun, on the hour, that could begin at that hour.
    lists: dict[str, list[list[int]]] = {t: [[] for _ in range(24)] for t in TEAMS}
    at = lo
    waiting = [
        s for s in steps.values() if s["name"] in ANY_HOUR and s.get("ready_since") is not None
    ]
    while at < hi:
        n = sum(
            1 for s in waiting
            if s["ready_since"] <= at < (s["started"] if s.get("started") is not None
                                         else (s.get("finished") or hi))
            and "surg" not in s["unit"]
        )  # fmt: skip
        lists["medicine-team-1"][int(at // HOUR) % 24].append(n)
        at += HOUR

    # Trouble: each episode that can end in intensive care, what the score said, and when somebody acted.
    scores: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for t, p in events["measured"]:
        if "score" in p:
            scores[p["subject"]].append((t, float(p["score"])))
    acts: dict[str, list[tuple[float, str, str]]] = defaultdict(list)
    for t, p in events["effect"]:
        acts[p["subject"]].append((t, p["effect"], p["episode"]))
    went = {p["subject"]: t for t, p in events["unplanned_critical_care"]}
    trouble = []
    for t, p in events["episode_began"]:
        if t < lo:
            continue
        who = p["subject"]
        five = next((at for at, s in scores[who] if at >= t and s >= 5), None)
        act = next((at for at, _e, ep in acts[who] if at >= t and ep == p["episode"]), None)
        icu = went.get(who)
        icu = icu if icu is not None and icu >= t else None
        last = [s for at, s in scores[who] if icu is not None and at <= icu]
        trouble.append(
            {
                "kind": p["episode"], "unit": p["unit"], "at": t, "left": (hi - t) / HOUR,
                "to_five": (five - t) / HOUR if five else None,
                "to_act": (act - t) / HOUR if act else None,
                "to_icu": (icu - t) / HOUR if icu else None,
                "last_score": last[-1] if last else None,
                "max_before_act": max([s for at, s in scores[who]
                                       if t <= at <= (act or icu or hi)], default=None),
            }
        )  # fmt: skip

    # Nobody named: on a ward, and not yet taken up.
    admitted = {
        p["subject"]: t for t, p in reversed(events["point"]) if p["point"] == "admitted-to-ward"
    }
    taken = {p["subject"]: t for t, p in events["taken_up"]}
    unnamed = [
        max(0.0, (taken.get(s, hi) - t) / HOUR)
        for s, t in admitted.items()
        if t >= lo and t < hi - 12 * HOUR
    ]
    reviews = {
        "asked": len(events["review_asked"]), "made": len(events["review_made"]),
        "calls": len(events["call_made"]), "calls_not_made": len(events["call_not_made"]),
    }  # fmt: skip
    return {
        "seed": identity.get("seed"), "days": (hi - lo) / DAY, "busy": busy, "there": there, "by_work": dict(by_work),
        "waits": dict(waits), "behind": dict(behind), "lists": lists, "trouble": trouble,
        "unnamed": unnamed, "reviews": reviews,
    }  # fmt: skip


def report(name: str, runs: list[dict[str, Any]]) -> None:
    print(f"\n## {name}: {len(runs)} seeds")
    for team in TEAMS:
        for label, hours in (
            ("day 07-19", range(7, 19)),
            ("night 19-07", [*range(19, 24), *range(7)]),
        ):
            shares = [
                sum(r["busy"][team][h] for h in hours)
                / max(1.0, sum(r["there"][team][h] for h in hours))
                for r in runs
            ]
            print(
                f"{team} {label}: busy {st.mean(shares):.2f} of time there  {[round(s, 2) for s in shares]}"
            )
    print(
        "medicine, busy by hour:",
        [
            round(
                st.mean(r["busy"][TEAMS[0]][h] / max(1.0, r["there"][TEAMS[0]][h]) for r in runs), 2
            )
            for h in range(24)
        ],
    )
    print(
        "medicine, list by hour:",
        [round(st.mean(st.mean(r["lists"][TEAMS[0]][h]) for r in runs), 1) for h in range(24)],
    )
    print(
        "medicine, longest list by seed:", [max(max(x) for x in r["lists"][TEAMS[0]]) for r in runs]
    )
    total: Counter[str] = Counter()
    for r in runs:
        total.update(r["by_work"])
    print(
        "hours a week by work:",
        {k: round(v / HOUR / len(runs), 1) for k, v in total.most_common(14)},
    )
    for key in ("review|day", "review|night", "take-up|day", "take-up|night"):
        each = [r["waits"].get(key, []) for r in runs]
        flat = [w for e in each for w in e]
        print(
            f"wait, {key}: n {len(flat)}  median {q(flat, 0.5):.2f} h  p90 {q(flat, 0.9):.2f}  max {max(flat):.1f}; medians {[round(q(e, 0.5), 2) for e in each]}"
        )
    b: Counter[str] = Counter()
    for r in runs:
        b.update(r["behind"])
    print("what the doctor who came was doing when it was asked:", dict(b))
    print("reviews and calls:", {k: [r["reviews"][k] for r in runs] for k in runs[0]["reviews"]})
    print(
        f"no doctor named, hours after reaching the ward: median {st.median([u for r in runs for u in r['unnamed']]):.1f}, p90 {q([u for r in runs for u in r['unnamed']], 0.9):.1f}"
    )
    kinds: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in runs:
        for t in r["trouble"]:
            kinds[t["kind"]].append(t)
    print("trouble | a week | hours to a score of 5 | to an act | moved | last score under 5")
    for kind, each in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
        five = [t["to_five"] for t in each if t["to_five"] is not None]
        act = [t["to_act"] for t in each if t["to_act"] is not None]
        icu = [t for t in each if t["to_icu"] is not None]
        low = [t for t in icu if t["last_score"] is not None and t["last_score"] < 5]
        print(
            f"{kind} | {len(each) / len(runs):.1f} | {q(five, 0.5):.1f} ({len(five)}/{len(each)}) | {q(act, 0.5):.1f} ({len(act)}) | {len(icu)} | {len(low)}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("index", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    out = {}
    for path in args.index:
        index = json.loads(path.read_text())
        with ProcessPoolExecutor(5) as pool:
            runs = list(pool.map(read, [r["bundle"] for r in index["runs"]]))
        out[path.stem] = runs
        report(path.stem, runs)
    if args.json:
        args.json.write_text(json.dumps(out))


if __name__ == "__main__":
    main()
