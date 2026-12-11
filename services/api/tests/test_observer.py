# SPDX-License-Identifier: Apache-2.0
"""The observer face: the judge and the operator can see everything; agents cannot (phase H16)."""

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
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost
from wardsim_engine.observer import ObserverFace
from wardsim_engine.runlist import RunList

OPERATOR = {"id": "sam", "role": "operator"}
JUDGE = {"id": "judge", "role": "observer"}
AGENT = {"id": "agent-7", "role": "agent"}
FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)
QUERIES = ["runs", "run", "log", "truth", "record", "measures", "health"]


class Link:
    def __init__(self, face: GatewayFace) -> None:
        self.face = face

    async def started(self, m: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(self.face.handle, "started", m)

    async def changed(self, m: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(self.face.handle, "changed", m)

    async def finished(self, m: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(self.face.handle, "finished", m)

    async def read(self, m: dict[str, Any]) -> None:
        await asyncio.to_thread(self.face.handle, "read", m)


@pytest.fixture(scope="module")
def finished(tmp_path_factory: pytest.TempPathFactory) -> tuple[ObserverFace, EngineHost, str]:
    """A fixture hospital run for a day, with one agent read and one agent write on the way."""
    tmp = tmp_path_factory.mktemp("observer")
    content = tmp / "content"
    shutil.copytree(FIXTURES, content)
    run = content / "runs" / "fixture.yaml"
    run.write_text(
        run.read_text()
        .replace("length: 7d", "length: 1d")
        .replace("disruptions: [fixture-rush]", "")
    )
    host = EngineHost(runs_dir=tmp / "runs", run_list=RunList())
    control = ControlFace(host, content_dir=content)
    run_id = control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})["runId"]
    control.handle("work_start", {"caller": OPERATOR, "id": "hold", "ttlSeconds": 300})
    control.handle("start", {"caller": OPERATOR})
    server = FakeFhirServer()
    http = httpx.AsyncClient(transport=httpx.MockTransport(server), base_url="http://fake/fhir")
    gateway = Gateway(http, Link(GatewayFace(host)))
    headers = {"content-type": "application/fhir+json", "traceparent": "00-trace-of-agent-7-01"}
    agent = Caller(id="agent-7", role="agent")
    asyncio.run(gateway.handle("GET", "Task", "status=requested", headers, b"", agent))
    task = json.dumps(
        {"resourceType": "Task", "id": "by-agent", "status": "requested", "intent": "order"}
    ).encode()
    asyncio.run(gateway.handle("PUT", "Task/by-agent", "", headers, task, agent))
    control.handle("work_finish", {"caller": OPERATOR, "id": "hold"})
    deadline = time.monotonic() + 60
    while (
        host.state.value != "COMPLETED" or host.bundle is not None
    ) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert host.state.value == "COMPLETED"
    return ObserverFace(host), host, run_id


def ask(
    face: ObserverFace, name: str, caller: dict[str, str] = JUDGE, **body: Any
) -> dict[str, Any]:
    return face.handle(name, {**body, "caller": caller})


# ================================================================ what a judge sees


def test_a_judge_reads_a_finished_runs_bundle_without_touching_the_engine(finished: Any) -> None:
    face, _, run_id = finished
    listed = ask(face, "runs")
    assert [r["runId"] for r in listed["runs"]] == [run_id] and listed["runs"][0][
        "state"
    ] == "COMPLETED"
    run = ask(face, "run", runId=run_id)
    summary = run["run"]
    assert summary["runId"] == run_id and summary["entries"] > 1000
    assert {p["id"] for p in summary["packages"]} == {"fixture-a", "fixture-pop", "fixture-plain"}
    assert set(run["measures"]) == {
        "front-1",
        "back-1",
    }  # written into the bundle when the run ended
    assert ask(face, "run", runId="no-such-run")["code"] == "not_found"


def test_the_log_says_what_happened_when_and_who_did_it(finished: Any) -> None:
    face, _, run_id = finished
    first = ask(face, "log", runId=run_id, limit=5)["entries"]
    assert [e["seq"] for e in first] == [1, 2, 3, 4, 5]
    assert set(first[0]) == {
        "seq",
        "simTime",
        "wallTime",
        "kind",
        "visibility",
        "actor",
        "cause",
        "payload",
    }
    later = ask(face, "log", runId=run_id, since=first[-1]["seq"], limit=3)["entries"]
    assert [e["seq"] for e in later] == [6, 7, 8]
    truth = ask(face, "log", runId=run_id, kinds=["truth"], limit=10)["entries"]
    assert truth and {e["kind"] for e in truth} == {"truth"}


def test_a_trace_id_set_by_a_caller_appears_against_its_reads_and_writes(finished: Any) -> None:
    face, _, run_id = finished
    mine = ask(face, "log", runId=run_id, kinds=["agent_request"], actor="agent-7")["entries"]
    assert [(e["payload"]["kind"], e["payload"]["method"]) for e in mine] == [
        ("read", "GET"),
        ("write", "PUT"),
    ]
    assert {e["payload"]["traceparent"] for e in mine} == {"00-trace-of-agent-7-01"}
    assert all(e["actor"] == "agent-7" for e in mine)


def test_the_truth_and_the_record_can_be_read_side_by_side(finished: Any) -> None:
    face, _, _ = finished
    rooms = ask(face, "truth", kind="place", where={"place_kind": "room"})["entities"]
    assert len(rooms) == 3 and {r["status"] for r in rooms} <= {"free", "held"}
    board = ask(face, "record", type="Location", id="back-1-room-1")["resources"]
    assert board and board[0]["operationalStatus"]["code"] in {"O", "U"}
    # The record keeps every patient; the truth only those still in the building (H27).
    in_building = {p["id"] for p in ask(face, "truth", kind="patient")["entities"]}
    on_record = ask(face, "record", type="Patient")["resources"]
    # Whether anyone is still in the building when the run ends depends on the agent's timing;
    # that the record keeps everyone the truth does, and more, does not.
    assert on_record and {r["id"] for r in on_record} >= {i.replace("/", "-") for i in in_building}
    assert ask(face, "record", type="Task", id="by-agent")["resources"][0]["status"] == "requested"


def test_measures_are_counts_times_and_durations_with_no_judgement(finished: Any) -> None:
    face, _, _ = finished
    measures = ask(face, "measures")["measures"]
    assert measures["front-1"]["arrivals"]["count"] > 30
    assert measures["front-1"]["wait-to-be-seen"]["seconds"]["median"] > 0
    text = json.dumps(measures).lower()
    assert not any(
        word in text for word in ("target", "threshold", "score", "breach", "good", "bad")
    )


def test_health_is_about_the_simulator_not_the_hospital(finished: Any) -> None:
    face, _, _ = finished
    health = ask(face, "health")
    assert health["clock"]["runState"] == "COMPLETED" and health["logEntries"] > 1000
    assert health["recordBatchesSent"] > 0 and health["recordPending"] == 0


# ================================================================= the closed door


@pytest.mark.parametrize("query", QUERIES)
def test_an_agent_is_refused_on_every_observer_query(finished: Any, query: str) -> None:
    face, _, run_id = finished
    refused = ask(face, query, AGENT, runId=run_id)
    assert refused == {
        "status": "error",
        "reason": "the observer face is closed to this caller",
        "code": "forbidden",
    }
    assert ask(face, query, {"id": "nobody", "role": ""}, runId=run_id)["code"] == "forbidden"
    assert face.handle(query, {"runId": run_id})["code"] == "forbidden"  # no caller at all
    assert ask(face, query, OPERATOR, runId=run_id)["status"] == "ok"


def test_an_unknown_query_is_an_error() -> None:
    assert ask(ObserverFace(EngineHost()), "secrets")["code"] == "unknown"


# ====================================================================== over HTTP


@pytest.fixture()
def http(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[TestClient, AsyncMock]]:
    identities = {
        "agent-token": {"id": "agent-7", "role": "agent"},
        "judge-token": {"id": "judge", "role": "observer"},
        "op-token": {"id": "sam", "role": "operator"},
    }
    monkeypatch.setenv("WARDSIM_IDENTITIES", json.dumps(identities))
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        nc.drain = AsyncMock()
        reply = MagicMock()
        reply.data = json.dumps({"status": "ok", "entries": []}).encode()
        nc.request = AsyncMock(return_value=reply)
        mock_nats.connect = AsyncMock(return_value=nc)

        from wardsim_api.main import app

        with TestClient(app) as client:
            yield client, nc


ENDPOINTS = ["runs", "runs/r1", "log", "truth", "record", "measures", "health", "live"]


@pytest.mark.parametrize("endpoint", ENDPOINTS)
def test_an_agent_identity_is_refused_on_every_observer_endpoint(http: Any, endpoint: str) -> None:
    client, nc = http
    refused = client.get(
        f"/api/observer/{endpoint}", headers={"Authorization": "Bearer agent-token"}
    )
    assert refused.status_code == 403
    assert client.get(f"/api/observer/{endpoint}").status_code == 401
    nc.request.assert_not_called()  # refused before the engine is asked
    for token in ("judge-token", "op-token"):
        ok = client.get(f"/api/observer/{endpoint}", headers={"Authorization": f"Bearer {token}"})
        assert ok.status_code == 200


def test_the_observer_endpoints_pass_the_query_and_the_caller_on(http: Any) -> None:
    client, nc = http
    judge = {"Authorization": "Bearer judge-token"}
    client.get(
        "/api/observer/log?runId=r1&since=10&limit=5&kind=truth&kind=record&actor=agent-7",
        headers=judge,
    )
    subject, data = nc.request.call_args.args[0], json.loads(nc.request.call_args.args[1])
    assert subject == "wardsim.observer.log"
    assert data == {
        "runId": "r1",
        "since": 10,
        "limit": 5,
        "kinds": ["truth", "record"],
        "actor": "agent-7",
        "caller": {"id": "judge", "role": "observer"},
    }
    client.get("/api/observer/record?type=Location&id=room-1", headers=judge)
    assert json.loads(nc.request.call_args.args[1])["type"] == "Location"


def test_the_observer_stream_is_refused_to_agents_and_carries_entries(http: Any) -> None:
    import asyncio

    client, nc = http
    assert (
        client.get(
            "/api/observer/stream", headers={"Authorization": "Bearer agent-token"}
        ).status_code
        == 403
    )
    assert client.get("/api/observer/stream").status_code == 401
    nc.subscribe.assert_not_called()

    class _Message:
        data = json.dumps({"runId": "r1", "entry": {"seq": 41, "kind": "truth"}}).encode()

    class _Sub:
        def __init__(self) -> None:
            self.sent = False

        async def next_msg(self) -> Any:
            if not self.sent:
                self.sent = True
                return _Message()
            raise asyncio.CancelledError

        async def unsubscribe(self) -> None:
            pass

    nc.subscribe = AsyncMock(return_value=_Sub())
    with client.stream(
        "GET", "/api/observer/stream", headers={"Authorization": "Bearer judge-token"}
    ) as response:
        assert response.status_code == 200
        text = "".join(response.iter_text())
    assert nc.subscribe.call_args.args[0] == "wardsim.observerlog.entry"
    assert "event: entry" in text and "id: 41" in text


def test_a7_the_stream_resumes_from_where_a_client_got_to_and_fills_what_the_bus_drops(
    http: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio
    import re
    import shutil

    fixture = (
        Path(__file__).resolve().parents[3] / "engine/wardsim_kernel/tests/fixtures/view-bundle"
    )
    shutil.copytree(fixture, tmp_path / "run-fixture")
    monkeypatch.setenv("WARDSIM_RUNS_DIR", str(tmp_path))
    from wardsim_contracts.view_index import entries_after

    every = {int(e["seq"]): e for e, _ in entries_after(tmp_path / "run-fixture" / "view", 0)}
    client, nc = http

    class _Message:
        def __init__(self, seq: int) -> None:
            self.data = json.dumps({"runId": "run-fixture", "entry": every[seq]}).encode()

    class _Sub:
        def __init__(self) -> None:
            self.queue = [300, 305]  # the bus dropped 301 to 304

        async def next_msg(self) -> Any:
            if self.queue:
                return _Message(self.queue.pop(0))
            raise asyncio.CancelledError

        async def unsubscribe(self) -> None:
            pass

    def ids(path: str, **headers: str) -> list[int]:
        nc.subscribe = AsyncMock(return_value=_Sub())
        with client.stream(
            "GET", path, headers={"Authorization": "Bearer judge-token", **headers}
        ) as response:
            text = "".join(response.iter_text())
        return [int(m) for m in re.findall(r"^id: (\d+)", text, re.MULTILINE)]

    last = max(every)
    # Joining live: the bus's 300, then 305; what it dropped between comes from the files.
    assert ids("/api/observer/stream") == [300, 301, 302, 303, 304, 305]
    # Saying where it got to: everything after it from the files (here, to the run's end), and
    # nothing from the bus twice.
    assert ids("/api/observer/stream?after=290&run=run-fixture") == list(range(291, last + 1))
    # A browser that reconnects says where it got to in Last-Event-ID; the same follows.
    assert ids("/api/observer/stream?run=run-fixture", **{"Last-Event-ID": "297"}) == list(
        range(298, last + 1)
    )


def _fixture_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[int, Any]:
    import shutil

    fixture = (
        Path(__file__).resolve().parents[3] / "engine/wardsim_kernel/tests/fixtures/view-bundle"
    )
    shutil.copytree(fixture, tmp_path / "run-fixture")
    monkeypatch.setenv("WARDSIM_RUNS_DIR", str(tmp_path))
    from wardsim_contracts.view_index import entries_after

    return {int(e["seq"]): e for e, _ in entries_after(tmp_path / "run-fixture" / "view", 0)}


def _stream(client: Any, nc: Any, path: str, messages: list[bytes], **headers: str) -> str:
    import asyncio

    class _Message:
        def __init__(self, data: bytes) -> None:
            self.data = data

    class _Sub:
        def __init__(self) -> None:
            self.queue = list(messages)

        async def next_msg(self) -> Any:
            if self.queue:
                return _Message(self.queue.pop(0))
            raise asyncio.CancelledError

        async def unsubscribe(self) -> None:
            pass

    nc.subscribe = AsyncMock(return_value=_Sub())
    with client.stream(
        "GET", path, headers={"Authorization": "Bearer judge-token", **headers}
    ) as response:
        return "".join(response.iter_text())


def test_r1_11_a_reconnect_resumes_from_last_event_id_not_its_first_after(
    http: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import re

    every = _fixture_run(tmp_path, monkeypatch)
    client, nc = http
    text = _stream(
        client, nc, "/api/observer/stream?after=10&run=run-fixture", [], **{"Last-Event-ID": "297"}
    )
    ids = [int(m) for m in re.findall(r"^id: (\d+)", text, re.MULTILINE)]
    assert ids == list(range(298, max(every) + 1))


def test_r1_11_the_catch_up_is_read_in_bounded_batches(
    http: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wardsim_api.routers.observer as observer

    every = _fixture_run(tmp_path, monkeypatch)
    monkeypatch.setattr(observer, "_BATCH", 7)
    sizes: list[int] = []
    real = observer._batches

    async def counted(*args: Any) -> Any:
        async for batch in real(*args):
            sizes.append(len(batch))
            yield batch

    monkeypatch.setattr(observer, "_batches", counted)
    client, nc = http
    _stream(client, nc, "/api/observer/stream?after=0&run=run-fixture", [])
    assert sizes and max(sizes) <= 7 and sum(sizes) == len(every)


def test_r1_12_another_runs_entries_are_never_sent_and_a_gap_is_said(
    http: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import re

    import wardsim_api.routers.observer as observer

    every = _fixture_run(tmp_path, monkeypatch)
    monkeypatch.setattr(observer, "_GAP_WAIT_SECONDS", 0.0)
    client, nc = http
    last = max(every)
    other = json.dumps({"runId": "run-other", "entry": {"seq": last + 1, "kind": "truth"}})
    beyond = json.dumps({"runId": "run-fixture", "entry": {"seq": last + 5, "kind": "truth"}})
    text = _stream(
        client,
        nc,
        f"/api/observer/stream?after={last - 1}&run=run-fixture",
        [other.encode(), beyond.encode()],
    )
    ids = [int(m) for m in re.findall(r"^id: (\d+)", text, re.MULTILINE)]
    assert ids == [last]  # the other run's entry left out, and nothing beyond the gap
    assert "event: gap" in text
