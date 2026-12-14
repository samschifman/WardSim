# SPDX-License-Identifier: Apache-2.0
"""Loops that may never close; things needed to finish; outside parties; documents (M6)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.harness import RunLog, gaps, occurrences, trial, unclosed

from wardsim_plugins import default_registry
from wardsim_world import StepState

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0
TEMPLATES = {
    "open-item": {"resourceType": "Task", "status": "requested"},
    "closed-item": {"resourceType": "Task", "status": "completed"},
}


def setting(name: str, value: float, keyed: dict[str, float] | None = None) -> dict[str, Any]:
    if keyed is not None:
        return {
            "name": name,
            "kind": "setting",
            "keyed_by": "becomes",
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


def world_of(
    root: Path,
    seed: int,
    steps: list[dict[str, Any]],
    *,
    closing: str = "default",
    knowing: str = "default",
    behaviour: list[Any] | None = None,
    staff: dict[str, Any] | None = None,
    shifts: dict[str, Any] | None = None,
    stand_ins: list[dict[str, Any]] | None = None,
    per_day: float = 24,
    sink: ListSink | None = None,
) -> Any:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": steps}],
        "templates": TEMPLATES,
    }
    return bench(
        root,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": staff or {"r1": {"always": 2}}}],
        [
            fixed("t", 5),
            fixed("stay", 6 * 60),
            fixed("hour", 60, "stand_in_time"),
            fixed("slow", 3 * 60, "stand_in_time"),
            {
                "name": "office",
                "kind": "hours",
                "value": {
                    "dist": "hours",
                    "days": ["mon", "tue", "wed", "thu", "fri"],
                    "start": "09:00",
                    "end": "17:00",
                },
                "traces_to": [],
                "confidence": "Assumed",
            },
        ],
        stand_ins=stand_ins
        or [
            {"service": "s3", "time": "param:hour"},
            {"service": "s4", "time": "param:hour"},
            {"service": "s5", "time": "param:hour"},
            {"service": "s6", "time": "param:hour"},
        ],
        shifts=shifts,
        behaviour=behaviour or [],
        per_day=per_day,
        seed=seed,
        sink=sink,
        plugins=default_registry().resolve({"closing": closing, "knowing": knowing}),
    )


def logs_of(
    tmp_path: Path, seeds: range, steps: list[Any], until: float = 2 * DAY, **kw: Any
) -> list[RunLog]:
    def make(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        return world_of(root, seed, steps, sink=sink, **kw), sink

    return trial(make, seeds=seeds, until=until, root=tmp_path)


def follow_up(becomes: str, **extra: Any) -> dict[str, Any]:
    return {
        "intention": "follow-up",
        "becomes": becomes,
        "documents_as": "open-item",
        "closes_as": "closed-item",
        **extra,
    }


def chain(intention: dict[str, Any], *, reader: bool) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = [
        {"step": "see", "who": ["r1"], "how_long": "param:t", "intends": [intention]},
        {"step": "stay", "after": ["see"], "how_long": "param:stay"},
    ]
    if reader:
        steps.append({"step": "visit", "who": ["r1"], "after": ["stay"], "how_long": "param:t"})
    return steps


def test_an_unowned_line_stays_open_unless_a_reader_acts_and_a_task_is_done(
    tmp_path: Path,
) -> None:
    nobody_reads = logs_of(tmp_path / "a", range(2), chain(follow_up("line"), reader=False))
    intended = occurrences(nobody_reads, "intended").total
    assert intended > 20 and not occurrences(nobody_reads, "closed").occurred
    assert unclosed(nobody_reads, "intended", "closed", key="intention") == intended
    # The same intention made a task with an owner is worked, and closed.
    task = logs_of(tmp_path / "b", range(2), chain(follow_up("task", service="s3"), reader=False))
    closed = occurrences(task, "closed", how="task")
    assert closed.total == occurrences(task, "intended").total - unclosed(
        task, "intended", "closed", key="intention"
    )
    assert closed.total > 20
    # With a reader who acts on what they read three times in ten, about three in ten close.
    read = logs_of(
        tmp_path / "c",
        range(4),
        chain(follow_up("line"), reader=True),
        closing="by_rate",
        behaviour=[setting("intention-close-share", 0, {"line": 0.3, "default": 1.0})],
    )
    made = occurrences(read, "intended").total
    shut = occurrences(read, "closed", how="read").total
    assert abs(shut / made - 0.3) < 0.1, (shut, made)


def test_a_result_returning_after_its_asker_has_gone_is_seen_late_or_never(tmp_path: Path) -> None:
    result = {"intention": "look-at-result", "becomes": "message", "role": "r1"}
    steps = [
        {
            "step": "ask",
            "who": ["r1"],
            "how_long": "param:t",
            "asks_for": [{"service": "s3", "result": result}],
        },
        {"step": "stay", "after": ["ask"], "how_long": "param:stay"},
    ]
    kw: dict[str, Any] = {
        "staff": {"r1": {"day": 1}},
        "shifts": {"day": {"start": "08:00", "end": "16:00"}},
        "stand_ins": [{"service": "s3", "time": "param:slow"}],
        "knowing": "imperfect",
    }
    waits = logs_of(tmp_path / "wait", range(3), steps, **kw)
    away = occurrences(waits, "not_there", why="off_shift", rule="wait")
    assert away.occurred
    late = [
        g
        for log in waits
        for g in gaps(
            [log], "sent", "closed", key="intention", start_where={"intention": away_ids([log])}
        )
    ]
    assert late and min(late) > HOUR  # seen only when they are back
    lost = logs_of(
        tmp_path / "lost", range(3), steps, behaviour=[setting("misaddressed-lost", 1)], **kw
    )
    gone = occurrences(lost, "not_there", why="off_shift", rule="lost")
    assert gone.occurred
    for log in lost:
        never = {e["intention"] for e in log.events("not_there", rule="lost")}
        assert not any(e["intention"] in never for e in log.events("closed"))


def away_ids(logs: list[RunLog]) -> Any:
    ids = {e["intention"] for log in logs for e in log.events("not_there") if e.get("intention")}
    return lambda value: value in ids


def finish_time(tmp_path: Path, steps: list[dict[str, Any]]) -> float:
    world = world_of(tmp_path, 1, steps, per_day=0)
    install_stop(world)
    subject = world.admit("door", 0)
    run(world, DAY)
    return world.truth.require(StepState, f"case/{subject}/1/finish").started or -1.0


def test_four_things_got_one_after_another_finish_later_than_got_together(tmp_path: Path) -> None:
    services = ["s3", "s4", "s5", "s6"]
    together = [
        {"step": "ask", "asks_for": [{"service": s} for s in services]},
        {"step": "finish", "after": ["ask"], "needs": [{"service": s} for s in services]},
    ]
    one_by_one: list[dict[str, Any]] = []
    last: list[str] = []
    for n, service in enumerate(services):
        one_by_one.append({"step": f"get-{n}", "after": last, "asks_for": [{"service": service}]})
        one_by_one.append({"step": f"got-{n}", "after": [f"get-{n}"], "waits_for": service})
        last = [f"got-{n}"]
    one_by_one.append({"step": "finish", "after": last})
    assert finish_time(tmp_path / "t", together) == HOUR
    assert finish_time(tmp_path / "o", one_by_one) == 4 * HOUR


def test_a_need_that_can_wait_lets_the_step_go_and_becomes_an_intention(tmp_path: Path) -> None:
    steps = [
        {"step": "ask", "asks_for": [{"service": "s3"}]},
        {
            "step": "finish",
            "after": ["ask"],
            "needs": [{"service": "s3", "later": True, "then": follow_up("line")}],
        },
    ]
    world = world_of(tmp_path, 1, steps, per_day=0)
    install_stop(world)
    subject = world.admit("door", 0)
    run(world, DAY)
    assert world.truth.require(StepState, f"case/{subject}/1/finish").started == 0.0


def test_an_outside_party_that_answers_only_in_working_hours_holds_a_step_over_a_night(
    tmp_path: Path,
) -> None:
    steps = [
        {"step": "wait-a-day", "how_long": "param:stay"},
        {"step": "wait-more", "after": ["wait-a-day"], "how_long": "param:stay"},
        {"step": "wait-again", "after": ["wait-more"], "how_long": "param:stay"},
        {"step": "ask", "after": ["wait-again"], "asks_for": [{"service": "s3"}]},
        {"step": "finish", "after": ["ask"], "waits_for": "s3"},
    ]
    office = [{"service": "s3", "time": "param:hour", "hours": "param:office"}]
    world = world_of(tmp_path, 1, steps, per_day=0, stand_ins=office)
    install_stop(world)
    subject = world.admit("door", 0)  # Monday midnight; asks at 18:00 on Monday
    run(world, 2 * DAY)
    started = world.truth.require(StepState, f"case/{subject}/1/finish").started
    assert started == DAY + 9 * HOUR  # held over the night until the office opens


def test_every_open_intention_can_be_found_in_the_record(tmp_path: Path) -> None:
    logs = logs_of(
        tmp_path,
        range(1),
        chain(follow_up("line"), reader=True),
        closing="by_rate",
        behaviour=[setting("intention-close-share", 0, {"line": 0.5, "default": 1.0})],
    )
    log = logs[0]
    opened = {e["intention"] for e in log.events("intended")}
    written = {e["intention"] for e in log.events("documents", template="open-item")}
    assert opened and opened == written
    closed = {e["intention"] for e in log.events("closed")}
    assert closed == {e["intention"] for e in log.events("documents", template="closed-item")}
    # So what the record shows as open is exactly what is open.
    assert opened - closed
