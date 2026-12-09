# SPDX-License-Identifier: Apache-2.0
"""Talking to a simulated person (phase H20).

An agent writes a Communication addressed to a person. The person answers after a delay, in their
own time, from what they know first-hand, and the answer is a Communication linked to the
question. No model is involved: the purposes are a fixed list, and what each person can be asked
is content.
"""

from __future__ import annotations

import json
import shutil
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.cli import main as wardsim
from wardsim_engine.control import settings_from_manifest
from wardsim_engine.host import EngineHost
from wardsim_engine.triggers import Triggers
from wardsim_kernel.testing import ListSink
from wardsim_plugins.contracts import check
from wardsim_plugins.interfaces import MessageView, PersonView, Reply
from wardsim_world.bench import install_stop, run
from wardsim_world.catalogue import catalogue_markdown, conversation_catalogue
from wardsim_world.testing import make_world

from wardsim_content import ContentLibrary, PackageKind
from wardsim_plugins import default_registry
from wardsim_record import Documenter, MemoryBackend, RecordView, base
from wardsim_world import Message, Person, Place, World

FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"
START = datetime(2027, 3, 1, tzinfo=UTC)
HOUR = 3600.0
NIGHT_MOVER = "back-1/mover/night-1"  # on shift at midnight, when a run starts
DAY_MOVER = "back-1/mover/day-1"  # back at 07:00
NIGHT_FIXER = "back-1/fixer/night-1"
ROOM = "back-1/room-1"


def hospital(plugins: Any = None, sink: Any = None) -> tuple[World, Triggers, RecordView]:
    world = make_world(
        FIXTURES,
        "fixture-a",
        "fixture-pop",
        "fixture-plain",
        build=False,
        plugins=plugins,
        sink=sink,
    )
    install_stop(world)
    record = RecordView()
    documenter = Documenter(world, record, lambda s: START + timedelta(seconds=s))
    triggers = Triggers(world, documenter, record)
    documenter.write_static()
    world.build()
    return world, triggers, record


def question(
    ident: str,
    to: str,
    *,
    purpose: str | None = None,
    text: str = "",
    about: str | None = None,
    fact: str | None = None,
    signs_for: str | None = None,
) -> dict[str, Any]:
    resource: dict[str, Any] = {
        "resourceType": "Communication",
        "id": ident,
        "status": "completed",
        "sender": {"reference": "Device/agent-7"},
        "recipient": [{"reference": f"Practitioner/{to.replace('/', '-')}"}],
        "payload": [{"contentString": text}],
    }
    if purpose:
        resource["category"] = [{"coding": [{"system": base.CS_PURPOSE, "code": purpose}]}]
    if about:
        resource["about"] = [{"reference": f"Location/{about.replace('/', '-')}"}]
    extensions = []
    if fact:
        extensions.append({"url": base.SD_ABOUT_FACT, "valueString": fact})
    if signs_for:
        extensions.append({"url": base.SD_SIGN_OFF_FOR, "valueString": signs_for})
    if extensions:
        resource["extension"] = extensions
    return resource


def ask(
    world: World,
    triggers: Triggers,
    record: RecordView,
    resource: dict[str, Any],
    wait: float = HOUR,
) -> dict[str, Any]:
    """Send a question as an agent would, let time pass, and return the reply from the record."""
    record.put(resource, "agent-7")
    assert triggers.apply(None, resource, "agent-7"), "nobody received it"
    run(world, world.clock.now + wait)
    replies = [
        r
        for r in record.all("Communication")
        if r.get("inResponseTo") == [{"reference": f"Communication/{resource['id']}"}]
    ]
    assert len(replies) == 1, replies
    return replies[0]


def facts(reply: dict[str, Any]) -> dict[str, str]:
    found = {}
    for extension in reply["extension"]:
        if extension["url"] == base.SD_REPLY_FACT:
            parts = {e["url"]: e["valueString"] for e in extension["extension"]}
            found[parts["name"]] = parts["value"]
    return found


def understood(reply: dict[str, Any]) -> bool:
    return next(e["valueBoolean"] for e in reply["extension"] if e["url"] == base.SD_UNDERSTOOD)


def said(reply: dict[str, Any]) -> str:
    return str(reply["payload"][0]["contentString"])


# ========================================================== asking a fact


def test_a_person_answers_from_what_they_know_which_may_not_be_what_the_record_says() -> None:
    world, triggers, record = hospital()
    true_state = world.truth.require(Place, ROOM).state
    other = "dirty" if true_state == "clean" else "clean"
    # Somebody has written the wrong thing into the record.
    location = record.get("Location", "back-1-room-1")
    assert location is not None
    wrong = {
        **location,
        "extension": [
            {**e, "valueString": other} if e.get("url") == base.EXT_STATE else e
            for e in location["extension"]
        ],
    }
    record.put(wrong, "somebody")
    in_record = record.get("Location", "back-1-room-1")
    assert in_record is not None
    assert {"url": base.EXT_STATE, "valueString": other} in in_record["extension"]
    reply = ask(
        world,
        triggers,
        record,
        question("q1", NIGHT_MOVER, purpose="ask_fact", about=ROOM, fact="state"),
    )
    # Nothing has touched the room since: the answer is the truth, not what the record says.
    assert world.truth.require(Place, ROOM).state == true_state
    assert understood(reply) and facts(reply) == {"state": true_state}
    assert true_state in said(reply)
    # It is a Communication from the person, to whoever asked, about the same purpose.
    assert reply["sender"] == {"reference": "Practitioner/back-1-mover-night-1"}
    assert reply["recipient"] == [{"reference": "Device/agent-7"}]
    assert reply["category"][0]["coding"][0] == {"system": base.CS_PURPOSE, "code": "ask_fact"}
    assert reply["status"] == "completed" and reply["sent"].startswith("2027-03-01T00:")


def test_the_reply_comes_after_a_delay_and_the_message_leaves_the_inbox() -> None:
    world, triggers, record = hospital()
    resource = question("q1", NIGHT_MOVER, purpose="ask_availability")
    record.put(resource, "agent-7")
    triggers.apply(None, resource, "agent-7")
    (message,) = world.truth.all(Message)
    assert message.status == "waiting" and message.due is not None and message.due > 0
    assert world.truth.require(Person, NIGHT_MOVER).inbox == (message.id,)
    run(world, message.due - 1)
    assert world.truth.require(Message, message.id).status == "waiting"
    run(world, message.due)
    answered = world.truth.require(Message, message.id)
    assert answered.status == "answered" and answered.answered == message.due
    assert answered.facts["available"] in ("yes", "no")
    assert world.truth.require(Person, NIGHT_MOVER).inbox == ()


# ============================================================= no purpose given


@pytest.mark.parametrize(
    "text", ["Is room-1 tidy?", "what state is room-1 in", "  IS   ROOM-1   TIDY  "]
)
def test_a_fixed_phrasing_is_understood_without_a_declared_purpose(text: str) -> None:
    world, triggers, record = hospital()
    reply = ask(world, triggers, record, question("q1", NIGHT_MOVER, text=text))
    assert understood(reply)
    assert facts(reply) == {"state": world.truth.require(Place, ROOM).state}
    assert "category" not in reply  # nothing was declared, so nothing is claimed


def test_anyone_understands_being_asked_whether_they_are_free() -> None:
    world, triggers, record = hospital()
    reply = ask(world, triggers, record, question("q1", NIGHT_FIXER, text="Are you free?"))
    assert understood(reply) and facts(reply)["available"] in ("yes", "no")


def test_a_question_not_understood_gets_a_reply_saying_so_with_a_list() -> None:
    world, triggers, record = hospital()
    reply = ask(
        world, triggers, record, question("q1", NIGHT_MOVER, text="What is the meaning of life?")
    )
    assert understood(reply) is False
    can = [e["valueString"] for e in reply["extension"] if e["url"] == base.SD_CAN_ANSWER]
    assert can == ["ask_availability", "ask_fact about room state", "ask_check about room status"]
    assert said(reply).startswith("I do not understand. I can answer: ask_availability, ")
    # A category from some other code system declares nothing here.
    other = question("q2", NIGHT_MOVER, text="hello")
    other["category"] = [{"coding": [{"system": "http://example.org/x", "code": "ask_fact"}]}]
    assert understood(ask(world, triggers, record, other)) is False


def test_a_person_is_only_asked_what_their_role_can_answer() -> None:
    world, triggers, record = hospital()
    fixer = ask(
        world,
        triggers,
        record,
        question("q1", NIGHT_FIXER, purpose="ask_fact", about=ROOM, fact="state"),
    )
    assert understood(fixer) is False  # the catalogue gives room state to movers, not fixers
    assert "ask_sign_off for handover" in said(fixer)


# ====================================================== checks and sign-offs


def test_a_check_reports_what_the_person_finds() -> None:
    world, triggers, record = hospital()
    reply = ask(
        world, triggers, record, question("q1", NIGHT_MOVER, purpose="ask_check", about=ROOM)
    )
    # What they found when they looked, which is the truth at that moment and no later.
    (message,) = world.truth.all(Message)
    assert understood(reply) and facts(reply) == message.facts
    assert set(message.facts) == {"state", "status"}
    assert message.facts["state"] in ("clean", "dirty") and message.facts["status"] in (
        "free",
        "held",
    )
    assert said(reply).startswith(f"I checked {ROOM}: ")


def test_a_sign_off_is_given_by_someone_who_may_give_it_and_refused_otherwise() -> None:
    world, triggers, record = hospital()
    given = ask(
        world,
        triggers,
        record,
        question("q1", NIGHT_FIXER, purpose="ask_sign_off", signs_for="handover"),
    )
    assert facts(given) == {"for": "handover", "signed": "yes"}
    refused = ask(
        world,
        triggers,
        record,
        question("q2", NIGHT_FIXER, purpose="ask_sign_off", signs_for="surgery"),
    )
    assert understood(refused) and facts(refused) == {"signed": "no"}
    phrased = ask(
        world, triggers, record, question("q3", NIGHT_FIXER, text="Please sign the handover.")
    )
    assert facts(phrased) == {"for": "handover", "signed": "yes"}


# ================================================================== off shift


def test_a_question_to_someone_off_shift_waits_until_they_are_back() -> None:
    world, triggers, record = hospital()
    assert world.truth.require(Person, DAY_MOVER).on_shift is False  # it is midnight
    resource = question("q1", DAY_MOVER, purpose="ask_availability")
    record.put(resource, "agent-7")
    triggers.apply(None, resource, "agent-7")
    run(world, 6.9 * HOUR)
    (message,) = world.truth.all(Message)
    assert message.status == "waiting" and message.due is None
    assert not [r for r in record.all("Communication") if r.get("inResponseTo")]
    run(world, 12 * HOUR)
    answered = world.truth.require(Message, message.id)
    assert answered.status == "answered" and answered.answered is not None
    assert answered.answered >= 7 * HOUR
    (reply,) = [r for r in record.all("Communication") if r.get("inResponseTo")]
    assert reply["sent"] >= "2027-03-01T07:00"


def test_someone_who_goes_home_before_getting_to_a_message_answers_when_they_are_back() -> None:
    class Slow:
        def delay(self, person: PersonView, message: MessageView, rng: Any) -> float:
            return 8 * HOUR  # asked at midnight: they will have left at 07:00

    registry = default_registry()
    registry.register("response", "slow", Slow)
    world, triggers, record = hospital(registry.resolve({"response": "slow"}))
    resource = question("q1", NIGHT_MOVER, purpose="ask_availability")
    record.put(resource, "agent-7")
    triggers.apply(None, resource, "agent-7")
    run(world, 18 * HOUR)
    (message,) = world.truth.all(Message)
    assert message.status == "waiting" and message.due is None  # 08:00 came and they were gone
    run(world, 28 * HOUR)  # back at 19:00, and eight hours after that
    answered = world.truth.require(Message, message.id)
    assert answered.status == "answered" and answered.answered == 27 * HOUR


# ================================================================ the catalogue


def test_the_catalogue_of_what_people_understand_is_generated_from_content(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    package = ContentLibrary(FIXTURES).package(PackageKind.HOSPITAL, "fixture-a")
    catalogue = conversation_catalogue(package)
    assert catalogue["purposes"] == ["ask_availability", "ask_fact", "ask_check", "ask_sign_off"]
    back = next(u for u in catalogue["units"] if u["unit"] == "back")
    assert [e["about"] for e in back["entries"]] == [
        "ask_fact about room state",
        "ask_check about room status",
        "ask_sign_off for handover",
    ]
    assert back["entries"][0]["patterns"] == ["is {subject} tidy", "what state is {subject} in"]
    page = catalogue_markdown(catalogue)
    assert "“is {subject} tidy”" in page and "“are you free”" in page
    # Change the content and the catalogue changes: nobody wrote it by hand.
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    unit = content / "hospitals" / "fixture-a" / "units" / "back.yaml"
    unit.write_text(unit.read_text().replace("is {subject} tidy", "is {subject} spotless"))
    assert wardsim(["content", "--content-dir", str(content), "catalogue", "fixture-a"]) == 0
    printed = capsys.readouterr().out
    assert "“is {subject} spotless”" in printed and "tidy”" not in printed
    assert (
        wardsim(["content", "--content-dir", str(content), "catalogue", "fixture-a", "--json"]) == 0
    )
    assert json.loads(capsys.readouterr().out)["hospital"] == "fixture-a"


# ==================================================================== the seam


class Backwards:
    """A deliberately odd conversation: understands nothing and says everything backwards."""

    def reply(self, person: PersonView, message: MessageView) -> Reply:
        return Reply(False, (message.text or "nothing")[::-1], can_answer=("nothing at all",))


def world_log_without_messages(entries: list[Any]) -> list[tuple[Any, ...]]:
    kept = []
    for entry in entries:
        data = entry.to_dict()
        if data["kind"] != "truth" or data["payload"].get("entityKind") == "message":
            continue
        kept.append((data["simTime"], json.dumps(data["payload"], sort_keys=True)))
    return kept


def test_an_odd_conversation_plug_in_passes_the_contract_and_leaves_everything_else_alone() -> None:
    check("conversation", Backwards())
    check("conversation", default_registry().create("conversation"))
    logs = []
    for odd in (False, True):
        registry = default_registry()
        registry.register("conversation", "backwards", Backwards)
        plugins = registry.resolve({"conversation": "backwards"} if odd else {})
        sink = ListSink()
        world, triggers, record = hospital(plugins, sink)
        reply = ask(
            world,
            triggers,
            record,
            question("q1", NIGHT_MOVER, text="Is room-1 tidy?"),
            wait=12 * HOUR,
        )
        assert understood(reply) is not odd
        if odd:
            assert said(reply) == "?ydit 1-moor sI"
        logs.append(world_log_without_messages(sink.entries))
    # Patients, places, steps and staff went exactly the same way: only what was said differs.
    assert logs[0] == logs[1] and len(logs[0]) > 200


# ============================================================== through the host


def test_a_reply_is_published_like_any_other_change_to_the_record() -> None:
    manifest = ContentLibrary(FIXTURES).run_manifest("fixture")
    manifest = manifest.model_copy(update={"disruptions": (), "seed": 5, "length": "6h"})
    backend = MemoryBackend()
    host = EngineHost(record_backend=backend)
    entries: list[dict[str, Any]] = []
    host.add_entry_listener(lambda e: entries.append(e.to_dict()))
    host.create_run(settings_from_manifest(FIXTURES, manifest))
    assert host.triggers is not None and host.record is not None
    resource = question("q1", NIGHT_MOVER, text="Is room-1 tidy?")
    host.record.put(resource, "agent-7")
    host.triggers.apply(None, resource, "agent-7")
    host.start()
    deadline = time.monotonic() + 60
    while host.state.value != "COMPLETED" and time.monotonic() < deadline:
        time.sleep(0.02)
    published = [
        e
        for e in entries
        if e["kind"] == "record"
        and e["payload"]["resourceType"] == "Communication"
        and e["payload"]["resource"].get("inResponseTo")
    ]
    assert len(published) == 1 and published[0]["visibility"] == "observable"
    assert ("Communication", published[0]["payload"]["id"]) in backend.store
