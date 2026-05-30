# SPDX-License-Identifier: Apache-2.0
"""Tests for the control router — POST /api/sim/*."""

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


class TestControlEndpoints:
    def test_select_scenario(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok"})
        )
        resp = client.post(
            "/api/sim/scenario",
            json={"scenario": "knee_replacement", "factor": 100.0},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
        nc.request.assert_called_once()
        subj = nc.request.call_args[0][0]
        assert subj == "wardsim.ctrl.select_scenario"

    def test_start(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok", "runId": "r1"})
        )
        resp = client.post("/api/sim/start")
        assert resp.status_code == 200
        assert resp.json()["runId"] == "r1"

    def test_stop(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok"})
        )
        resp = client.post("/api/sim/stop")
        assert resp.status_code == 200

    def test_pause(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok"})
        )
        resp = client.post("/api/sim/pause")
        assert resp.status_code == 200

    def test_resume(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok"})
        )
        resp = client.post("/api/sim/resume")
        assert resp.status_code == 200

    def test_step(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok", "advanced": True})
        )
        resp = client.post("/api/sim/step")
        assert resp.status_code == 200
        assert resp.json()["advanced"] is True

    def test_reset(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok"})
        )
        resp = client.post("/api/sim/reset")
        assert resp.status_code == 200

    def test_set_clock(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok"})
        )
        resp = client.post("/api/sim/clock", json={"factor": 200.0})
        assert resp.status_code == 200
        subj = nc.request.call_args[0][0]
        assert subj == "wardsim.ctrl.set_factor"

    def test_clear_all(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "ok"})
        )
        with patch("wardsim_api.routers.control._wipe_fhir", return_value=5):
            resp = client.post("/api/sim/clear")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
        assert resp.json()["deleted"] == 5

    def test_clear_all_when_already_idle(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply({"status": "error", "reason": "already idle"})
        )
        with patch("wardsim_api.routers.control._wipe_fhir", return_value=0):
            resp = client.post("/api/sim/clear")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_error_reply_returns_409(self, client: TestClient) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {"status": "error", "reason": "not running"}
            )
        )
        resp = client.post("/api/sim/pause")
        assert resp.status_code == 409
        assert "not running" in resp.json()["detail"]
