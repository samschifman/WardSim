# SPDX-License-Identifier: Apache-2.0
"""Triggers: a location on an Encounter answers a placement (phase H15)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_engine.triggers import Triggers
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_record import Documenter, RecordView
from wardsim_world import Place, StepState, World

START = datetime(2027, 3, 1, tzinfo=UTC)

UNIT = {
    "offers": ["s1"],
    "roles": ["r1"],
    "places": [{"kind": "room"}],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {
                    "step": "settle",
                    "who": ["r1"],
                    "where": "room",
                    "how_long": "param:ta",
                    "holds": {"acquire": ["place:room"]},
                },
                {"step": "go", "after": ["settle"], "holds": {"release": ["place:room"]}},
            ],
        }
    ],
}


def world_with_a_waiting_patient(tmp_path: Path) -> tuple[World, Triggers, str]:
    world = bench(
        tmp_path,
        {"u": UNIT},
        [{"id": "u1", "definition": "u", "places": {"room": 3}, "staff": {"r1": {"always": 1}}}],
        [fixed("ta", 10)],
        build=False,
    )
    install_stop(world)
    record = RecordView()
    documenter = Documenter(world, record, lambda s: START + timedelta(seconds=s))
    triggers = Triggers(world, documenter, record)
    world.build()
    # Nobody is at work, so the patient who arrives waits for a room.
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r1"})
    patient = world.admit("door", 0)
    run(world, 60.0)
    assert world.truth.require(StepState, f"case/{patient}/1/settle").status == "ready"
    return world, triggers, patient


def encounter(patient: str, room: str, status: str) -> dict[str, Any]:
    return {
        "resourceType": "Encounter",
        "id": "enc-1",
        "status": "arrived",
        "subject": {"reference": f"Patient/{patient.replace('/', '-')}"},
        "location": [{"location": {"reference": f"Location/{room}"}, "status": status}],
    }


def test_a_reserved_location_on_an_encounter_answers_a_placement(tmp_path: Path) -> None:
    world, triggers, patient = world_with_a_waiting_patient(tmp_path)
    effects = triggers.apply(None, encounter(patient, "u1-room-3", "reserved"), "agent-7")
    assert effects == [f"assigned u1/room-3 to {patient}"]
    room = world.truth.require(Place, "u1/room-3")
    assert room.status == "held" and room.owner == f"case/{patient}/1"
    # When someone is back at work, the patient is settled in the room the agent chose — not the
    # first free one.
    world.apply_change({"change": "staff_return", "unit": "u1", "role": "r1"})
    assert world.truth.require(StepState, f"case/{patient}/1/settle").place == "u1/room-3"
    assert world.truth.require(Place, "u1/room-1").status == "free"


def test_a_location_that_is_not_planned_or_reserved_or_was_already_there_does_nothing(
    tmp_path: Path,
) -> None:
    world, triggers, patient = world_with_a_waiting_patient(tmp_path)
    assert triggers.apply(None, encounter(patient, "u1-room-2", "active"), "agent-7") == []
    planned = encounter(patient, "u1-room-2", "planned")
    assert triggers.apply(None, planned, "agent-7") == [f"assigned u1/room-2 to {patient}"]
    assert triggers.apply(planned, planned, "agent-7") == []  # written again unchanged: no effect
    # A patient with nothing waiting, an unknown room, an unknown patient: stored, no effect.
    assert triggers.apply(None, encounter("p/door/99", "u1-room-1", "reserved"), "agent-7") == []
    assert triggers.apply(None, encounter(patient, "no-such-room", "reserved"), "agent-7") == []
    assert world.truth.require(Place, "u1/room-1").status == "free"


def test_writes_that_match_no_trigger_have_no_effect(tmp_path: Path) -> None:
    world, triggers, _ = world_with_a_waiting_patient(tmp_path)
    before = world.truth.dump()
    assert (
        triggers.apply(None, {"resourceType": "Observation", "id": "o", "status": "final"}, "a")
        == []
    )
    assert (
        triggers.apply(None, {"resourceType": "Task", "id": "t", "status": "requested"}, "a") == []
    )
    nobody = {
        "resourceType": "Communication",
        "id": "c",
        "recipient": [{"reference": "Practitioner/x"}],
    }
    assert triggers.apply(None, nobody, "a") == []
    assert world.truth.dump() == before
