# SPDX-License-Identifier: Apache-2.0
"""The control face over HTTP: identity, and who may call what (phase H3)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

IDENTITIES = {
    "op-token": {"id": "sam", "role": "operator"},
    "agent-token": {"id": "agent-7", "role": "agent"},
    "judge-token": {"id": "judge", "role": "observer"},
}
OP = {"Authorization": "Bearer op-token"}
AGENT = {"Authorization": "Bearer agent-token"}


def _client() -> Iterator[TestClient]:
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        nc.drain = AsyncMock()
        mock_nats.connect = AsyncMock(return_value=nc)

        from wardsim_api.main import app

        with TestClient(app) as c:
            yield c


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("WARDSIM_IDENTITIES", json.dumps(IDENTITIES))
    yield from _client()


@pytest.fixture()
def open_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.delenv("WARDSIM_IDENTITIES", raising=False)
    monkeypatch.delenv("WARDSIM_API_TOKEN", raising=False)
    yield from _client()


def engine_says(client: TestClient, reply: dict[str, Any]) -> AsyncMock:
    msg = MagicMock()
    msg.data = json.dumps(reply).encode()
    nc = client.app.state.nc  # type: ignore[attr-defined]
    nc.request = AsyncMock(return_value=msg)
    return nc.request  # type: ignore[no-any-return]


def sent(request: AsyncMock) -> tuple[str, dict[str, Any]]:
    subject, data = request.call_args[0][0], request.call_args[0][1]
    return subject, json.loads(data)


def test_an_agent_reports_work_and_its_identity_travels_with_the_call(client: TestClient) -> None:
    request = engine_says(client, {"status": "ok"})
    resp = client.post("/api/sim/work/start", json={"id": "w1", "ttlSeconds": 30}, headers=AGENT)
    assert resp.status_code == 200
    subject, body = sent(request)
    assert subject == "wardsim.ctrl.work_start"
    assert body == {"id": "w1", "ttlSeconds": 30, "caller": {"id": "agent-7", "role": "agent"}}

    request = engine_says(client, {"status": "ok", "known": True})
    resp = client.post("/api/sim/work/finish", json={"id": "w1"}, headers=AGENT)
    assert resp.json()["known"] is True
    assert sent(request)[0] == "wardsim.ctrl.work_finish"


def test_an_agent_sets_a_timer_and_reads_the_clock(client: TestClient) -> None:
    request = engine_says(client, {"status": "ok", "timerId": 4, "firesAtSeconds": 1800})
    resp = client.post("/api/sim/timers", json={"at": 1800, "topic": "wake.me"}, headers=AGENT)
    assert resp.status_code == 200 and resp.json()["timerId"] == 4
    assert sent(request)[1]["topic"] == "wake.me"

    reading = {"status": "ok", "simSeconds": 60.0, "holding": True, "inFlight": 1}
    request = engine_says(client, reading)
    resp = client.get("/api/sim/clock/reading", headers=AGENT)
    assert resp.json()["holding"] is True
    assert sent(request)[0] == "wardsim.ctrl.clock_read"


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("post", "/api/sim/runs", {}),
        ("post", "/api/sim/start", None),
        ("post", "/api/sim/stop", None),
        ("post", "/api/sim/pause", None),
        ("post", "/api/sim/resume", None),
        ("post", "/api/sim/reset", None),
        ("post", "/api/sim/clock", {"factor": 10}),
    ],
)
def test_a_caller_who_is_not_the_operator_cannot_drive_the_run(
    client: TestClient, method: str, path: str, body: dict[str, Any] | None
) -> None:
    request = engine_says(client, {"status": "ok"})
    resp = client.request(method, path, json=body, headers=AGENT)
    assert resp.status_code == 403
    request.assert_not_called()  # refused before it reaches the engine


def test_the_operator_creates_and_starts_a_run(client: TestClient) -> None:
    request = engine_says(client, {"status": "ok", "runId": "run-1"})
    resp = client.post("/api/sim/runs", json={"lengthSeconds": 3600}, headers=OP)
    assert resp.status_code == 200 and resp.json()["runId"] == "run-1"
    subject, body = sent(request)
    assert subject == "wardsim.ctrl.run_create"
    assert body["lengthSeconds"] == 3600 and body["caller"]["role"] == "operator"

    request = engine_says(client, {"status": "ok", "runId": "run-1"})
    assert client.post("/api/sim/start", headers=OP).json()["runId"] == "run-1"
    assert sent(request)[1]["caller"] == {"id": "sam", "role": "operator"}


def test_a_call_with_no_token_or_an_unknown_one_is_refused(client: TestClient) -> None:
    request = engine_says(client, {"status": "ok"})
    assert client.get("/api/sim/clock/reading").status_code == 401
    bad = {"Authorization": "Bearer nobody"}
    assert client.post("/api/sim/work/start", json={"id": "w"}, headers=bad).status_code == 401
    request.assert_not_called()


def test_the_engines_reasons_for_refusing_become_http_statuses(client: TestClient) -> None:
    engine_says(client, {"status": "error", "code": "lifecycle", "reason": "no active run"})
    resp = client.post("/api/sim/work/start", json={"id": "w"}, headers=AGENT)
    assert resp.status_code == 409 and resp.json()["detail"] == "no active run"
    engine_says(client, {"status": "error", "code": "bad_request", "reason": "bad"})
    assert (
        client.post("/api/sim/timers", json={"at": "x", "topic": "t"}, headers=AGENT).status_code
        == 400
    )
    engine_says(client, {"status": "error", "code": "forbidden", "reason": "operator only"})
    assert client.post("/api/sim/runs", json={}, headers=OP).status_code == 403


def test_a_malformed_request_never_reaches_the_engine(client: TestClient) -> None:
    request = engine_says(client, {"status": "ok"})
    assert client.post("/api/sim/work/start", json={}, headers=AGENT).status_code == 422
    assert (
        client.post(
            "/api/sim/work/start", json={"id": "w", "ttlSeconds": 0}, headers=AGENT
        ).status_code
        == 422
    )
    assert (
        client.post("/api/sim/timers", json={"at": 5, "topic": ""}, headers=AGENT).status_code
        == 422
    )
    request.assert_not_called()


def test_with_no_identities_configured_every_caller_is_the_operator(
    open_client: TestClient,
) -> None:
    request = engine_says(open_client, {"status": "ok", "runId": "r"})
    assert open_client.post("/api/sim/start").status_code == 200
    assert sent(request)[1]["caller"] == {"id": "anonymous", "role": "operator"}


def test_the_single_api_token_is_an_operator_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    from wardsim_api.identity import load_identities, resolve

    monkeypatch.delenv("WARDSIM_IDENTITIES", raising=False)
    monkeypatch.setenv("WARDSIM_API_TOKEN", "secret")
    caller = resolve("Bearer secret", load_identities())
    assert (caller.id, caller.role) == ("operator", "operator")


def test_an_unknown_role_in_the_configuration_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    from wardsim_api.identity import load_identities

    monkeypatch.setenv("WARDSIM_IDENTITIES", json.dumps({"t": {"id": "x", "role": "wizard"}}))
    with pytest.raises(ValueError, match="unknown role"):
        load_identities()
