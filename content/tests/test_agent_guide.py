# SPDX-License-Identifier: Apache-2.0
"""A client written from the agent guide alone (phase H25).

Every request body on ``docs/fhir-ig/input/pagecontent/agent-guide.md`` is taken from the page,
its placeholders filled in with ids found the way the page says to find them, and sent to the
reference hospital. If the page and the simulator disagree, this fails.

The bodies are applied where the gateway hands them to the engine; the HTTP path in front of that
is tested with the gateway (``services/api/tests``).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.cloud_events import record_subject
from wardsim_engine.control import ControlFace
from wardsim_engine.events import unit_of
from wardsim_engine.host import EngineHost
from wardsim_world.bench import install_stop, run

from wardsim_content import ContentLibrary, PackageKind
from wardsim_record import MemoryBackend, base
from wardsim_world import Case, Message, Place, Request, StepState

REPO = Path(__file__).resolve().parents[2]
CONTENT = REPO / "content"
PAGE = REPO / "docs" / "fhir-ig" / "input" / "pagecontent" / "agent-guide.md"
OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "my-agent", "role": "agent"}
HOUR = 3600.0
EXAMPLE = re.compile(
    r"<!-- example: (?P<name>[\w-]+) (?P<method>[A-Z]+) (?P<path>\S+) -->\n"
    r"```json\n(?P<body>.*?)\n```",
    re.DOTALL,
)


def examples() -> dict[str, tuple[str, str, str]]:
    found = {
        m["name"]: (m["method"], m["path"], m["body"]) for m in EXAMPLE.finditer(PAGE.read_text())
    }
    assert set(found) == {
        "ask-availability",
        "ask-fact",
        "request-work",
        "answer-placement",
        "work-start",
        "work-finish",
        "timer",
    }
    return found


class Client:
    """What an agent written from the guide would do, against a run held in the test's hands."""

    def __init__(self) -> None:
        self.host = EngineHost(record_backend=MemoryBackend())
        self.events: list[dict[str, Any]] = []
        self.host.add_entry_listener(lambda e: self.events.append(e.to_dict()))
        self.control = ControlFace(self.host, content_dir=CONTENT)
        made = self.control.handle(
            "run_create", {"caller": OPERATOR, "manifest": "ed-two-weeks-human-limits", "seed": 7}
        )
        assert made["status"] == "ok", made
        assert self.host.world is not None and self.host.record is not None
        self.world, self.record = self.host.world, self.host.record
        install_stop(self.world)
        self.examples = examples()
        self.ids: dict[str, str] = {}
        self.number = 0

    def body(self, name: str) -> dict[str, Any]:
        text = self.examples[name][2]
        for key, value in self.ids.items():
            text = text.replace("{{" + key + "}}", value)
        assert "{{" not in text, f"example '{name}' has a placeholder the guide does not explain"
        parsed: dict[str, Any] = json.loads(text)
        return parsed

    def post(self, name: str) -> tuple[dict[str, Any], list[str]]:
        """Create a resource, as ``POST /fhir/<Type>`` does: stored, then given its effect."""
        method, path, _ = self.examples[name]
        resource = self.body(name)
        assert method == "POST" and path == resource["resourceType"]
        self.number += 1
        resource["id"] = f"written-by-agent-{self.number}"
        self.record.put(resource, AGENT["id"])
        assert self.host.triggers is not None
        return resource, self.host.triggers.apply(None, resource, AGENT["id"])

    def after(self, seconds: float) -> None:
        run(self.world, self.world.clock.now + seconds)

    def observable(self, resource_type: str) -> list[dict[str, Any]]:
        return [
            e
            for e in self.events
            if e["visibility"] == "observable"
            and e["kind"] == "record"
            and e["payload"]["resourceType"] == resource_type
        ]


@pytest.fixture()
def client() -> Client:
    made = Client()
    # Find things, the way the page says: staff by role and unit, places by kind and unit.
    roles = made.record.all("PractitionerRole")
    night_nurse = next(
        r
        for r in roles
        if r["code"][0]["coding"][0] == {"system": base.CS_ROLE, "code": "emergency-nurse"}
        and r["location"] == [{"reference": "Location/ed-1"}]
        and r["availableTime"][0].get("availableStartTime") == "19:00:00"
    )
    made.ids["nurse"] = night_nurse["practitioner"]["reference"].split("/")[1]
    bays = [
        loc
        for loc in made.record.all("Location")
        if loc.get("partOf") == {"reference": "Location/ed-1"}
        and loc["type"][0]["coding"][0]["code"] == "treatment-bay"
        and loc["operationalStatus"]["code"] == "U"
    ]
    made.ids["bay"] = bays[-1]["id"]
    return made


# ============================================================ message a person


def test_message_a_person_and_read_the_reply(client: Client) -> None:
    question, effects = client.post("ask-availability")
    assert effects == [f"delivered to ed-1/emergency-nurse/{client.ids['nurse'].rsplit('-', 2)[1]}-"
                       f"{client.ids['nurse'].rsplit('-', 1)[1]}"]  # fmt: skip
    client.after(2 * HOUR)
    replies = [
        r
        for r in client.record.all("Communication")
        if r.get("inResponseTo") == [{"reference": f"Communication/{question['id']}"}]
    ]
    assert len(replies) == 1
    reply = replies[0]
    assert reply["sender"] == {"reference": f"Practitioner/{client.ids['nurse']}"}
    assert reply["recipient"] == [{"reference": "Device/my-agent"}]
    extensions = {e["url"].rsplit("/", 1)[1]: e for e in reply["extension"]}
    assert extensions["reply-understood"]["valueBoolean"] is True
    fact = {e["url"]: e["valueString"] for e in extensions["reply-fact"]["extension"]}
    assert fact["name"] == "available" and fact["value"] in ("yes", "no")
    assert reply["payload"][0]["contentString"]
    # It is on the stream, as a new Communication, in the nurse's unit or none.
    announced = [e for e in client.observable("Communication") if e["payload"]["id"] == reply["id"]]
    assert len(announced) == 1


def test_ask_about_a_thing_they_can_see(client: Client) -> None:
    question, effects = client.post("ask-fact")
    assert effects
    (message,) = client.world.truth.all(Message)
    assert message.purpose == "ask_fact"
    assert message.about == {"subject": f"ed-1/{client.ids['bay'][5:]}", "fact": "status"}
    client.after(2 * HOUR)
    answered = client.world.truth.require(Message, message.id)
    place = client.world.truth.require(Place, message.about["subject"])
    assert answered.understood is True and answered.facts == {"status": place.status}
    assert question["about"] == [{"reference": f"Location/{client.ids['bay']}"}]


def test_the_phrasings_the_page_mentions_are_understood(client: Client) -> None:
    hospital = ContentLibrary(CONTENT).package(PackageKind.HOSPITAL, "community-200")
    assert hospital.units["emergency-department"].conversation  # the catalogue comes from here
    question = client.body("ask-availability")
    del question["category"]  # "You may leave the category out and simply say…"
    question["id"] = "no-category"
    client.record.put(question, AGENT["id"])
    assert client.host.triggers is not None
    assert client.host.triggers.apply(None, question, AGENT["id"])
    client.after(2 * HOUR)
    (message,) = client.world.truth.all(Message)
    assert message.purpose == "" and message.understood is True


# ========================================================= request work, placement


def a_patient(client: Client) -> str:
    patient = client.world.admit("emergency-arrivals", 900000)
    client.ids["patient"] = patient.replace("/", "-")
    assert client.record.get("Patient", client.ids["patient"]) is not None
    return patient


def test_request_work_and_watch_it_be_done(client: Client) -> None:
    a_patient(client)
    task, effects = client.post("request-work")
    assert len(effects) == 1 and effects[0].startswith("asked for patient-transport")
    (request,) = [r for r in client.world.truth.all(Request) if r.origin == f"Task/{task['id']}"]
    assert request.service == "patient-transport"
    stored = client.record.get("Task", task["id"])
    assert stored is not None and stored["status"] == "in-progress"
    client.after(6 * HOUR)
    stored = client.record.get("Task", task["id"])
    assert stored is not None and stored["status"] == "completed"
    statuses = [
        e["payload"]["resource"]["status"]
        for e in client.observable("Task")
        if e["payload"]["id"] == task["id"]
    ]
    assert statuses[-1] == "completed"  # and the stream said so


def test_answer_a_placement(client: Client) -> None:
    patient = a_patient(client)
    client.after(1.0)  # they are through the door
    (case,) = [c for c in client.world.truth.all(Case) if c.subject == patient]
    rooming = f"{case.id}/rooming"
    # Wait until the patient is waiting for a bay and nobody has yet got to them.
    for _ in range(600):
        client.after(10.0)
        state = client.world.truth.get(StepState, rooming)
        if state is not None and state.status in ("ready", "queued") and state.started is None:
            break
    else:
        raise AssertionError("the patient was never left waiting for a bay")
    method, path, _ = client.examples["answer-placement"]
    assert (method, path) == ("PUT", "Encounter/{{encounter}}")
    # Their Encounter, found by searching on the patient, as the page says.
    (before,) = [
        e
        for e in client.record.all("Encounter")
        if e["subject"] == {"reference": f"Patient/{client.ids['patient']}"}
    ]
    after = {
        **before,
        "location": [*before.get("location", []), *client.body("answer-placement")["location"]],
    }
    client.record.put(after, AGENT["id"])
    assert client.host.triggers is not None
    effects = client.host.triggers.apply(before, after, AGENT["id"])
    bay = f"ed-1/{client.ids['bay'][5:]}"
    assert effects == [f"assigned {bay} to {patient}"]
    place = client.world.truth.require(Place, bay)
    assert place.status == "held" and place.owner == case.id
    client.after(HOUR)
    assert (
        client.world.truth.require(StepState, rooming).place == bay
    )  # and that is where they went


# ============================================================ the clock, and events


def test_hold_the_clock_and_set_a_timer(client: Client) -> None:
    _, path, _ = client.examples["work-start"]
    assert path == "/api/sim/work/start"
    started = client.control.handle("work_start", {"caller": AGENT, **client.body("work-start")})
    assert started["status"] == "ok"
    assert client.host.clock is not None and client.host.clock.read().in_flight == 1
    finished = client.control.handle("work_finish", {"caller": AGENT, **client.body("work-finish")})
    assert finished["status"] == "ok" and finished["known"] is True
    assert client.host.clock.read().in_flight == 0
    timer = client.control.handle("timer_set", {"caller": AGENT, **client.body("timer")})
    assert timer["status"] == "ok" and timer["firesAt"] == "2027-03-01T08:00:00+00:00"
    client.after(9 * HOUR)
    fired = [e for e in client.events if e["kind"] == "timer" and e["visibility"] == "observable"]
    assert [e["payload"]["topic"] for e in fired] == ["check-the-queue"]
    # What an agent may not do, the page says, is control the run.
    refused = client.control.handle("pause", {"caller": AGENT})
    assert refused["status"] == "error" and refused["code"] == "forbidden"


def test_changes_are_announced_under_the_subjects_the_page_gives(client: Client) -> None:
    a_patient(client)
    client.after(HOUR)
    encounters = client.observable("Encounter")
    assert encounters
    resource = encounters[0]["payload"]["resource"]
    unit = unit_of(resource, client.record.get)
    assert record_subject("Encounter", True, unit) == "wardsim.event.record.Encounter.created.ed-1"
    # Nothing but the record and timers is ever observable.
    assert {e["kind"] for e in client.events if e["visibility"] == "observable"} <= {
        "record",
        "timer",
    }
