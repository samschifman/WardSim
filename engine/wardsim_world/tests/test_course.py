# SPDX-License-Identifier: Apache-2.0
"""A condition that changes; a signal that may not be answered (part 2.5, M9). An invented ward
where a share of patients worsen, observed every two hours, with a responder to call."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.harness import RunLog, gaps, occurrences, trial

from wardsim_plugins import default_registry

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0


def number(name: str, value: float, kind: str = "setting", **keyed: float) -> dict[str, Any]:
    if keyed:
        return {
            "name": name,
            "kind": kind,
            "keyed_by": "when",
            "by_key": {k: {"value": v} for k, v in keyed.items()},
            "traces_to": [],
            "confidence": "Assumed",
        }
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": value},
        "traces_to": [],
        "confidence": "Assumed",
    }


def ward(*, course: bool = True, lapse: bool = False) -> dict[str, Any]:
    return {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "stay", "how_long": "param:stay"}]}],
        "dues": [
            {
                "due": "observe",
                "who": "r1",
                "every": "param:two-hourly",
                "how_long": "param:five",
                "observes": True,
                "documents_as": "observation",
                "visibility": 1,
                **({"lapses_after": "param:half-hour"} if lapse else {}),
            },
            {
                "due": "other",
                "who": "r1",
                "every": "param:hourly",
                "how_long": "param:five",
                "visibility": 2,
            },
        ],
        "calls": {
            "level": 4.0,
            "service": "s3",
            "worry_level": 3.0,
            "day": "param:day-hours",
            "consequence": "param:harm",
            "consequence_is": "came_to_harm",
        },
        "templates": {"observation": {"resourceType": "Observation", "status": "final"}},
    }


RESPONDER = {
    "offers": ["s3"],
    "roles": ["r5"],
    "demand": [{"source": "request", "service": "s3", "chain": "respond"}],
    "chains": [
        {
            "chain": "respond",
            "patient_comes": False,
            "steps": [
                {"step": "attend", "who": ["r5"], "how_long": "param:twenty", "treats": "hold"}
            ],
        }
    ],
}

COURSE = {"worsen": "param:worsen", "onset": "param:onset", "rate": "param:rate"}


def hospital(
    root: Path,
    seed: int,
    sink: ListSink,
    *,
    course: bool = True,
    nurses: dict[str, int] | None = None,
    calling: str = "default",
    upkeep: str = "default",
    lapse: bool = False,
    behaviour: list[Any] | None = None,
) -> Any:
    staff = {shift: n for shift, n in (nurses or {"always": 4}).items()}
    return bench(
        root,
        {"w": ward(lapse=lapse), "rrt": RESPONDER},
        [
            {"id": "w1", "definition": "w", "staff": {"r1": staff}},
            {"id": "rrt", "definition": "rrt", "staff": {"r5": {"always": 2}}},
        ],
        [
            fixed("stay", 30 * 60),
            fixed("two-hourly", 120),
            fixed("hourly", 60),
            fixed("half-hour", 30),
            fixed("five", 5),
            fixed("twenty", 20),
            {
                "name": "day-hours",
                "kind": "hours",
                "value": {"dist": "hours", "start": "08:00", "end": "20:00"},
                "traces_to": [],
                "confidence": "Assumed",
            },
            number("harm", 0.05, "event_rate"),
        ],
        shifts={
            "always": {"start": "00:00", "end": "24:00"},
            "day": {"start": "08:00", "end": "20:00"},
            "night": {"start": "20:00", "end": "08:00"},
        },
        behaviour=[number("due-lapse-load", 0.5), *(behaviour or [])],
        population_parameters=[
            number("worsen", 0.5, "share"),
            {
                "name": "onset",
                "kind": "clinical_duration",
                "value": {"dist": "uniform", "low": 2, "high": 20, "unit": "hours"},
                "traces_to": [],
                "confidence": "Assumed",
            },
            number("rate", 1.0, "share"),
        ],
        journey_extra={"course": COURSE} if course else None,
        per_day=24,
        seed=seed,
        sink=sink,
        plugins=default_registry().resolve({"calling": calling, "upkeep": upkeep}),
    )


def runs(
    tmp_path: Path, seeds: range = range(4), until: float = 3 * DAY, **kw: Any
) -> list[RunLog]:
    def make(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        return hospital(root, seed, sink, **kw), sink

    return trial(make, seeds=seeds, until=until, root=tmp_path)


def onset_to_record(logs: list[RunLog]) -> list[float]:
    """Hours from the true onset of worsening to the record first showing the calling level."""
    return [g / HOUR for g in gaps(logs, "worsening", "trigger", end_where={"why": "number"})]


def test_a_patient_who_worsens_is_found_at_the_next_observation_and_later_when_they_lapse(
    tmp_path: Path,
) -> None:
    kept = runs(tmp_path / "kept")
    for log in kept:
        observed = {(e["subject"], e["at"]) for e in log.events("observed")}
        for trigger in log.events("trigger"):
            assert (trigger["subject"], trigger["at"]) in observed  # found only by looking
    found = onset_to_record(kept)
    assert found and all(g >= 4 - 1e-6 for g in found)  # it crosses at four hours
    assert sum(found) / len(found) < 6  # and is seen at the next look, two-hourly
    # Overloaded, the ward's queue grows all run: two days are enough to show it.
    lapsing = runs(
        tmp_path / "lapse",
        range(3),
        until=2 * DAY,
        nurses={"always": 1},
        upkeep="least_visible",
        lapse=True,
    )
    assert occurrences(lapsing, "due_lapsed", due="observe").occurred
    late = onset_to_record(lapsing)
    # Found later, or not at all before they leave.
    share_kept = len(found) / occurrences(kept, "worsening").total
    share_lapsing = len(late) / occurrences(lapsing, "worsening").total
    assert share_lapsing < share_kept, (share_lapsing, share_kept)
    if late:
        assert sum(late) / len(late) > sum(found) / len(found), (late, found)


def test_with_calls_at_once_every_trigger_is_answered_and_with_misses_harm_rises(
    tmp_path: Path,
) -> None:
    prompt = runs(tmp_path / "prompt")
    triggers = occurrences(prompt, "trigger", why="number").total
    assert triggers > 10
    made, treated = occurrences(prompt, "call_made").total, occurrences(prompt, "treated").total
    assert made == triggers and 0 <= made - treated <= len(prompt)  # the last may be on its way
    slow = runs(
        tmp_path / "slow",
        calling="by_rate",
        behaviour=[
            number("call-miss-share", 0, default=0.5),
            {
                "name": "call-delay",
                "kind": "response_delay",
                "value": {"dist": "fixed", "value": 2, "unit": "hours"},
                "traces_to": [],
                "confidence": "Assumed",
            },
        ],
    )
    assert occurrences(slow, "call_not_made").occurred
    t_prompt = gaps(prompt, "trigger", "treated")
    t_slow = gaps(slow, "trigger", "treated")
    assert sum(t_slow) / len(t_slow) > sum(t_prompt) / len(t_prompt) + HOUR
    harmed_prompt = occurrences(prompt, "came_to_harm").total
    harmed_slow = occurrences(slow, "came_to_harm").total
    assert harmed_slow > harmed_prompt, (harmed_slow, harmed_prompt)


def test_at_night_with_fewer_staff_and_fewer_calls_the_same_patients_fare_worse(
    tmp_path: Path,
) -> None:
    logs = runs(
        tmp_path,
        range(6),
        nurses={"day": 3, "night": 1},
        calling="by_rate",
        upkeep="least_visible",
        lapse=True,
        behaviour=[number("call-miss-share", 0, day=0.1, night=0.5, default=0.1)],
    )

    def harm_share(night: bool) -> float:
        """Of patients whose worsening truly began at night (or by day), the share harmed."""
        harmed = began = 0
        for log in logs:
            hurt = {e["subject"] for e in log.events("came_to_harm")}
            for onset in log.events("worsening"):
                hour = (onset["at"] % DAY) / HOUR
                if (hour < 8 or hour >= 20) == night:
                    began += 1
                    harmed += onset["subject"] in hurt
        return harmed / max(1, began)

    assert harm_share(True) > harm_share(False), (harm_share(True), harm_share(False))


def test_with_no_course_nothing_is_seen_to_change(tmp_path: Path) -> None:
    logs = runs(tmp_path, range(1), course=False)
    assert not occurrences(logs, "observed").occurred
    assert not occurrences(logs, "worsening").occurred
    assert not occurrences(logs, "trigger").occurred


def setting(name: str, value: float, kind: str = "setting") -> dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": value},
        "traces_to": [],
        "confidence": "Assumed",
    }


COURSE_POP = [
    setting("worsen", 1.0, "share"),
    {
        "name": "onset",
        "kind": "clinical_duration",
        "value": {"dist": "fixed", "value": 1, "unit": "hours"},
        "traces_to": [],
        "confidence": "Assumed",
    },
    setting("rate", 1.0, "share"),
]


def test_worsening_begun_in_a_unit_with_no_calling_rule_crosses_in_the_next(
    tmp_path: Path,
) -> None:
    front = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "wait", "how_long": "param:three"}]}],
    }
    ward = {
        "offers": ["s2"],
        "roles": ["r1"],
        "demand": [{"source": "request", "service": "s2", "chain": "stay"}],
        "chains": [{"chain": "stay", "steps": [{"step": "stay", "how_long": "param:day"}]}],
        "calls": {"level": 4.0, "service": "s3", "consequence": "param:harm"},
    }
    sink = ListSink()
    world = bench(
        tmp_path,
        {"f": front, "w": ward},
        [
            {"id": "f1", "definition": "f", "staff": {"r1": {"always": 1}}},
            {"id": "w1", "definition": "w", "staff": {"r1": {"always": 1}}},
        ],
        [
            fixed("three", 3 * 60),
            fixed("day", 24 * 60),
            fixed("respond", 30, "stand_in_time"),
            setting("harm", 0.0, "event_rate"),
        ],
        stand_ins=[{"service": "s3", "time": "param:respond"}],
        services=["s1", "s2"],
        population_parameters=COURSE_POP,
        journey_extra={
            "course": {"worsen": "param:worsen", "onset": "param:onset", "rate": "param:rate"}
        },
        sink=sink,
    )
    install_stop(world)
    subject = world.admit("door", 0)
    run(world, 8 * HOUR)
    log = RunLog.from_sink(0, sink)
    onset = log.first("worsening", subject=subject)
    assert onset is not None and onset["unit"] == "f1"  # began where no rule calls
    crossed = log.first("level_crossed", subject=subject)
    assert crossed is not None and crossed["unit"] == "w1"
    assert abs(crossed["at"] - 5 * HOUR) < 1  # onset at 1h, four levels at one an hour
