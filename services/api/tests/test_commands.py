# SPDX-License-Identifier: Apache-2.0
"""Tests for the command endpoint — POST /api/commands/{name}."""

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


class TestCommandEndpoint:
    def test_valid_command_returns_202(
        self, client: TestClient
    ) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {"commandId": "cmd_123", "status": "accepted"}
            )
        )
        resp = client.post(
            "/api/commands/assign_alternate_rep",
            json={
                "appointmentId": "Appointment/1",
                "organizationId": "Organization/2",
            },
        )
        assert resp.status_code == 202
        body = resp.json()
        assert body["commandId"] == "cmd_123"
        assert body["status"] == "accepted"
        subj = nc.request.call_args[0][0]
        assert subj == "wardsim.cmd.assign_alternate_rep"

    def test_unknown_command_returns_404(
        self, client: TestClient
    ) -> None:
        resp = client.post(
            "/api/commands/not_a_command",
            json={"some": "data"},
        )
        assert resp.status_code == 404

    def test_invalid_body_returns_422(
        self, client: TestClient
    ) -> None:
        resp = client.post(
            "/api/commands/assign_alternate_rep",
            json={"wrong_field": "value"},
        )
        assert resp.status_code == 422

    def test_rejected_command_returns_409(
        self, client: TestClient
    ) -> None:
        nc = client.app.state.nc
        nc.request = AsyncMock(
            return_value=_mock_reply(
                {"status": "rejected", "reason": "slot_busy"}
            )
        )
        resp = client.post(
            "/api/commands/cancel_appointment",
            json={
                "appointmentId": "Appointment/1",
                "reason": "test",
            },
        )
        assert resp.status_code == 409
        assert "slot_busy" in resp.json()["detail"]
