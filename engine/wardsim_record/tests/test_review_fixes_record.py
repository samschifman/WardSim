# SPDX-License-Identifier: Apache-2.0
"""Defects found by the reviews of part 2, in the record (CHANGES_NEEDED §9, §10)."""

from __future__ import annotations

from wardsim_fhir.client import transaction_versions

from wardsim_kernel import Kernel
from wardsim_record import MemoryBackend, RecordView, RecordWriter


def thing(value: str) -> dict[str, object]:
    return {"resourceType": "Task", "id": "t1", "status": value}


def test_e14_an_agents_update_after_two_local_edits_in_one_instant_is_taken_in() -> None:
    view, backend = RecordView(), MemoryBackend()
    writer = RecordWriter(view, backend, Kernel(1).recorder)
    view.put(thing("requested"))
    view.put(thing("accepted"))  # two edits here, one write there
    writer.flush(0.0)
    assert backend.versions[("Task", "t1")] == 1 and view.server_version("Task", "t1") == 1
    # A server that counts otherwise is believed.
    view.acknowledge("Task", "t1", 1)
    # The agent's update is the server's version 2: a change, not a duplicate.
    assert view.fold_in(thing("in-progress"), 2) is True
    assert view.get("Task", "t1") == thing("in-progress")
    assert view.fold_in(thing("in-progress"), 2) is False  # the same version twice: once


def test_e14_the_log_carries_the_version_the_server_gave() -> None:
    kernel = Kernel(1)
    view, backend = RecordView(), MemoryBackend()
    writer = RecordWriter(view, backend, kernel.recorder)
    view.put(thing("requested"))
    view.put(thing("accepted"))
    writer.flush(0.0)
    view.put(thing("completed"))
    writer.flush(1.0)
    entries = [e for e in kernel.recorder.tail() if e.payload.get("resourceType") == "Task"]
    assert [e.payload["version"] for e in entries] == [1, 2]


def test_e14_versions_are_read_from_a_transaction_response() -> None:
    sent = [thing("a"), {"resourceType": "Patient", "id": "p1"}]
    answer = [
        {"response": {"status": "200 OK", "etag": 'W/"4"'}},
        {"response": {"status": "201 Created", "location": "Patient/p1/_history/1"}},
    ]
    assert transaction_versions(sent, answer) == {("Task", "t1"): 4, ("Patient", "p1"): 1}


def test_a14_an_older_version_arriving_after_a_newer_one_is_not_taken_in() -> None:
    view = RecordView()
    assert view.fold_in(thing("v3"), 3) is True
    assert view.fold_in(thing("v2"), 2) is False
    assert view.get("Task", "t1") == thing("v3")


def test_e14_a_server_that_gives_another_version_is_believed() -> None:
    class Counting(MemoryBackend):
        def write(self, bundles):  # type: ignore[no-untyped-def]
            super().write(bundles)
            return {("Task", "t1"): 7}

    view = RecordView()
    writer = RecordWriter(view, Counting(), Kernel(1).recorder)
    view.put(thing("requested"))
    writer.flush(0.0)
    assert view.server_version("Task", "t1") == 7
    assert view.fold_in(thing("accepted"), 7) is False and view.fold_in(thing("x"), 8) is True


def test_a12_a_brace_in_a_content_name_is_written_as_it_is(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from datetime import UTC, datetime, timedelta

    from wardsim_world.bench import bench, fixed

    from wardsim_record import Documenter

    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "places": [{"kind": "nook", "name": "Nook {n} {east}"}],
        "equipment": [{"kind": "gizmo", "name": "Gizmo {n} {spare}"}],
        "demand": [{"source": "request", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:t"}]}],
    }
    world = bench(
        tmp_path,
        {"u": unit},
        [
            {
                "id": "u1",
                "definition": "u",
                "places": {"nook": 1},
                "staff": {"r1": {"always": 1}},
                "equipment": {"gizmo": 1},
            }
        ],
        [fixed("t", 10)],
        build=False,
    )
    view = RecordView()
    start = datetime(2027, 3, 1, tzinfo=UTC)
    Documenter(world, view, lambda s: start + timedelta(seconds=s)).write_static()
    world.build()
    assert view.get("Location", "u1-nook-1")["name"] == "Nook 1 {east}"
    device = view.get("Device", "u1-gizmo-1")
    assert device["deviceName"][0]["name"] == "Gizmo 1 {spare}"


def test_r1_7_the_event_carries_the_version_the_server_gave_not_the_one_predicted() -> None:
    class Counting(MemoryBackend):
        def write(self, bundles):  # type: ignore[no-untyped-def]
            super().write(bundles)
            return {("Task", "t1"): 7}

    kernel = Kernel(1)
    view = RecordView()
    writer = RecordWriter(view, Counting(), kernel.recorder)
    view.put(thing("requested"))
    writer.flush(0.0)
    entries = [e for e in kernel.recorder.tail() if e.payload.get("resourceType") == "Task"]
    assert [e.payload["version"] for e in entries] == [7]


def test_part4_a_reference_with_no_id_is_left_out_with_what_holds_it() -> None:
    """H76 on the real stack: HAPI refused ``Location/`` for a patient admitted with no place."""
    from wardsim_record.templates import render

    template = {
        "resource": "Encounter",
        "id": "ward-{case}",
        "body": {
            "status": "in-progress",
            "subject": {"reference": "Patient/{subject}"},
            "serviceProvider": {"reference": "Organization/{org}"},
            "location": [
                {"location": {"reference": "Location/{place}"}, "status": "active"},
                {"location": {"reference": "Location/{unit}"}, "status": "active"},
            ],
            "participant": [{"individual": {"reference": "Practitioner/{author}"}}],
        },
    }
    ((placed, _),) = render(template, {"case": "c1", "subject": "p1", "place": "b1", "unit": "u1"})
    assert [e["location"]["reference"] for e in placed["location"]] == [
        "Location/b1",
        "Location/u1",
    ]
    ((unplaced, _),) = render(template, {"case": "c1", "subject": "p1", "unit": "u1"})
    assert unplaced["location"] == [{"location": {"reference": "Location/u1"}, "status": "active"}]
    assert "serviceProvider" not in unplaced and "participant" not in unplaced
    assert unplaced["subject"] == {"reference": "Patient/p1"}
