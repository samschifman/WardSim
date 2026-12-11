# SPDX-License-Identifier: Apache-2.0
"""The gateway with the real engine behind it: an agent's write has its effect in the world
before the agent is answered (phase H15)."""

from __future__ import annotations

import asyncio
import json
import shutil
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from wardsim_api.gateway import Gateway
from wardsim_api.identity import Caller
from wardsim_api.testing import FakeFhirServer
from wardsim_engine.control import ControlFace
from wardsim_engine.events import EventPublisher
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost
from wardsim_fhir.client import upsert_bundle

from wardsim_kernel import EntryKind, History, RunBundle, Visibility
from wardsim_record import FhirServerBackend, base
from wardsim_world import Message, Person, Place, Request

OPERATOR = {"id": "sam", "role": "operator"}
AGENT = Caller(id="agent-7", role="agent")
FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)
FHIR = {"content-type": "application/fhir+json"}


class DirectLink:
    """The gateway's messages delivered straight to the engine's gateway face, as the bus would."""

    def __init__(self, face: GatewayFace) -> None:
        self.face = face

    async def started(self, message: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(self.face.handle, "started", message)

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(self.face.handle, "changed", message)

    async def finished(self, message: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(self.face.handle, "finished", message)

    async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(self.face.handle, "outcome", message)

    async def read(self, message: dict[str, Any]) -> None:
        await asyncio.to_thread(self.face.handle, "read", message)


class _Bus:
    def __init__(self, sent: list[dict[str, Any]]) -> None:
        self.sent = sent

    def publish_sync(self, subject: str, data: bytes) -> None:
        self.sent.append(json.loads(data))


class Rig:
    """A fixture hospital, running and held at midnight, with a gateway in front of its record."""

    def __init__(self, tmp: Path) -> None:
        content = tmp / "content"
        shutil.copytree(FIXTURES, content)
        run = content / "runs" / "fixture.yaml"
        run.write_text(
            run.read_text()
            .replace("length: 7d", "length: 1d")
            .replace("disruptions: [fixture-rush]", "")
        )
        self.server = FakeFhirServer()
        transport = httpx.MockTransport(self.server)
        sync = httpx.Client(transport=transport, base_url="http://fake/fhir")

        def upsert(resources: list[dict[str, Any]]) -> None:
            response = sync.post("/", json=upsert_bundle(resources))
            assert response.status_code == 200, response.text

        self.host = EngineHost(runs_dir=tmp / "runs", record_backend=FhirServerBackend(upsert))
        self.events: list[dict[str, Any]] = []
        EventPublisher(_Bus(self.events), self.host)
        self.control = ControlFace(self.host, content_dir=content)
        assert (
            self.control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})["status"]
            == "ok"
        )
        self.bundle_path = self.host.bundle.path  # type: ignore[union-attr]
        # Hold the clock at the first instant, as an agent mid-thought would.
        self.control.handle("work_start", {"caller": OPERATOR, "id": "hold", "ttlSeconds": 300})
        self.control.handle("start", {"caller": OPERATOR})
        deadline = time.monotonic() + 5
        while self.host.read_clock()["clockState"] != "holding" and time.monotonic() < deadline:
            time.sleep(0.01)
        http = httpx.AsyncClient(transport=transport, base_url="http://fake/fhir")
        self.gateway = Gateway(http, DirectLink(GatewayFace(self.host)))

    def call(self, method: str, path: str, body: Any = None) -> Any:
        content = b"" if body is None else json.dumps(body).encode()
        return asyncio.run(self.gateway.handle(method, path, "", FHIR, content, AGENT))

    def finish(self) -> None:
        self.control.handle("work_finish", {"caller": OPERATOR, "id": "hold"})
        deadline = time.monotonic() + 60
        while (self.host.state.value != "COMPLETED" or self.host.bundle is not None) and (
            time.monotonic() < deadline
        ):
            time.sleep(0.05)
        assert self.host.state.value == "COMPLETED"


@pytest.fixture()
def rig(tmp_path: Path) -> Iterator[Rig]:
    rig = Rig(tmp_path)
    yield rig
    if rig.host.clock is not None:
        rig.host.clock.stop()


def test_the_record_agents_read_is_the_one_the_engine_wrote(rig: Rig) -> None:
    result = rig.call("GET", "Location/back-1-room-1")
    assert result.status == 200
    room = json.loads(result.content)
    assert room["partOf"] == {"reference": "Location/back-1"}
    assert rig.host.clock is not None and rig.host.clock.now == 0.0  # held; a read moves nothing


def test_a_communication_to_a_person_reaches_their_inbox(rig: Rig) -> None:
    message = {
        "resourceType": "Communication",
        "status": "completed",
        "recipient": [{"reference": "Practitioner/back-1-mover-night-1"}],
        "category": [{"coding": [{"system": base.CS_PURPOSE, "code": "ask_availability"}]}],
        "payload": [{"contentString": "Are you free to move a patient?"}],
    }
    result = rig.call("POST", "Communication", message)
    assert result.status == 201
    world = rig.host.world
    assert world is not None
    person = world.truth.require(Person, "back-1/mover/night-1")
    assert len(person.inbox) == 1
    delivered = world.truth.require(Message, person.inbox[0])
    assert delivered.sender == "agent-7" and delivered.purpose == "ask_availability"
    assert delivered.text == "Are you free to move a patient?" and delivered.status == "waiting"
    assert delivered.origin == f"Communication/{json.loads(result.content)['id']}"
    # The effect was in place before the agent was answered, and the clock had not moved.
    assert rig.host.clock is not None and rig.host.clock.now == 0.0
    assert rig.host.clock.in_flight() == ["hold"]  # the gateway's own lease has been released


def test_a_task_written_by_an_agent_joins_the_queue_and_is_worked(rig: Rig) -> None:
    world = rig.host.world
    assert world is not None
    rig.host.run_on_engine(
        lambda: world.apply_change(
            {"change": "set_state", "unit": "back-1", "place": "room", "state": "dirty"}
        )
    )
    ask = {
        "resourceType": "Task",
        "status": "requested",
        "intent": "order",
        "code": {"coding": [{"system": base.CS_SERVICE, "code": "svc-haul"}]},
        "focus": {"reference": "Location/back-1-room-1"},
    }
    result = rig.call("POST", "Task", ask)
    assert result.status == 201
    task_id = json.loads(result.content)["id"]
    asked = [r for r in world.truth.all(Request) if r.origin == f"Task/{task_id}"]
    assert (
        len(asked) == 1 and asked[0].service == "svc-haul" and asked[0].subject == "back-1/room-1"
    )
    # The engine has already said so on the Task, on the same server, with no conflict.
    stored = rig.server.current("Task", task_id)
    assert (
        stored is not None
        and stored["status"] == "in-progress"
        and stored["meta"]["versionId"] == "2"
    )

    rig.finish()
    done = rig.server.current("Task", task_id)
    assert done is not None and done["status"] == "completed"
    assert world.truth.require(Place, "back-1/room-1").state in {"clean", "dirty"}
    # Done, and retired from memory once in the log (H27): the log has its last version.
    finished = History(RunBundle(rig.bundle_path).log()).get(Request, asked[0].id)
    assert finished is not None and world.truth.get(Request, asked[0].id) is None
    assert (
        finished.status == "done" and finished.closed is not None and finished.closed > 0
    )  # it took time


def test_a_senseless_but_valid_write_is_stored_and_has_no_effect(rig: Rig) -> None:
    world = rig.host.world
    assert world is not None
    before = world.truth.dump()
    odd = {
        "resourceType": "Task",
        "status": "requested",
        "intent": "order",
        "code": {"coding": [{"system": base.CS_SERVICE, "code": "a-service-nobody-offers"}]},
        "focus": {"reference": "Location/back-1-room-1"},
        "description": "Please make it Tuesday.",
    }
    result = rig.call("POST", "Task", odd)
    assert result.status == 201
    assert rig.server.current("Task", json.loads(result.content)["id"]) is not None  # stored
    assert world.truth.dump() == before  # and nothing in the world changed
    observation = {
        "resourceType": "Observation",
        "status": "final",
        "code": {"text": "mood of the corridor"},
    }
    assert rig.call("POST", "Observation", observation).status == 201
    assert world.truth.dump() == before


def test_every_read_and_write_is_recorded_against_the_caller(rig: Rig) -> None:
    rig.call("GET", "Location/back-1")
    result = rig.call(
        "PUT",
        "Task/agents-own",
        {"resourceType": "Task", "id": "agents-own", "status": "requested", "intent": "order"},
    )
    assert result.status == 201
    rig.call(
        "PUT",
        "Task/agents-own",
        {"resourceType": "Task", "id": "agents-own", "status": "requested", "intent": "order"},
    )
    rig.finish()
    log = list(RunBundle(rig.bundle_path).log())
    requests = [e for e in log if e.kind is EntryKind.AGENT_REQUEST]
    assert [(e.payload["kind"], e.payload["method"], e.actor) for e in requests] == [
        ("read", "GET", "agent-7"),
        ("write", "PUT", "agent-7"),
        ("write", "PUT", "agent-7"),
    ]
    assert all(e.visibility is Visibility.INTERNAL for e in requests)
    # The agent's write is in the record, observable to others, once — the repeat changed nothing.
    written = [
        e
        for e in log
        if e.kind is EntryKind.RECORD and e.payload["id"] == "agents-own" and e.actor == "agent-7"
    ]
    assert len(written) == 1 and written[0].visibility is Visibility.OBSERVABLE
    assert written[0].cause == requests[1].seq


def test_with_no_run_the_gateway_is_a_plain_proxy(tmp_path: Path) -> None:
    server = FakeFhirServer()
    host = EngineHost()
    http = httpx.AsyncClient(transport=httpx.MockTransport(server), base_url="http://fake/fhir")
    gateway = Gateway(http, DirectLink(GatewayFace(host)))
    body = json.dumps({"resourceType": "Task", "status": "requested", "intent": "order"}).encode()
    result = asyncio.run(gateway.handle("POST", "Task", "", FHIR, body, AGENT))
    assert result.status == 201 and len(server.history) == 1


# ------------------------------------------------------------- over HTTP


@pytest.fixture()
def http_client(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[TestClient, FakeFhirServer, AsyncMock]]:
    identities = {"agent-token": {"id": "agent-7", "role": "agent"}}
    monkeypatch.setenv("WARDSIM_IDENTITIES", json.dumps(identities))
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        nc.drain = AsyncMock()
        reply = MagicMock()
        reply.data = json.dumps({"status": "ok", "run": False}).encode()
        nc.request = AsyncMock(return_value=reply)
        mock_nats.connect = AsyncMock(return_value=nc)

        from wardsim_api.main import app

        server = FakeFhirServer()
        with TestClient(app) as client:
            app.state.fhir_http = httpx.AsyncClient(
                transport=httpx.MockTransport(server), base_url="http://fake/fhir"
            )
            yield client, server, nc
            app.state.fhir_http = None


def test_the_world_face_takes_every_fhir_method_over_http(http_client: Any) -> None:
    client, server, nc = http_client
    token = {"Authorization": "Bearer agent-token"}
    created = client.post(
        "/fhir/Task",
        json={"resourceType": "Task", "status": "requested", "intent": "order"},
        headers=token,
    )
    assert created.status_code == 201
    rid = created.json()["id"]
    assert client.get(f"/fhir/Task/{rid}", headers=token).json()["status"] == "requested"
    updated = client.put(
        f"/fhir/Task/{rid}",
        json={"resourceType": "Task", "id": rid, "status": "completed", "intent": "order"},
        headers=token,
    )
    assert updated.status_code == 200
    patch_body = json.dumps([{"op": "replace", "path": "/status", "value": "on-hold"}])
    patched = client.patch(
        f"/fhir/Task/{rid}",
        content=patch_body,
        headers={**token, "Content-Type": "application/json-patch+json"},
    )
    assert patched.status_code == 200 and server.current("Task", rid)["status"] == "on-hold"
    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": []}
    assert client.post("/fhir", json=bundle, headers=token).status_code == 200
    assert client.delete(f"/fhir/Task/{rid}", headers=token).status_code == 200
    refused = client.post(
        "/fhir/Subscription", json={"resourceType": "Subscription"}, headers=token
    )
    assert refused.status_code == 422
    assert "does not support FHIR Subscriptions" in refused.json()["issue"][0]["diagnostics"]
    subjects = [call.args[0] for call in nc.request.call_args_list]
    assert {
        "wardsim.gateway.started",
        "wardsim.gateway.changed",
        "wardsim.gateway.finished",
    } <= set(subjects)
    sent = json.loads(nc.request.call_args_list[0].args[1])
    assert sent["caller"] == {"id": "agent-7", "role": "agent"}


def test_the_world_face_requires_an_identity(http_client: Any) -> None:
    client, server, _ = http_client
    assert client.get("/fhir/Task/x").status_code == 401
    assert (
        client.post("/fhir/Task", json={}, headers={"Authorization": "Bearer nobody"}).status_code
        == 401
    )
    assert server.requests == []


def test_an_agents_write_and_the_events_it_causes_share_an_id(rig: Rig) -> None:
    """H37, decision 8: an agent system tells its own echo from a new event."""
    ask = {
        "resourceType": "Task",
        "status": "requested",
        "intent": "order",
        "code": {"coding": [{"system": base.CS_SERVICE, "code": "svc-haul"}]},
        "focus": {"reference": "Location/back-1-room-1"},
    }
    result = rig.call("POST", "Task", ask)
    assert result.status == 201
    request_id = result.headers["x-wardsim-request"]
    task_id = json.loads(result.content)["id"]
    rig.finish()
    caused = [e for e in rig.events if e.get("causedby") == request_id]
    # The write itself, and what the engine did about it at once: the Task taken in hand.
    subjects = {e["subject"] for e in caused}
    assert f"Task/{task_id}" in subjects
    versions = [e["data"].get("status") for e in caused if e["subject"] == f"Task/{task_id}"]
    assert "in-progress" in versions
    # Nothing else names it.
    assert all(e.get("causedby") in (None, request_id) for e in rig.events)


def test_q15_a_write_is_applied_once_and_once_asked_about_and_unseen_is_refused(rig: Rig) -> None:
    face = GatewayFace(rig.host)
    task = {"resourceType": "Task", "id": "q15", "status": "requested", "intent": "order"}

    def message(request_id: str) -> dict[str, Any]:
        after = {**task, "meta": {"versionId": "1"}}
        change = {"type": "Task", "id": "q15", "version": 1, "before": None, "after": after}
        return {"requestId": request_id, "method": "PUT", "path": "/Task/q15",
                "caller": AGENT.as_body(), "changes": [change]}  # fmt: skip

    assert face.handle("changed", message("r-1"))["again"] is False
    assert face.handle("changed", message("r-1"))["again"] is True  # delivered twice, applied once
    assert face.handle("outcome", {"requestId": "r-1"})["outcome"] == "applied"
    assert face.handle("outcome", {"requestId": "r-2"})["outcome"] == "refused"
    late = face.handle("changed", message("r-2"))
    assert late["status"] == "error" and late["code"] == "refused"
    rig.finish()
    log = list(RunBundle(rig.bundle_path).log())
    ids = [e.payload.get("requestId") for e in log if e.kind is EntryKind.AGENT_REQUEST]
    assert ids.count("r-1") == 1 and ids.count("r-2") == 0


# ============================================================ after the review of R2


def _note(text: str) -> dict[str, Any]:
    return {
        "resourceType": "Communication",
        "status": "completed",
        "recipient": [{"reference": "Practitioner/back-1-mover-night-1"}],
        "category": [{"coding": [{"system": base.CS_PURPOSE, "code": "ask_availability"}]}],
        "payload": [{"contentString": text}],
    }


def test_r2_3_a_write_made_in_another_run_is_not_applied_in_this_one(rig: Rig) -> None:
    face = GatewayFace(rig.host)
    started = face.handle("started", {"requestId": "r-a", "path": "/Communication",
                                      "caller": AGENT.as_body()})  # fmt: skip
    assert started["runId"] == rig.host.run_id
    face.handle("finished", {"requestId": "r-a"})
    after = {**_note("from the run before"), "id": "c-old", "meta": {"versionId": "1"}}
    message = {
        "requestId": "r-a",
        "runId": "run-that-ended",
        "method": "POST",
        "path": "/Communication",
        "caller": AGENT.as_body(),
        "changes": [{"type": "Communication", "id": "c-old", "version": 1, "before": None,
                     "after": after}],
    }  # fmt: skip
    answer = face.handle("changed", message)
    assert answer["status"] == "error" and answer["code"] == "stale"
    assert face.handle("outcome", {"requestId": "r-a", "runId": "run-that-ended"})["code"] == (
        "stale"
    )
    world = rig.host.world
    assert world is not None
    assert not world.truth.require(Person, "back-1/mover/night-1").inbox


def test_r2_4_a_write_slow_to_settle_is_not_undone_while_the_engine_applies_it(rig: Rig) -> None:
    face = GatewayFace(rig.host)
    face.settle_timeout = 0.05
    apply = face._apply

    def slow(body: dict[str, Any], who: str) -> list[str]:
        time.sleep(0.3)  # longer than the gateway is willing to wait
        return apply(body, who)

    face._apply = slow  # type: ignore[method-assign]
    answers: list[tuple[str, dict[str, Any]]] = []

    class Watched(DirectLink):
        async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
            answers.append(("changed", answer := await super().changed(message)))
            return answer

        async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
            answers.append(("outcome", answer := await super().outcome(message)))
            return answer

    rig.gateway = Gateway(rig.gateway._http, Watched(face))
    result = rig.call("POST", "Communication", _note("slow to arrive"))
    # The engine said it had no answer yet, not no; the gateway asked, and was told it applied.
    assert [(kind, a.get("code") or a.get("outcome")) for kind, a in answers] == [
        ("changed", "unavailable"),
        ("outcome", "applied"),
    ]
    world = rig.host.world
    assert world is not None
    inbox = world.truth.require(Person, "back-1/mover/night-1").inbox
    assert len(inbox) == 1  # the engine applied it
    assert result.status == 201  # so the write stands, and the agent is not told to send it again
    rid = json.loads(result.content)["id"]
    assert rig.server.current("Communication", rid) is not None
