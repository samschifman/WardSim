# SPDX-License-Identifier: Apache-2.0
"""Triggers: a location on an Encounter answers a placement (phase H15)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_engine.triggers import Triggers
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_record import Documenter, RecordView, base
from wardsim_world import Place, Request, StepState, World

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


def a_task(name: str, service: str, patient: str, **more: Any) -> dict[str, Any]:
    return {
        "resourceType": "Task",
        "id": name,
        "status": "requested",
        "intent": "order",
        "code": {"coding": [{"system": base.CS_SERVICE, "code": service}]},
        "for": {"reference": f"Patient/{patient}"},
        **more,
    }


def test_what_is_asked_about_a_place_is_answered_on_its_task(tmp_path: Path) -> None:
    """Part 6, stage C: a time a request is wanted until, and each refusal, by way of a Task."""

    def act(chain: str, **placing: Any) -> dict[str, Any]:
        step = {"step": chain, "who": ["r2"], "how_long": "param:two", "placing": placing}
        return {"chain": chain, "patient_comes": False, "steps": [step]}

    wanted = {"service": "s1", "kind": "slot", "state": "clean", "one_each": True}
    find = {"step": "find", "who": ["r2"], "how_long": "param:two", "reserves": wanted}
    stay = {"step": "lie", "how_long": "param:long", "holds": {"acquire": ["place:slot"]}}
    units = {
        "home": {
            "offers": ["s1"],
            "places": [{"kind": "slot", "states": ["clean", "dirty"]}],
            "demand": [{"source": "request", "service": "s1", "chain": "live"}],
            "chains": [{"chain": "live", "steps": [stay]}],
        },
        "office": {
            "offers": ["s2", "s3", "s4"],
            "roles": ["r2"],
            "demand": [
                {"source": "request", "service": s, "chain": c}
                for s, c in (("s2", "find"), ("s3", "keep"), ("s4", "first"))
            ],
            "chains": [
                {"chain": "find", "patient_comes": False, "steps": [find]},
                act("keep", act="keeps", services=["s2"], longest="param:long"),
                act("first", act="first", services=["s2"]),
            ],
        },
        "front": {
            "offers": ["s5"],
            "demand": [{"source": "arrival", "service": "s5", "chain": "wait"}],
            "chains": [{"chain": "wait", "steps": [{"step": "wait", "how_long": "param:long"}]}],
        },
    }
    world = bench(
        tmp_path,
        units,
        [
            {"id": "a", "definition": "home", "places": {"slot": 1}},
            {"id": "o", "definition": "office", "staff": {"r2": {"always": 1}}},
            {"id": "f", "definition": "front"},
        ],
        [fixed("two", 2), fixed("long", 2880)],
        services=["s5"],
        sources=[],
        build=False,
    )
    install_stop(world)
    record = RecordView()
    documenter = Documenter(world, record, lambda s: START + timedelta(seconds=s))
    triggers = Triggers(world, documenter, record, lambda at: (at - START).total_seconds())
    world.build()
    world._set(world.truth.require(Place, "a/slot-1"), status="held")
    patient = world.admit("door", 0).replace("/", "-")
    run(world, 60.0)

    def write(name: str, service: str, **more: Any) -> None:
        resource = a_task(name, service, patient, **more)
        record.merge(resource, "agent-7")
        triggers.apply(None, resource, "agent-7")

    def answer(name: str) -> tuple[str, str]:
        task = record.get("Task", name) or {}
        return str(task["status"]), str((task.get("statusReason") or {}).get("text", ""))

    write("t1", "s4")
    run(world, 600.0)
    assert answer("t1") == ("rejected", "No request for a place is open for this patient.")
    write("t2", "s2")
    write("t3", "s2")
    assert answer("t3") == ("rejected", "A request for a place is open for this patient already.")
    where = {"location": {"reference": "Location/a-slot-1"}}
    end = (START + timedelta(hours=1)).isoformat()
    write("t4", "s3", restriction={"period": {"end": end}}, **where)
    run(world, 1200.0)
    assert answer("t4")[0] == "completed"
    [search] = [r for r in world.truth.all(Request) if r.service == "s2"]
    assert search.terms["until"] == 3600.0 and search.terms["place"] == "a/slot-1"
    late = (START + timedelta(minutes=1)).isoformat()
    write("t5", "s3", restriction={"period": {"end": late}}, **where)
    run(world, 1800.0)
    assert answer("t5") == ("rejected", "The time it was wanted until has passed.")
