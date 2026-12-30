# SPDX-License-Identifier: Apache-2.0
"""When a patient is expected to leave, written each day and wrong as often as content says (part 6,
stage C)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Patient
from wardsim_world.world import World

DAY, HOUR = 86400.0, 3600.0
OFTEN = {"exact": 0.5, "within": 0.8, "early": 0.5}


def number(name: str, value: float) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "event_rate",
        "value": {"dist": "fixed", "value": value},
        "traces_to": ["X"],
        "confidence": "Assumed",
    }


def table(name: str, value: float) -> dict[str, Any]:
    return {**number(name, 0), "value": {"dist": "table", "table": {"0": value, "3": value}}}


def world(root: Path, *, share: float = 1.0, exact: float = 1.0) -> tuple[World, ListSink]:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "lie", "how_long": "param:weeks"}]}],
        "foretells": {
            "at": "param:ten",
            "share": "param:portion",
            "exact": "param:exact",
            "within_a_day": "param:within",
            "beyond": "param:beyond",
            "early": "param:early",
            "documents_as": "expected",
        },
        "templates": {"expected": {"resource": "Observation", "id": "e-{case}", "body": {}}},
    }
    sink = ListSink()
    w = bench(
        root,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 1}}}],
        [
            fixed("weeks", 60 * 24 * 60),
            {
                **number("ten", 0),
                "kind": "hours",
                "value": {"dist": "hours", "start": "10:00", "end": "11:00"},
            },
            number("portion", share),
            table("exact", exact),
            table("within", max(exact, OFTEN["within"])),
            table("beyond", 1.0),
            table("early", OFTEN["early"]),
        ],
        services=["s1"],
        sources=[],
        sink=sink,
    )
    install_stop(w)
    return w, sink


def told(sink: ListSink) -> list[tuple[int, int]]:
    return [
        (int(e.payload["days"]), int(e.payload["by_nature"]))
        for e in sink.entries
        if e.payload.get("event") == "expected_to_leave"
    ]


def patients(w: World, many: int, leaving: float) -> None:
    for n in range(many):
        who = w.admit("door", n)
        patient = w.truth.require(Patient, who)
        w._set(patient, clinical={**patient.clinical, "care_until": leaving})


def test_it_is_right_when_content_says_it_always_is(tmp_path: Path) -> None:
    w, sink = world(tmp_path)
    patients(w, 3, 5.5 * DAY)
    run(w, 3 * DAY)
    assert told(sink) == [(d, d) for d in (5, 4, 3) for _ in range(3)]


def test_it_is_wrong_as_often_as_content_says_and_never_before_today(tmp_path: Path) -> None:
    w, sink = world(tmp_path, exact=OFTEN["exact"])
    patients(w, 200, 4.5 * DAY)
    run(w, 5 * DAY)
    said = told(sink)
    assert len(said) == 1000
    right = sum(a == b for a, b in said) / len(said)
    near = sum(abs(a - b) <= 1 for a, b in said) / len(said)
    assert right == pytest.approx(OFTEN["exact"], abs=0.05)
    assert near == pytest.approx(OFTEN["within"], abs=0.05)
    assert min(a for a, _ in said) >= 0


def test_only_as_many_have_one_as_content_says(tmp_path: Path) -> None:
    w, sink = world(tmp_path, share=0.0)
    patients(w, 3, 5.5 * DAY)
    run(w, 2 * DAY)
    assert told(sink) == []
