# SPDX-License-Identifier: Apache-2.0
"""Hours and cover by day and night (part 2.5, M10)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.harness import RunLog, trial

from wardsim_plugins import default_registry

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0

FRONT = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "ask", "asks_for": [{"service": "s3"}]},
                {"step": "wait", "after": ["ask"], "waits_for": "s3"},
            ],
        }
    ],
}
LAB = {
    "offers": ["s3"],
    "roles": ["r5"],
    "demand": [{"source": "request", "service": "s3", "chain": "test"}],
    "chains": [
        {
            "chain": "test",
            "patient_comes": False,
            "steps": [{"step": "run", "who": ["r5"], "how_long": "param:t"}],
        }
    ],
}
WEEK = ["mon", "tue", "wed", "thu", "fri"]


def test_an_order_on_a_reduced_day_waits_longer_than_on_a_full_day(tmp_path: Path) -> None:
    def build(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        world = bench(
            root,
            {"front": FRONT, "lab": LAB},
            [
                {"id": "f", "definition": "front", "staff": {"r1": {"all": 1}}},
                {
                    "id": "lab",
                    "definition": "lab",
                    "staff": {"r5": {"weekdays": 2, "weekend": 1}},
                },
            ],
            [fixed("t", 20)],
            shifts={
                "all": {"start": "00:00", "end": "24:00"},
                "weekdays": {"start": "00:00", "end": "24:00", "days": WEEK},
                "weekend": {"start": "00:00", "end": "24:00", "days": ["sat", "sun"]},
            },
            per_day=110,
            seed=seed,
            sink=sink,
        )
        return world, sink

    runs = trial(build, seeds=range(2), until=7 * DAY, root=tmp_path)
    waits: dict[bool, list[float]] = {True: [], False: []}
    for log in runs:
        for entry in log.entries:
            after = entry.get("after") if entry.get("entityKind") == "step" else None
            if not after or not after["id"].endswith("/run") or after["status"] != "in_progress":
                continue
            if (entry.get("before") or {}).get("status") == "in_progress":
                continue
            weekend = int(after["ready_since"] // DAY) % 7 >= 5  # second zero is a Monday
            waits[weekend].append((entry["at"] - after["ready_since"]) / MIN)
    weekday = sum(waits[False]) / len(waits[False])
    weekend = sum(waits[True]) / len(waits[True])
    # Half the people at the weekend: the same orders wait far longer.
    assert weekend > 2 * weekday + 10, (weekend, weekday)


WARD = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "reserve",
                    "how_long": "zero",
                    "reserves": {"service": "s2", "kind": "bed"},
                }
            ],
        }
    ],
}
BEDS = {
    "offers": ["s2"],
    "roles": ["r1"],
    "places": [{"kind": "bed"}],
    "demand": [{"source": "request", "service": "s2", "chain": "stay"}],
    "chains": [
        {
            "chain": "stay",
            "steps": [
                {
                    "step": "in",
                    "who": ["r1"],
                    "where": "bed",
                    "how_long": "param:t",
                    "holds": {"acquire": ["place:bed"]},
                },
                {"step": "stay", "after": ["in"], "how_long": "param:twelve"},
                {
                    "step": "decide",
                    "who": ["r3"],
                    "who_from": {"r3": "team"},
                    "after": ["stay"],
                    "how_long": "param:t",
                    "can_wait": True,
                    "holds": {"release": ["place:bed"]},
                },
            ],
        }
    ],
}


def covered(root: Path, deferral: str) -> RunLog:
    sink = ListSink()
    world = bench(
        root,
        {"w": WARD, "b": BEDS, "team": {"roles": ["r3"]}},
        [
            {"id": "w", "definition": "w", "staff": {"r1": {"all": 1}}},
            {"id": "b", "definition": "b", "places": {"bed": 4}, "staff": {"r1": {"all": 2}}},
            {"id": "t", "definition": "team", "staff": {"r3": {"day": 1, "night": 1}}},
        ],
        [fixed("t", 10), fixed("twelve", 12 * 60)],
        shifts={
            "all": {"start": "00:00", "end": "24:00"},
            "day": {"start": "08:00", "end": "20:00"},
            "night": {"start": "20:00", "end": "08:00"},
        },
        behaviour=[
            {
                "name": "put-off-share",
                "kind": "setting",
                "keyed_by": "relation",
                "by_key": {"cover": {"value": 1.0}, "default": {"value": 0.0}},
                "traces_to": [],
                "confidence": "Assumed",
            },
            fixed("put-off-for", 10 * 60, "setting"),
        ],
        services=["s1", "s2"],
        hospital_extra={"teams": [{"team": "t", "service": "s2"}]},
        sink=sink,
        plugins=default_registry().resolve({"deferral": deferral}),
    )
    install_stop(world)
    run(world, 10 * HOUR)  # in the morning the patients come; their decisions fall at night
    for n in range(3):
        world.admit("door", n)
    run(world, 2 * DAY)
    return RunLog.from_sink(0, sink)


def test_under_cover_a_decision_that_can_wait_is_put_off_to_the_regular_team(
    tmp_path: Path,
) -> None:
    log = covered(tmp_path / "rate", "by_rate")
    put_off = log.events("put_off")
    assert len(put_off) == 3 and all(e["person"] == "t/r3/night-1" for e in put_off)
    assert all(e["reason"] == "put off: cover" for e in put_off)
    done = [
        e
        for e in log.entries
        if e.get("entityKind") == "step"
        and (e.get("after") or {}).get("id", "").endswith("/decide")
        and e["after"]["status"] == "in_progress"
    ]
    assert done and all(e["after"]["workers"] == ["t/r3/day-1"] for e in done)
    assert all(e["at"] >= DAY + 8 * HOUR for e in done)  # the regular, next morning
    # Not otherwise: with no deferral the cover does it at once.
    plain = covered(tmp_path / "plain", "default")
    assert not plain.events("put_off")
