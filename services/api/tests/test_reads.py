# SPDX-License-Identifier: Apache-2.0
"""Tests for the read endpoints — GET /api/sim/state, /api/scenarios, etc."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client() -> TestClient:
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        nc.drain = AsyncMock()
        mock_nats.connect = AsyncMock(return_value=nc)

        from wardsim_api.main import app

        with TestClient(app) as c:
            yield c


def _mock_reply(data: dict[str, object]) -> MagicMock:
    msg = MagicMock()
    msg.data = json.dumps(data).encode()
    return msg


class TestReadEndpoints:
    def test_get_state(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {"state": "RUNNING", "runId": "r1"}
            )
        )
        resp = client.get("/api/sim/state")
        assert resp.status_code == 200
        body = resp.json()
        assert body["state"] == "RUNNING"
        assert body["runId"] == "r1"
        subj = nc.request.call_args[0][0]
        assert subj == "wardsim.query.state"

    def test_get_clock(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {
                    "simTime": "2026-06-01T12:00:00+00:00",
                    "factor": 60.0,
                    "running": True,
                }
            )
        )
        resp = client.get("/api/sim/clock")
        assert resp.status_code == 200
        body = resp.json()
        assert body["factor"] == 60.0
        assert body["running"] is True

    def test_get_metrics(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {"caseStatus": "on_track", "cancellations": 0}
            )
        )
        resp = client.get("/api/sim/metrics")
        assert resp.status_code == 200
        body = resp.json()
        assert body["caseStatus"] == "on_track"

    def test_get_scenarios(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {"scenarios": ["knee_replacement"]}
            )
        )
        resp = client.get("/api/scenarios")
        assert resp.status_code == 200
        assert "knee_replacement" in resp.json()["scenarios"]

    def test_get_events(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {"events": [{"id": "evt_1", "type": "flag.raised"}]}
            )
        )
        resp = client.get("/api/events?since=0")
        assert resp.status_code == 200
        assert len(resp.json()["events"]) == 1

    def test_get_events_default_since(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"events": []})
        )
        resp = client.get("/api/events")
        assert resp.status_code == 200
        data = json.loads(nc.request.call_args[0][1])
        assert data["since"] == 0
