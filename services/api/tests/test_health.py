# SPDX-License-Identifier: Apache-2.0
"""Tests for API health endpoints."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client() -> TestClient:
    """Create a test client with a mocked NATS connection."""
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        nc.drain = AsyncMock()
        mock_nats.connect = AsyncMock(return_value=nc)

        from wardsim_api.main import app

        with TestClient(app) as c:
            yield c


class TestHealthEndpoints:
    def test_healthz(self, client: TestClient) -> None:
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_readyz_nats_connected_fhir_up(
        self, client: TestClient
    ) -> None:
        with patch("wardsim_api.routers.health.httpx.AsyncClient") as mock:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            instance = AsyncMock()
            instance.get = AsyncMock(return_value=mock_resp)
            instance.__aenter__ = AsyncMock(return_value=instance)
            instance.__aexit__ = AsyncMock(return_value=None)
            mock.return_value = instance

            resp = client.get("/readyz")
            assert resp.status_code == 200
            assert resp.json()["status"] == "ready"

    def test_readyz_nats_disconnected(
        self, client: TestClient
    ) -> None:
        client.app.state.nc.is_connected = False
        with patch("wardsim_api.routers.health.httpx.AsyncClient") as mock:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            instance = AsyncMock()
            instance.get = AsyncMock(return_value=mock_resp)
            instance.__aenter__ = AsyncMock(return_value=instance)
            instance.__aexit__ = AsyncMock(return_value=None)
            mock.return_value = instance

            resp = client.get("/readyz")
            assert resp.status_code == 503
            body = resp.json()
            assert body["status"] == "not_ready"
            assert "NATS not connected" in body["reasons"]
