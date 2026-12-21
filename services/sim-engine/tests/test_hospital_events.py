# SPDX-License-Identifier: Apache-2.0
"""The event stream: CloudEvents, hierarchical subjects, and the wall (phase H14)."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.cloud_events import STREAM_NAME, STREAM_SUBJECTS, CloudEvent, record_subject
from wardsim_engine.control import ControlFace, settings_from_manifest
from wardsim_engine.events import EventPublisher, unit_of
from wardsim_engine.host import EngineHost
from wardsim_testing import wait_until

from wardsim_content import ContentLibrary
from wardsim_kernel import EntryKind, RunBundle, Visibility

OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}
FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)


class FakeBus:
    def __init__(self) -> None:
        self.sent: list[tuple[str, dict[str, Any]]] = []

    def publish_sync(self, subject: str, data: bytes) -> None:
        self.sent.append((subject, json.loads(data)))


@pytest.fixture(scope="module")
def day(tmp_path_factory: pytest.TempPathFactory) -> tuple[FakeBus, EngineHost, Path]:
    tmp = tmp_path_factory.mktemp("events")
    content = tmp / "content"
    shutil.copytree(FIXTURES, content)
    run = content / "runs" / "fixture.yaml"
    run.write_text(
        run.read_text()
        .replace("length: 7d", "length: 1d")
        .replace("disruptions: [fixture-rush]", "")
    )
    host = EngineHost(runs_dir=tmp / "runs")
    bus = FakeBus()
    EventPublisher(bus, host)
    face = ControlFace(host, content_dir=content)
    assert face.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})["status"] == "ok"
    bundle = host.bundle.path  # type: ignore[union-attr]
    face.handle("timer_set", {"caller": AGENT, "at": 3600, "topic": "agents.bed-manager"})
    # Deliberately record internal entries that look as much like observable ones as possible.
    assert host.kernel is not None
    secret = {"resourceType": "Task", "id": "the-truth", "status": "secret"}
    host.kernel.recorder.record(
        EntryKind.RECORD,
        {"resourceType": "Task", "id": "the-truth", "version": 1, "resource": secret},
        visibility=Visibility.INTERNAL,
    )
    face.handle("start", {"caller": OPERATOR})
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    assert host.state.value == "COMPLETED"
    return bus, host, bundle


def test_every_observable_change_is_published_in_order_carrying_its_resource(day: Any) -> None:
    bus, _, bundle = day
    log = list(RunBundle(bundle).log())
    observable = [e for e in log if e.visibility is Visibility.OBSERVABLE]
    assert len(bus.sent) == len(observable) > 200
    sequences = [int(event["sequence"]) for _, event in bus.sent]
    assert sequences == [e.seq for e in observable] == sorted(sequences)
    for (_, event), entry in zip(bus.sent, observable, strict=True):
        if entry.kind is EntryKind.RECORD:
            assert event["data"] == entry.payload["resource"]
            assert event["subject"] == f"{event['data']['resourceType']}/{event['data']['id']}"


def test_the_wall_no_internal_entry_ever_reaches_the_stream(day: Any) -> None:
    bus, _, bundle = day
    log = list(RunBundle(bundle).log())
    internal = {e.seq for e in log if e.visibility is Visibility.INTERNAL}
    assert len(internal) > 1000  # truth changes, clock entries, control calls, the planted one
    published = {int(event["sequence"]) for _, event in bus.sent}
    assert not published & internal
    assert not any(event["data"].get("id") == "the-truth" for _, event in bus.sent)
    kinds = {e.kind for e in log if e.seq in published}
    assert kinds == {EntryKind.RECORD, EntryKind.TIMER}  # never truth, clock, control or run


def test_the_envelope_is_a_cloudevent_with_simulated_time(day: Any) -> None:
    bus, host, _ = day
    subject, raw = next((s, e) for s, e in bus.sent if e["type"] == "org.wardsim.record.updated")
    event = CloudEvent.model_validate(raw)
    assert event.specversion == "1.0" and event.datacontenttype == "application/fhir+json"
    assert (
        event.source == f"wardsim/run/{event.runid}"
        and event.id == f"evt-{event.runid}-{event.sequence}"
    )
    simulated = datetime.fromisoformat(event.time)
    assert simulated.year == 2027 and simulated.month == 3  # the run's calendar, not today's
    assert datetime.fromisoformat(event.walltime) != simulated
    assert subject.startswith("wardsim.event.record.")
    assert set(raw) >= {
        "specversion",
        "id",
        "source",
        "type",
        "time",
        "walltime",
        "runid",
        "sequence",
        "data",
    }


def test_subjects_let_an_agent_subscribe_by_type_by_change_and_by_unit(day: Any) -> None:
    bus, _, _ = day
    subjects = {s for s, _ in bus.sent}
    assert "wardsim.event.record.Patient.created._" in subjects
    assert "wardsim.event.record.Location.created.back-1" in subjects  # a room of that unit
    assert "wardsim.event.record.Location.updated.back-1" in subjects
    assert "wardsim.event.record.PractitionerRole.created.front-1" in subjects
    assert "wardsim.event.record.Task.created.front-1" in subjects
    assert "wardsim.event.record.Task.updated._" in subjects or any(
        ".Task.updated." in s for s in subjects
    )
    for subject in subjects:
        assert subject.startswith("wardsim.event.") and " " not in subject and "*" not in subject
    assert STREAM_SUBJECTS == ["wardsim.event.>"] and STREAM_NAME == "WARDSIM_EVENTS"


def test_a_timer_is_published_to_whoever_asked(day: Any) -> None:
    bus, _, _ = day
    timers = [(s, e) for s, e in bus.sent if e["type"] == "org.wardsim.timer.fired"]
    assert len(timers) == 1
    subject, event = timers[0]
    assert subject == "wardsim.event.timer.agents.bed-manager"
    assert event["data"]["requester"] == "agent-7"
    assert event["time"].startswith("2027-03-01T01:00:00")


def test_the_unit_of_a_resource_comes_from_the_resource_itself() -> None:
    site = {"resourceType": "Location", "id": "site-h"}
    unit = {"resourceType": "Location", "id": "u1", "partOf": {"reference": "Location/site-h"}}
    room = {"resourceType": "Location", "id": "u1-room-1", "partOf": {"reference": "Location/u1"}}
    assert unit_of(site) is None and unit_of(unit) == "u1" and unit_of(room) == "u1"
    assert unit_of({"resourceType": "Device", "location": {"reference": "Location/u2"}}) == "u2"
    role = {"resourceType": "PractitionerRole", "location": [{"reference": "Location/u3"}]}
    assert unit_of(role) == "u3"
    encounter = {
        "resourceType": "Encounter",
        "location": [{"location": {"reference": "Location/u4"}}],
    }
    assert unit_of(encounter) == "u4"
    assert unit_of({"resourceType": "Patient", "id": "p"}) is None
    # A resource pointing at a place is filed under the place's unit, found in the record.
    record = {("Location", "u1-room-1"): room, ("Location", "u1"): unit}
    task = {"resourceType": "Task", "location": {"reference": "Location/u1-room-1"}}
    assert unit_of(task, lambda kind, key: record.get((kind, key))) == "u1"
    assert (
        unit_of(
            {"resourceType": "Task", "location": {"reference": "Location/u1"}}, lambda k, i: unit
        )
        == "u1"
    )
    assert (
        record_subject("Task", True, "a unit/with.dots")
        == "wardsim.event.record.Task.created.a-unit-with-dots"
    )


def _ward_record() -> Any:
    from wardsim_record.view import RecordView

    record = RecordView()
    record.put({"resourceType": "Location", "id": "site-h"})
    record.put({"resourceType": "Location", "id": "u1", "partOf": {"reference": "Location/site-h"}})
    record.put({"resourceType": "Location", "id": "u1-b1", "partOf": {"reference": "Location/u1"}})
    record.put({"resourceType": "Location", "id": "u2", "partOf": {"reference": "Location/site-h"}})
    return record


def _encounter(rid: str, patient: str, place: str | None, status: str, start: str) -> Any:
    body: dict[str, Any] = {
        "resourceType": "Encounter",
        "id": rid,
        "status": status,
        "subject": {"reference": f"Patient/{patient}"},
        "period": {"start": start},
    }
    if place is not None:
        body["location"] = [{"location": {"reference": f"Location/{place}"}, "status": "active"}]
    return body


def test_an_observation_for_a_ward_patient_is_filed_under_the_ward() -> None:
    """WardLab request 6 (0.10.1): a resource with no place of its own is filed by its patient's
    encounter in progress, as the record has it."""
    from wardsim_engine.events import record_unit

    record = _ward_record()
    stay = _encounter("e1", "p1", "u1-b1", "in-progress", "2027-03-01T08:00:00Z")
    record.put(stay)
    assert record_unit(record, stay) == "u1"
    seen = {"resourceType": "Observation", "subject": {"reference": "Patient/p1"}}
    task = {"resourceType": "Task", "for": {"reference": "Patient/p1"}}
    note = {
        "resourceType": "DocumentReference",
        "subject": {"reference": "Patient/p1"},
        "context": {"encounter": [{"reference": "Encounter/e1"}]},
    }
    assert record_unit(record, seen) == record_unit(record, task) == "u1"
    assert record_unit(record, note) == "u1"
    # A newer stay elsewhere, in progress, wins; when it ends, the older one is where they are.
    moved = _encounter("e2", "p1", "u2", "in-progress", "2027-03-02T08:00:00Z")
    record.put(moved)
    record_unit(record, moved)
    assert record_unit(record, seen) == "u2"
    ended = {**moved, "status": "finished"}
    record.put(ended)
    record_unit(record, ended)
    assert record_unit(record, seen) == "u1"
    # A resource naming a place of its own keeps it.
    placed = {**task, "location": {"reference": "Location/u2"}}
    assert record_unit(record, placed) == "u2"


def test_a_patient_with_no_encounter_in_progress_is_filed_under_no_unit() -> None:
    from wardsim_engine.events import record_unit

    record = _ward_record()
    done = _encounter("e1", "p1", "u1", "finished", "2027-03-01T08:00:00Z")
    record.put(done)
    record_unit(record, done)
    seen = {"resourceType": "Observation", "subject": {"reference": "Patient/p1"}}
    assert record_unit(record, seen) is None
    assert record_unit(record, {"resourceType": "Observation", "subject": {}}) is None
    staff = {"resourceType": "Task", "for": {"reference": "Practitioner/x"}}
    assert record_unit(record, staff) is None
    # A publisher that starts once the stay is written knows it from the record itself.
    late = _ward_record()
    late.put(_encounter("e9", "p9", "u1-b1", "in-progress", "2027-03-01T08:00:00Z"))
    later = {"resourceType": "Observation", "subject": {"reference": "Patient/p9"}}
    assert record_unit(late, later) == "u1"


# Moved from test_review_fixes_engine.py (the reviews of part 2, CHANGES_NEEDED §9, §10, §12)
# when the review files were dissolved into the files of their features.


def test_an_agents_delete_reaches_the_log_the_stream_and_the_index(
    tmp_path: Path, make_host: Any, wait_until: Any
) -> None:
    import json

    from wardsim_engine.events import EventPublisher
    from wardsim_engine.gateway import GatewayFace
    from wardsim_kernel.view import VIEW, View

    from wardsim_record import MemoryBackend

    class Bus:
        def __init__(self) -> None:
            self.sent: list[tuple[str, dict[str, object]]] = []

        def publish_sync(self, subject: str, data: bytes) -> None:
            self.sent.append((subject, json.loads(data)))

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(
        FIXTURES, base.model_copy(update={"seed": 5, "length": "30d", "disruptions": ()})
    )
    host = make_host(runs_dir=tmp_path, record_backend=MemoryBackend())
    bus = Bus()
    EventPublisher(bus, host)  # type: ignore[arg-type]
    gateway = GatewayFace(host)
    host.create_run(settings)
    host.start()
    host.pause()  # the writes land at one moment, however busy the machine (A19 lets them)
    agent = {"id": "agent-1", "role": "agent"}
    about = {"requestId": "r1", "method": "POST", "path": "/Task", "caller": agent}
    task = {"resourceType": "Task", "id": "agent-task", "status": "requested", "intent": "order"}
    assert gateway.handle("started", about)["status"] == "ok"
    change = {"type": "Task", "id": "agent-task", "version": 1, "before": None, "after": task}
    assert gateway.handle("changed", {**about, "changes": [change]})["status"] == "ok"
    gateway.handle("finished", about)
    gone = {**about, "requestId": "r2", "method": "DELETE", "path": "/Task/agent-task"}
    gateway.handle("started", gone)
    deletion = {"type": "Task", "id": "agent-task", "version": None, "before": task, "after": None}
    assert gateway.handle("changed", {**gone, "changes": [deletion]})["status"] == "ok"
    gateway.handle("finished", gone)
    host.resume()
    path = host.bundle.path if host.bundle else None
    host.stop()  # the bundle closes and is indexed on its own thread (A3)
    wait_until(lambda: host.bundle is None, what="the bundle closed")
    events = [e for _, e in bus.sent if e.get("subject") == "Task/agent-task"]
    assert [e["type"] for e in events] == [
        "org.wardsim.record.created",
        "org.wardsim.record.deleted",
    ]
    assert any(s.endswith(".record.Task.deleted._") for s, _ in bus.sent)
    assert path is not None
    view = View(path / VIEW)
    _, record = view.state_at(view.index["span"]["lastSeq"])
    assert ("Task", "agent-task") not in record
