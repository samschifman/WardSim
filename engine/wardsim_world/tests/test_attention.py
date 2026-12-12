# SPDX-License-Identifier: Apache-2.0
"""What a message costs the one who gets it (part 2.5, M11)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed
from wardsim_world.harness import RunLog, occurrences, trial

from wardsim_plugins import default_registry

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0


def setting(name: str, value: float, **keyed: float) -> dict[str, Any]:
    if keyed:
        return {
            "name": name,
            "kind": "setting",
            "keyed_by": "how",
            "by_key": {k: {"value": v} for k, v in keyed.items()},
            "traces_to": [],
            "confidence": "Assumed",
        }
    return {
        "name": name,
        "kind": "setting",
        "value": {"dist": "fixed", "value": value},
        "traces_to": [],
        "confidence": "Assumed",
    }


WORK = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [{"chain": "c", "steps": [{"step": "work", "who": ["r1"], "how_long": "param:t"}]}],
}
COSTLY = [
    fixed("message-read-time", 1, "setting"),
    setting("load-threshold", 2),
    setting("load-slowing", 0.1),
]


def worker(
    root: Path,
    seed: int,
    sink: ListSink,
    *,
    attention: str,
    per_hour: int,
    behaviour: list[Any],
) -> Any:
    world = bench(
        root,
        {"u": WORK},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}}}],
        [fixed("t", 20)],
        behaviour=behaviour,
        per_day=30,
        seed=seed,
        sink=sink,
        plugins=default_registry().resolve({"attention": attention}),
    )
    world.clock.register_handler(
        "test.message",
        lambda payload: world.deliver_message(
            "u1/r1/always-1", f"m{payload['n']}", sender="someone", text="a word"
        ),
    )
    if per_hour:
        for n in range(int(DAY / HOUR * per_hour)):
            world.clock.schedule_event(n * HOUR / per_hour, "test.message", {"n": n})
    return world


def logs(tmp_path: Path, **kw: Any) -> list[RunLog]:
    def make(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        return worker(root, seed, sink, **kw), sink

    return trial(make, seeds=range(3), until=DAY, root=tmp_path)


def work_minutes(runs: list[RunLog]) -> list[float]:
    found = []
    for log in runs:
        for entry in log.entries:
            after = entry.get("after") if entry.get("entityKind") == "step" else None
            if after and after["status"] == "done" and after["id"].endswith("/work"):
                found.append((after["finished"] - after["started"]) / MIN)
    return found


def test_a_person_sent_many_messages_does_their_work_more_slowly(tmp_path: Path) -> None:
    quiet = work_minutes(logs(tmp_path / "quiet", attention="costly", per_hour=0, behaviour=COSTLY))
    busy_logs = logs(tmp_path / "busy", attention="costly", per_hour=10, behaviour=COSTLY)
    busy = work_minutes(busy_logs)
    assert all(abs(m - 20) < 1e-6 for m in quiet)
    assert sum(busy) / len(busy) > 25, sum(busy) / len(busy)
    reads = occurrences(busy_logs, "message_read")
    assert reads.total >= 3 * 240 and all(e["load"] >= 1 for e in reads.examples)


def test_with_load_cost_zero_and_everything_acted_on_runs_equal_those_before(
    tmp_path: Path,
) -> None:
    before = logs(tmp_path / "before", attention="default", per_hour=10, behaviour=[])
    free = logs(tmp_path / "free", attention="costly", per_hour=10, behaviour=[])
    assert work_minutes(before) == work_minutes(free)


SEND = {
    "offers": ["s1"],
    "roles": ["r1", "r2"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "ask",
                    "who": ["r1"],
                    "how_long": "param:t",
                    "intends": [{"intention": "please", "becomes": "message", "role": "r2"}],
                },
                {"step": "stay", "after": ["ask"], "how_long": "param:t"},
            ],
        }
    ],
}


def requests(tmp_path: Path, by: str) -> list[RunLog]:
    unit = {**SEND, "chains": [dict(SEND["chains"][0])]}
    unit["chains"][0]["steps"] = [dict(s) for s in SEND["chains"][0]["steps"]]
    unit["chains"][0]["steps"][0]["intends"] = [
        {"intention": "please", "becomes": "message", "role": "r2", "by": by}
    ]

    def make(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        world = bench(
            root,
            {"u": unit},
            [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}, "r2": {"always": 1}}}],
            [fixed("t", 10)],
            behaviour=[
                fixed("message-read-time", 2, "setting"),
                fixed("direct-contact-time", 6, "setting"),
                setting("act-share", 0, message=0.5, direct=0.9, default=1.0),
            ],
            per_day=40,
            seed=seed,
            sink=sink,
            plugins=default_registry().resolve({"attention": "costly"}),
        )
        return world, sink

    return trial(make, seeds=range(3), until=2 * DAY, root=tmp_path)


def test_a_request_is_acted_on_more_often_by_direct_contact_and_costs_more_time(
    tmp_path: Path,
) -> None:
    message = requests(tmp_path / "message", "message")
    direct = requests(tmp_path / "direct", "direct")

    def closed_share(runs: list[RunLog]) -> float:
        return occurrences(runs, "closed").total / occurrences(runs, "intended").total

    assert closed_share(direct) > closed_share(message) + 0.25
    assert abs(closed_share(message) - 0.5) < 0.12
    per_message = [e["seconds"] for log in message for e in log.events("message_read")]
    per_contact = [e["seconds"] for log in direct for e in log.events("direct_contact")]
    assert per_contact and min(per_contact) > max(per_message)
