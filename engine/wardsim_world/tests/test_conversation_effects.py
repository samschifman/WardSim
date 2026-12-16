# SPDX-License-Identifier: Apache-2.0
"""A check and a sign-off change something; a message can interrupt the step in hand (H39)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Case, Patient, Place, StepState, World

MIN, HOUR = 60.0, 3600.0
START = datetime(2027, 3, 1, tzinfo=UTC)

UNIT = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "see",
                    "who": ["r1"],
                    "where": "nook",
                    "how_long": "param:ta",
                    "holds": {"acquire": ["place:nook"]},
                },
                {
                    "step": "leave",
                    "who": ["r1"],
                    "after": ["see"],
                    "how_long": "param:tb",
                    "needs_sign_off": "leave",
                    "holds": {"release": ["place:nook"]},
                },
            ],
        }
    ],
    "conversation": [
        {"ask": "check", "of": ["r1"], "about": {"place": "nook", "field": "status"}},
        {"ask": "sign_off", "of": ["r1"], "for": "leave"},
    ],
}


def block(tmp_path: Path, **plugins: str) -> dict[str, Any]:
    sink = ListSink()
    kernel = Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink,
    )
    behaviour = [
        {
            "name": "record-gap-share",
            "kind": "divergence_rate",
            "value": {"dist": "fixed", "value": 1.0, "unit": "share"},
            "traces_to": [],
            "confidence": "Assumed",
        }
    ]
    world = bench(
        tmp_path,
        {"u": UNIT},
        [{"id": "u1", "definition": "u", "places": {"nook": 2}, "staff": {"r1": {"always": 2}}}],
        [fixed("ta", 10), fixed("tb", 60)],
        kernel=kernel,
        behaviour=behaviour,
        build=False,
        plugins=default_registry().resolve(plugins),
    )
    view = RecordView()
    documenter = Documenter(world, view, lambda s: START + timedelta(seconds=s))
    documenter.write_static()
    world.build()
    install_stop(world)
    return {"world": world, "view": view, "documenter": documenter, "sink": sink}


def ask(world: World, person: str, purpose: str, **about: str) -> None:
    world.deliver_message(
        person, f"message/{purpose}", sender="agent-1", purpose=purpose, about=about
    )


def test_a_step_that_needs_a_sign_off_waits_for_one_and_goes_once_given(tmp_path: Path) -> None:
    made = block(tmp_path)
    world, sink = made["world"], made["sink"]
    patient = world.admit("door", 0)
    run(world, HOUR)
    case = world.truth.query(Case, subject=patient)[0]
    assert world.truth.require(StepState, f"{case.id}/leave").status == "ready"
    waits = [e.payload for e in sink.entries if e.payload.get("event") == "waiting_for"]
    assert waits and waits[0]["why"] == "sign_off" and waits[0]["what"] == "leave"
    ask(world, "u1/r1/always-1", "ask_sign_off", subject=patient, **{"for": "leave"})
    run(world, 4 * HOUR)
    case = world.truth.require(Case, case.id)
    assert case.signed_off == {"leave": "u1/r1/always-1"}
    assert world.truth.require(StepState, f"{case.id}/leave").status == "done"


def test_a_check_puts_the_record_right_about_the_thing_checked(tmp_path: Path) -> None:
    made = block(tmp_path, documentation="imperfect")
    world, view, documenter = made["world"], made["view"], made["documenter"]
    world.admit("door", 0)
    run(world, 30 * MIN)
    # With every change a gap, the record still shows the nook free.
    assert world.truth.require(Place, "u1/nook-1").status == "held"
    assert view.get("Location", "u1-nook-1")["operationalStatus"]["code"] == "U"  # type: ignore[index]
    assert any(d["entity"] == "u1/nook-1" and d["kind"] == "gap" for d in documenter.divergence())
    ask(world, "u1/r1/always-2", "ask_check", subject="u1/nook-1")
    run(world, 2 * HOUR)
    location = view.get("Location", "u1-nook-1")
    held = world.truth.require(Place, "u1/nook-1").status == "held"
    assert location is not None and (location["operationalStatus"]["code"] == "O") == held
    assert not [d for d in documenter.divergence() if d["entity"] == "u1/nook-1"]


def test_with_the_interrupting_rule_a_sign_off_request_stops_the_step_in_hand(
    tmp_path: Path,
) -> None:
    made = block(tmp_path, response="interrupting")
    world, sink = made["world"], made["sink"]
    world.admit("door", 0)
    run(world, 5 * MIN)  # someone is in the middle of seeing the patient
    busy = next(
        p
        for p in ("u1/r1/always-1", "u1/r1/always-2")
        if world.truth.require(StepState, "case/p/door/0/1/see").workers == (p,)
    )
    ask(world, busy, "ask_sign_off", subject="p/door/0", **{"for": "leave"})
    step = world.truth.require(StepState, "case/p/door/0/1/see")
    assert step.status in ("queued", "in_progress")  # taken up again, by them or another
    notes = [e.payload for e in sink.entries if e.payload.get("event") == "interrupted_by_message"]
    assert notes and notes[0]["person"] == busy
    run(world, 3 * HOUR)
    assert world.truth.require(StepState, "case/p/door/0/1/see").status == "done"


def test_by_default_a_message_interrupts_nothing(tmp_path: Path) -> None:
    made = block(tmp_path)
    world, sink = made["world"], made["sink"]
    world.admit("door", 0)
    run(world, 5 * MIN)
    busy = world.truth.require(StepState, "case/p/door/0/1/see").workers[0]
    ask(world, busy, "ask_sign_off", subject="p/door/0", **{"for": "leave"})
    assert not [e for e in sink.entries if e.payload.get("event") == "interrupted_by_message"]


def kernel(sink: ListSink | None = None) -> Kernel:
    return Kernel(
        1,
        clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
        wall=FakeWall(),
        sink=sink or ListSink(),
    )


MOVING = {
    "near": {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:ta"}]}],
    },
    "far": {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "nook"}],
        "demand": [{"source": "request", "service": "s2", "chain": "c2"}],
        "chains": [
            {
                "chain": "c2",
                "steps": [{"step": "b", "who": ["r2"], "where": "nook", "how_long": "param:tb"}],
            }
        ],
    },
    "movers": {"roles": ["r3"]},
}


USING = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "nook"}],
    "equipment": [{"kind": "gizmo", "name": "Gizmo {n}"}],
    "demand": [{"source": "request", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "a",
                    "who": ["r1"],
                    "where": "nook",
                    "with_what": ["gizmo"],
                    "how_long": "param:t",
                }
            ],
        }
    ],
}


def test_an_interrupted_step_leaves_no_place_or_device_held_for_ever(tmp_path: Path) -> None:
    from wardsim_world import Equipment, Place

    world = bench(
        tmp_path,
        {"u": USING},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 2},
                "staff": {"r1": {"always": 1}},
                "equipment": {"gizmo": 2},
            }
        ],
        [fixed("t", 10)],
        kernel=kernel(),
    )
    install_stop(world)
    case = world.start_case("u1", "c", "patient", "x")
    run(world, 4 * MIN)
    assert world.interrupt(f"{case}/a") is True
    run(world, HOUR)
    assert all(p.status == "free" for p in world.truth.query(Place, unit="u1"))
    assert all(e.status == "free" for e in world.truth.query(Equipment, unit="u1"))


RESERVING = {
    "near": {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "find",
                        "who": ["r1"],
                        "reserves": {"service": "s2", "kind": "nook"},
                        "how_long": "param:ta",
                    }
                ],
            }
        ],
    },
    "far": MOVING["far"],
}


def test_an_interrupted_step_that_reserves_restarts_and_keeps_its_reservation(
    tmp_path: Path,
) -> None:
    from wardsim_world import Case, Place, StepState

    world = bench(
        tmp_path,
        RESERVING,
        [
            {"id": "n1", "definition": "near", "staff": {"r1": {"always": 1}}},
            {
                "id": "f1",
                "definition": "far",
                "places": {"nook": 2},
                "staff": {"r2": {"always": 1}},
            },
        ],
        [fixed("ta", 10), fixed("tb", 20)],
        kernel=kernel(),
        services=["s1"],
    )
    install_stop(world)
    patient = world.admit("door", 0)
    run(world, 4 * MIN)
    case = next(c for c in world.truth.all(Case) if c.unit == "n1")
    assert world.interrupt(f"{case.id}/find") is True
    run(world, 9 * MIN)  # restarted, still with the one place it reserved
    reserved = [p for p in world.truth.query(Place, unit="f1") if p.status == "held"]
    assert len(reserved) == 1 and world.truth.require(Patient, patient).reserved == reserved[0].id
    run(world, HOUR)
    assert world.truth.require(StepState, f"{case.id}/find").finished == 10 * MIN
