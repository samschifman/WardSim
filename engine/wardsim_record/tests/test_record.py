# SPDX-License-Identifier: Apache-2.0
"""Truth into record: documentation, the record view, one batch per instant (phase H13)."""

from __future__ import annotations

import json
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_fhir.client import transaction_versions, upsert_bundle
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_plugins.interfaces import PersonView, Reading, ReadyStep, RecordWrite, TruthChange
from wardsim_record.templates import TemplateError, render
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.testing import NO_AGENTS, make_world

from wardsim_kernel import EntryKind, Kernel, Randomness, Visibility
from wardsim_plugins import default_registry
from wardsim_record import (
    Documenter,
    FhirServerBackend,
    MemoryBackend,
    NoServerBackend,
    RecordView,
    RecordWriter,
    base,
    fhir_id,
)
from wardsim_world import Patient, Place, World

FIXTURES = (
    Path(__file__).resolve().parents[2] / "wardsim_content" / "tests" / "fixtures" / "content"
)
START = datetime(2027, 3, 1, tzinfo=UTC)
DAY = 86400.0


def recorded(world: World, backend: Any = None) -> tuple[RecordView, RecordWriter, Any]:
    """Attach the record to a world that has not been built yet."""
    view = RecordView()
    backend = backend if backend is not None else MemoryBackend()
    documenter = Documenter(world, view, lambda s: START + timedelta(seconds=s))
    writer = RecordWriter(view, backend, world.kernel.recorder)
    world.clock.add_settle_hook(writer.flush)
    documenter.write_static()
    world.build()
    writer.flush(world.clock.now)  # the hospital as it stands, before the run starts
    return view, writer, backend


def fixture_world(seed: int = 3, plugins: Any = None, sink: Any = None) -> World:
    return make_world(
        FIXTURES,
        "fixture-a",
        "fixture-pop",
        "fixture-plain",
        seed=seed,
        build=False,
        plugins=plugins,
        sink=sink,
    )


@pytest.fixture(scope="module")
def two_days() -> tuple[World, RecordView, RecordWriter, MemoryBackend, ListSink]:
    sink = ListSink()
    world = fixture_world(sink=sink)
    view, writer, backend = recorded(world)
    world.clock.set_horizon(2 * DAY)
    world.kernel.run_to_end()
    return world, view, writer, backend, sink


# ==================================================== the record an outsider reads


def test_a_run_produces_a_record_an_outside_reader_can_follow(two_days: Any) -> None:
    world, view, _, backend, _ = two_days
    kinds = {r["resourceType"] for r in backend.store.values()}
    assert kinds == {
        "Location",
        "HealthcareService",
        "Practitioner",
        "PractitionerRole",
        "Patient",
        "Device",
        "DeviceDefinition",
        "Task",
    }
    # The server holds exactly what the engine's own copy of the record holds.
    assert {k: v for k, v in backend.store.items()} == {
        (r["resourceType"], r["id"]): r for r in view.all()
    }
    patients = world.truth.all(Patient)
    assert len(view.all("Patient")) == len(patients)
    done = [p for p in patients if p.status == "departed" and p.needs["outcome"] == "go"]
    visit = view.get("Task", f"visit-{fhir_id(done[0].id)}")
    assert visit is not None and visit["status"] == "completed"
    assert visit["for"] == {"reference": f"Patient/{fhir_id(done[0].id)}"}
    started = datetime.fromisoformat(visit["executionPeriod"]["start"])
    ended = datetime.fromisoformat(visit["executionPeriod"]["end"])
    assert START < started < ended  # simulated time, as calendar date-times
    assert visit["note"] == [{"text": f"urgency {done[0].acuity}"}]
    assert visit["owner"]["reference"].startswith("Practitioner/front-1-greeter-")
    rested = next(p for p in patients if p.status == "departed" and p.needs["outcome"] == "stay")
    assert view.get("Task", f"visit-{fhir_id(rested.id)}")["status"] == "on-hold"  # type: ignore[index]


def test_the_hospital_itself_is_in_the_record(two_days: Any) -> None:
    _, view, _, _, _ = two_days
    site = view.get("Location", "site-fixture-a")
    assert site is not None and site["physicalType"]["coding"][0]["code"] == "si"
    unit = view.get("Location", "back-1")
    assert unit is not None and unit["partOf"] == {"reference": "Location/site-fixture-a"}
    room = view.get("Location", "back-1-room-1")
    assert room is not None and room["partOf"] == {"reference": "Location/back-1"}
    assert room["operationalStatus"]["code"] in {"O", "U"}
    assert room["extension"][0]["valueString"] in {"clean", "dirty"}
    role = view.get("PractitionerRole", "role-back-1-fixer-day-1")
    assert role is not None and role["code"][0]["coding"][0]["code"] == "fixer"
    assert role["availableTime"] == [
        {"availableStartTime": "07:00:00", "availableEndTime": "19:00:00"}
    ]
    stand_in = view.get("HealthcareService", "service-stand-in-svc-rest")
    assert stand_in is not None and stand_in["extension"][0]["valueBoolean"] is True
    offered = view.get("HealthcareService", "service-back-1-svc-treat")
    assert offered is not None and "extension" not in offered


# =========================================================== one batch per instant


def test_there_is_one_batch_per_instant_and_each_names_a_resource_once(two_days: Any) -> None:
    _, _, writer, backend, sink = two_days
    assert writer.batches_sent == len(backend.batches) > 300
    for batch in backend.batches:
        keys = [(r["resourceType"], r["id"]) for bundle in batch for r in bundle]
        assert len(keys) == len(set(keys))
        assert all(len(bundle) <= 50 for bundle in batch)
    # Every record entry of one batch carries the same simulated time.
    records = [e for e in sink.entries if e.kind is EntryKind.RECORD]
    assert len(records) == writer.resources_sent
    assert len({e.sim_time for e in records}) <= writer.batches_sent


def test_several_changes_to_one_resource_in_an_instant_are_one_write() -> None:
    view = RecordView()
    view.put({"resourceType": "Task", "id": "t", "status": "requested"})
    view.merge({"resourceType": "Task", "id": "t", "status": "in-progress"})
    view.merge({"resourceType": "Task", "id": "t", "note": [{"text": "x"}]})
    changes = view.take_changes()
    assert len(changes) == 1
    assert changes[0].resource == {
        "resourceType": "Task",
        "id": "t",
        "status": "in-progress",
        "note": [{"text": "x"}],
    }
    # One write, so one version on the server (E14), however many changes made it here.
    assert changes[0].version == 1 and view.take_changes() == []
    assert (
        view.put(
            {"resourceType": "Task", "id": "t", "status": "in-progress", "note": [{"text": "x"}]}
        )
        is False
    )


def test_the_record_is_written_before_it_is_announced(two_days: Any) -> None:
    """The clock waits for the server: nothing is recorded as observable — and so nothing can be
    published — until the batch that carries it has been written."""
    order: list[str] = []

    class Watched(MemoryBackend):
        def write(self, bundles: list[list[dict[str, Any]]]) -> None:
            order.append("written")
            super().write(bundles)

    world = fixture_world()
    world.kernel.recorder.subscribe(
        lambda e: order.append("announced") if e.kind is EntryKind.RECORD else None
    )
    recorded(world, Watched())
    world.clock.set_horizon(3600.0)
    world.kernel.run_to_end()
    assert order[0] == "written" and "announced" in order
    for i, what in enumerate(order):
        if what == "announced":
            assert "written" in order[:i]
    # Between one write and the next there are only announcements of what that write carried.
    assert "".join("w" if o == "written" else "a" for o in order).count("ww") == 0


def test_a_record_entry_is_observable_and_a_truth_entry_is_not(two_days: Any) -> None:
    _, _, _, _, sink = two_days
    assert {e.visibility for e in sink.entries if e.kind is EntryKind.RECORD} == {
        Visibility.OBSERVABLE
    }
    assert {e.visibility for e in sink.entries if e.kind is EntryKind.TRUTH} == {
        Visibility.INTERNAL
    }
    entry = next(
        e
        for e in sink.entries
        if e.kind is EntryKind.RECORD and e.payload["resourceType"] == "Task"
    )
    assert entry.payload["resource"]["id"] == entry.payload["id"] and entry.payload["version"] >= 1


def test_a_large_instant_goes_as_several_bundles_of_at_most_fifty(tmp_path: Path) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "places": [{"kind": "room"}],
        "demand": [{"source": "request", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "a", "who": ["r1"], "how_long": "param:ta"}]}],
    }
    world = bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "places": {"room": 120}, "staff": {"r1": {"always": 5}}}],
        [fixed("ta", 10)],
        build=False,
    )
    _, writer, backend = recorded(world)
    first = backend.batches[0]
    assert (
        sum(len(b) for b in first) == 120 + 10 + 3
    )  # rooms, five people twice over, site/unit/service
    assert [len(b) for b in first] == [50, 50, 33]


def test_bundles_of_one_instant_are_sent_side_by_side() -> None:
    # Each send waits for a second one to be under way at the same moment: sent one at a time,
    # the first would wait for ever (here, until the barrier's ceiling breaks it and fails).
    together = threading.Barrier(2, timeout=120)
    sent: list[int] = []

    def upsert(resources: list[dict[str, Any]]) -> None:
        together.wait()
        sent.append(len(resources))

    backend = FhirServerBackend(upsert)
    bundles = [[{"resourceType": "Task", "id": f"t{i}-{j}"} for j in range(3)] for i in range(6)]
    backend.write(bundles)
    assert sent == [3] * 6
    FhirServerBackend(sent.append).write(bundles[:1])  # a single bundle is simply sent


def test_a_server_that_refuses_a_batch_stops_the_run_rather_than_going_on_silently() -> None:
    def refuse(resources: list[dict[str, Any]]) -> None:
        raise RuntimeError("HAPI-0535")

    backend = FhirServerBackend(refuse)
    with pytest.raises(RuntimeError, match="HAPI-0535"):
        backend.write(
            [[{"resourceType": "Task", "id": "a"}], [{"resourceType": "Task", "id": "b"}]]
        )


def test_no_resource_id_is_ever_learned_from_the_server() -> None:
    bundle = upsert_bundle(
        [
            {"resourceType": "Task", "id": "t-1", "status": "requested"},
            {"resourceType": "Patient", "id": "p-1"},
        ]
    )
    assert bundle["type"] == "transaction"
    assert [e["request"] for e in bundle["entry"]] == [
        {"method": "PUT", "url": "Task/t-1"},
        {"method": "PUT", "url": "Patient/p-1"},
    ]
    with pytest.raises(ValueError, match="appears twice"):
        upsert_bundle([{"resourceType": "Task", "id": "t"}, {"resourceType": "Task", "id": "t"}])
    with pytest.raises(KeyError):
        upsert_bundle([{"resourceType": "Task"}])  # nothing is written without an id


def test_a_run_with_no_server_still_has_its_whole_record() -> None:
    world = fixture_world()
    view, writer, _ = recorded(world, NoServerBackend())
    world.clock.set_horizon(6 * 3600.0)
    world.kernel.run_to_end()
    assert len(view.all("Patient")) == len(world.truth.all(Patient)) > 0
    assert writer.resources_sent > 0 and view.pending() == 0


# ============================================== the record is not the truth


class AnHourLate:
    """Documentation that writes everything an hour after it happens."""

    def document(self, change: TruthChange, rng: Randomness) -> list[RecordWrite]:
        if not change.template or change.after is None:
            return []
        subject = f"{change.entity_kind}/{change.entity_id}"
        return [
            RecordWrite(
                change.template, subject, dict(change.after), delay=3600.0, author=change.actor
            )
        ]


def test_a_staff_rule_reading_the_record_sees_what_the_record_says_not_what_is_true() -> None:
    seen: list[tuple[float, str | None, str]] = []

    class ReadsTheBoard:
        def choose(
            self, person: PersonView, ready: list[ReadyStep], now: float, record: Any = None
        ) -> str | None:
            board = record.get("Location", "back-1-room-1") if record else None
            status = board["operationalStatus"]["code"] if board else None
            truth = world.truth.require(Place, "back-1/room-1").status
            seen.append((now, status, truth))
            mine = [s for s in ready if s.role in person.roles and person.on_shift]
            return min(mine, key=lambda s: (s.ready_since, s.id)).id if mine else None

    registry = default_registry()
    registry.register("documentation", "late", AnHourLate)
    registry.register("staff_rules", "board", ReadsTheBoard)
    world = fixture_world(
        plugins=registry.resolve({"documentation": "late", "staff_rules": "board"})
    )
    view, _, _ = recorded(world)
    # At the start the room does not exist in the record at all, though it does in the world.
    assert view.get("Location", "back-1-room-1") is None
    assert world.truth.get(Place, "back-1/room-1") is not None
    world.clock.set_horizon(DAY)
    world.kernel.run_to_end()
    # Later there are moments when the board says unoccupied and the room is in fact held.
    stale = [s for s in seen if s[1] == "U" and s[2] == "held"]
    assert stale, "the record never lagged the truth"
    assert all(now >= 3600.0 for now, status, _ in seen if status is not None)


def test_at_once_and_correct_means_the_record_matches_the_truth_at_every_instant() -> None:
    world = fixture_world()
    view, _, _ = recorded(world)
    mismatches = []

    def compare(_sim: float) -> bool:
        for place in world.truth.all(Place):
            board = view.get("Location", fhir_id(place.id))
            code = board["operationalStatus"]["code"] if board else None
            if code != ("O" if place.status == "held" else "U"):
                mismatches.append((world.clock.now, place.id))
        return False

    world.clock.add_settle_hook(compare)
    world.clock.set_horizon(DAY)
    world.kernel.run_to_end()
    assert mismatches == []


# ================================================================== the rest


def test_the_record_is_part_of_a_snapshot() -> None:
    world = fixture_world()
    view, _, _ = recorded(world)
    world.clock.set_horizon(4 * 3600.0)
    world.kernel.run_to_end()
    snapshot = json.loads(json.dumps(world.kernel.snapshot()))
    assert len(snapshot["parts"]["record"]["resources"]) == len(view)

    kernel = Kernel.from_snapshot(snapshot, clock_settings=NO_AGENTS, wall=FakeWall())
    fresh = make_world(
        FIXTURES, "fixture-a", "fixture-pop", "fixture-plain", seed=3, build=False, kernel=kernel
    )
    restored = RecordView()
    Documenter(fresh, restored, lambda s: START + timedelta(seconds=s))
    kernel.restore(snapshot)
    assert restored.dump() == view.dump()
    assert restored.version("Location", "back-1-room-1") == view.version(
        "Location", "back-1-room-1"
    )


def test_an_agents_write_is_folded_in_and_nothing_changed_is_detected() -> None:
    view = RecordView()
    view.put({"resourceType": "Task", "id": "t", "status": "requested"})
    view.take_changes()
    view.acknowledge("Task", "t", 1)  # as the writer does with the server's answer (E14)
    assert view.version("Task", "t") == 1
    # The server reports version 1 again: the write changed nothing.
    assert view.fold_in({"resourceType": "Task", "id": "t", "status": "requested"}, 1) is False
    # Version 2: something changed, and it is not sent back to the server.
    changed = {"resourceType": "Task", "id": "t", "status": "completed", "meta": {"versionId": "2"}}
    assert view.fold_in(changed, 2) is True
    assert view.get("Task", "t") == {"resourceType": "Task", "id": "t", "status": "completed"}
    assert view.pending() == 0 and view.version("Task", "t") == 2
    view.forget("Task", "t")
    assert view.get("Task", "t") is None and view.version("Task", "t") == 3
    assert view.version("Task", "never") == 0


def test_templates_fill_placeholders_and_leave_out_what_has_no_value() -> None:
    template = {
        "resource": "Task",
        "id": "visit-{subject}",
        "body": {
            "status": "in-progress",
            "for": {"reference": "Patient/{subject}"},
            "location": {"reference": "Location/{place}"},
            "priority": "{acuity}",
            "note": [{"text": "outcome {need:outcome}"}, "{missing}"],
            "owner": "{author}",
        },
    }
    context = {"subject": "p-1", "place": "room-2", "acuity": None, "needs": {"outcome": "stay"}}
    ((resource, replace),) = render(template, context)
    assert replace is False
    assert resource == {
        "resourceType": "Task",
        "id": "visit-p-1",
        "status": "in-progress",
        "for": {"reference": "Patient/p-1"},
        "location": {"reference": "Location/room-2"},
        "note": [{"text": "outcome stay"}],
    }
    pair = render([template, {"resource": "Flag", "id": "f-{subject}", "replace": True}], context)
    assert [r["resourceType"] for r, _ in pair] == ["Task", "Flag"] and pair[1][1] is True
    assert render({}, context) == []
    with pytest.raises(TemplateError, match="needs a 'resource' and an 'id'"):
        render({"resource": "Task"}, context)
    with pytest.raises(TemplateError, match="could not be filled"):
        render({"resource": "Task", "id": "{nothing}"}, context)


def test_ids_are_legal_for_fhir_and_never_collide_when_shortened() -> None:
    assert fhir_id("fixture-pop/walk-in/41") == "fixture-pop-walk-in-41"
    assert fhir_id("back-1/room-1") == "back-1-room-1"
    long_a, long_b = "x" * 80 + "/a", "x" * 80 + "/b"
    assert len(fhir_id(long_a)) <= 64 and fhir_id(long_a) != fhir_id(long_b)
    assert fhir_id("simple") == "simple"


def test_charting_records_every_reading_by_default(tmp_path: Path) -> None:
    world = fixture_world()
    view, _, _ = recorded(world)
    documenter = Documenter.__new__(Documenter)
    documenter.world, documenter.view = world, view
    documenter._to_datetime = lambda s: START + timedelta(seconds=s)
    readings = [Reading("fixture-pop/walk-in/0", "pulse", 60.0 * i, 70.0 + i) for i in range(5)]
    assert documenter.chart(readings, "back-1", "reading") == 5
    observations = view.all("Observation")
    assert len(observations) == 5
    assert observations[0]["valueQuantity"] == {"value": 70.0}
    assert observations[0]["subject"] == {"reference": "Patient/fixture-pop-walk-in-0"}
    assert documenter.chart(readings, "back-1", "no-such-template") == 0


def test_delayed_documentation_survives_being_scheduled_as_data(tmp_path: Path) -> None:
    registry = default_registry()
    registry.register("documentation", "late", AnHourLate)
    world = fixture_world(plugins=registry.resolve({"documentation": "late"}))
    view, _, _ = recorded(world)
    # Only what is written directly: the site, two units, four services, and the one kind of
    # device's DeviceDefinition (R1, Q5b).
    assert len(view) == 8
    assert not world.clock.has_transient_events()  # the delayed writes are events, as data
    install_stop(world)
    run(world, 3600.0)
    assert view.get("Location", "back-1-room-1") is not None  # an hour on, it has been written


# ------------------------------------------------- what is referred to is written first


def test_a_server_gets_what_is_referred_to_before_what_refers_to_it() -> None:
    """Found on the first run against a real FHIR server: the opening write is more than one
    transaction, and a server that checks references refuses a resource whose target is in a
    transaction it has not yet committed."""
    from wardsim_record.writer import FhirServerBackend, in_reference_order

    site = {"resourceType": "Location", "id": "site"}
    unit = {"resourceType": "Location", "id": "u", "partOf": {"reference": "Location/site"}}
    room = {"resourceType": "Location", "id": "r", "partOf": {"reference": "Location/u"}}
    person = {"resourceType": "Practitioner", "id": "p"}
    role = {
        "resourceType": "PractitionerRole",
        "id": "pr",
        "practitioner": {"reference": "Practitioner/p"},
        "location": [{"reference": "Location/u"}],
    }
    outside = {"resourceType": "Task", "id": "t", "for": {"reference": "Patient/not-written-now"}}
    layers = in_reference_order([role, room, unit, outside, person, site])
    assert [sorted(r["id"] for r in layer) for layer in layers] == [
        ["p", "site", "t"],
        ["u"],
        ["pr", "r"],
    ]
    # Two that refer to each other, and one that refers to itself, still come out.
    a = {"resourceType": "Basic", "id": "a", "subject": {"reference": "Basic/b"}}
    b = {"resourceType": "Basic", "id": "b", "subject": {"reference": "Basic/a"}}
    own = {"resourceType": "Basic", "id": "c", "subject": {"reference": "Basic/c"}}
    assert sorted(r["id"] for layer in in_reference_order([a, b, own]) for r in layer) == list(
        "abc"
    )

    committed: set[str] = set()
    sent: list[list[str]] = []

    def upsert(bundle: list[dict[str, Any]]) -> None:
        keys = {f"{r['resourceType']}/{r['id']}" for r in bundle}
        for resource in bundle:
            for target in ("Location/site", "Location/u", "Practitioner/p"):
                if target in json.dumps(resource) and target not in keys | committed:
                    raise AssertionError(f"{resource['id']} was sent before {target}")
        committed.update(keys)
        sent.append(sorted(r["id"] for r in bundle))

    # Split across two transactions the wrong way round, as a flush of fifty-and-some would be.
    FhirServerBackend(upsert).write([[role, room, outside], [unit, person, site]])
    assert committed == {"Location/site", "Location/u", "Location/r", "Practitioner/p",
                         "PractitionerRole/pr", "Task/t"}  # fmt: skip
    assert len(sent) == 3
    # One transaction is sent as it is: references within it resolve.
    sent.clear()
    FhirServerBackend(upsert).write([[role, room, unit, person, site]])
    assert len(sent) == 1


def thing(value: str) -> dict[str, object]:
    return {"resourceType": "Task", "id": "t1", "status": value}


def test_an_agents_update_after_two_local_edits_in_one_instant_is_taken_in() -> None:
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


def test_the_log_carries_the_version_the_server_gave() -> None:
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


def test_versions_are_read_from_a_transaction_response() -> None:
    sent = [thing("a"), {"resourceType": "Patient", "id": "p1"}]
    answer = [
        {"response": {"status": "200 OK", "etag": 'W/"4"'}},
        {"response": {"status": "201 Created", "location": "Patient/p1/_history/1"}},
    ]
    assert transaction_versions(sent, answer) == {("Task", "t1"): 4, ("Patient", "p1"): 1}


def test_an_older_version_arriving_after_a_newer_one_is_not_taken_in() -> None:
    view = RecordView()
    assert view.fold_in(thing("v3"), 3) is True
    assert view.fold_in(thing("v2"), 2) is False
    assert view.get("Task", "t1") == thing("v3")


def test_a_server_that_gives_another_version_is_believed() -> None:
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


def test_a_brace_in_a_content_name_is_written_as_it_is(tmp_path) -> None:  # type: ignore[no-untyped-def]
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


def test_the_event_carries_the_version_the_server_gave_not_the_one_predicted() -> None:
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


def test_a_reference_with_no_id_is_left_out_with_what_holds_it() -> None:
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


def test_a_hospital_that_names_the_states_of_getting_ready_says_more_of_a_place() -> None:
    """Part 6, stage C: kept for someone is unoccupied, not in use; not ready is housekeeping."""

    def code(getting_ready: tuple[str, ...], **place: Any) -> str:
        data = {"id": "a/slot-1", "unit": "a", "place_kind": "slot", "status": "free", **place}
        [resource] = base.entity("place", {"state": "clean", **data}, {}, getting_ready)
        return str(resource["operationalStatus"]["code"])

    kept = {"status": "held", "owner": "reserved:p1"}
    in_use = {"status": "held", "owner": "case/p1/1"}
    being_done = {"status": "held", "owner": "case/a/slot-1/1", "state": "dirty"}
    left, closed = {"state": "dirty"}, {"staffed": False}
    said = [code(("dirty",), **p) for p in ({}, kept, in_use, left, being_done, closed)]
    assert said == ["U", "U", "O", "H", "H", "C"]
    # One that names none says what it always has.
    assert [code((), **p) for p in ({}, kept, in_use, left, being_done, closed)] == [
        "U", "O", "O", "U", "O", "C",
    ]  # fmt: skip
