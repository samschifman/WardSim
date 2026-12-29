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


def world_with_a_waiting_patient(
    tmp_path: Path, unit: dict[str, Any] | None = None
) -> tuple[World, Triggers, str]:
    world = bench(
        tmp_path,
        {"u": unit or UNIT},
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


def _service_task(rid: str, service: str, patient: str) -> dict[str, Any]:
    return {
        "resourceType": "Task",
        "id": rid,
        "status": "requested",
        "intent": "order",
        "code": {
            "coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": service}]
        },
        "for": {"reference": f"Patient/{patient.replace('/', '-')}"},
    }


def test_a_task_for_a_service_nothing_answers_is_rejected_with_the_reason(tmp_path: Path) -> None:
    """WardLab request 3 (0.10.1): a Task asking for a service no unit answers for its patient is
    ended ``rejected``, saying why in plain words, so nobody waits on it. Nothing in the world
    changes; a Task with no service coding is still just a Task."""
    world, triggers, patient = world_with_a_waiting_patient(tmp_path)
    before = world.truth.dump()
    task = _service_task("t1", "s9", patient)
    triggers.record.put(task)
    assert triggers.apply(None, task, "agent-7") == ["rejected: nothing answers s9"]
    held = triggers.record.get("Task", "t1")
    assert held is not None and held["status"] == "rejected"
    assert held["statusReason"]["text"] == "No unit answers 's9' for a patient where this one lies."
    assert world.truth.dump() == before
    plain = {"resourceType": "Task", "id": "t2", "status": "requested", "for": task["for"]}
    triggers.record.put(plain)
    assert triggers.apply(None, plain, "agent-7") == []
    assert triggers.record.get("Task", "t2") == plain


def test_a_service_asked_for_once_at_a_time_is_rejected_while_it_is_open(tmp_path: Path) -> None:
    once = {"source": "request", "service": "s4", "chain": "look", "here_only": True, "once": True}
    look = {
        "chain": "look",
        "patient_comes": False,
        "steps": [{"step": "look", "who": ["r1"], "how_long": "param:ta"}],
    }
    unit = {
        **UNIT,
        "offers": [*UNIT["offers"], "s4"],
        "demand": [*UNIT["demand"], once],
        "chains": [*UNIT["chains"], look],
    }
    world, triggers, patient = world_with_a_waiting_patient(tmp_path, unit)
    first, second = (_service_task(rid, "s4", patient) for rid in ("t1", "t2"))
    for task in (first, second):
        triggers.record.put(task)
        triggers.apply(None, task, "agent-7")
    held = triggers.record.get("Task", "t2")
    assert held is not None and held["status"] == "rejected"
    assert held["statusReason"]["text"] == "'s4' is already open for this patient."
    assert triggers.record.get("Task", "t1")["status"] == "in-progress"  # type: ignore[index]


def test_a_task_whose_work_was_left_behind_is_cancelled_with_the_reason(tmp_path: Path) -> None:
    from wardsim_world import Request

    _, triggers, _ = world_with_a_waiting_patient(tmp_path)
    triggers.record.put({"resourceType": "Task", "id": "t3", "status": "in-progress"})
    left = Request(
        "request/x/1",
        service="s5",
        subject_kind="patient",
        subject="x",
        origin="Task/t3",
        outcome="cancelled:The patient left the unit before it was done.",
    )
    triggers._on_request_done(left)
    held = triggers.record.get("Task", "t3")
    assert held is not None and held["status"] == "cancelled"
    assert held["statusReason"] == {"text": "The patient left the unit before it was done."}


def test_what_a_tasks_work_produced_is_named_in_its_output_once(tmp_path: Path) -> None:
    """Decision 454 (0.10.1): when the set an agent's Task asked for is in the record, the Task
    names it in ``output`` — FHIR R4 lets an Observation's ``basedOn`` name no Task. Reported
    twice, nothing is named twice; reported for a Task the record does not hold, nothing is
    written."""
    _, triggers, _ = world_with_a_waiting_patient(tmp_path)
    triggers.record.put({"resourceType": "Task", "id": "t4", "status": "in-progress"})
    made = ["Observation/vs-c1", "Observation/vs-c1-news2"]
    triggers.documenter.produced_listeners[-1]("Task/t4", made)
    triggers.documenter.produced_listeners[-1]("Task/t4", made)
    held = triggers.record.get("Task", "t4")
    assert held is not None and held["output"] == [
        {"type": {"text": "Produced"}, "valueReference": {"reference": ref}} for ref in made
    ]
    triggers.documenter.produced_listeners[-1]("Task/missing", made)
    assert triggers.record.get("Task", "missing") is None
