# SPDX-License-Identifier: Apache-2.0
"""Tests for API health endpoints."""

from __future__ import annotations

from typing import Any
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

    def test_readyz_nats_connected_fhir_up(self, client: TestClient) -> None:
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

    def test_readyz_nats_disconnected(self, client: TestClient) -> None:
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


# ------------------------------------------------------ the bus and the browser (part 2 reviews)


def test_the_bus_is_reconnected_for_ever_with_the_services_login_and_again_if_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A10, A16: not two minutes and give up; and a connection closed is started again."""
    monkeypatch.setenv("WARDSIM_NATS_USER", "api")
    monkeypatch.setenv("WARDSIM_NATS_PASSWORD", "secret")
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        mock_nats.connect = AsyncMock(return_value=nc)
        from wardsim_api.main import app

        with TestClient(app) as client:
            kwargs: dict[str, Any] = mock_nats.connect.call_args.kwargs
            assert kwargs["max_reconnect_attempts"] == -1
            assert kwargs["user"] == "api" and kwargs["password"] == "secret"
            # Closed, on the app's own event loop, as the client library would call it.
            client.portal.call(kwargs["closed_cb"])
            assert app.state.nc is None and app.state.nats_retry is not None
            client.portal.call(app.state.nats_retry.cancel)


def test_the_request_header_is_exposed_to_a_browser() -> None:
    """A12: a browser on another origin can read X-WardSim-Request."""
    with patch("wardsim_api.main.nats") as mock_nats:
        mock_nats.connect = AsyncMock(side_effect=OSError("no bus"))
        from wardsim_api.main import app

        with TestClient(app) as client:
            got = client.options(
                "/api/health",
                headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
            )
            plain = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
            exposed = plain.headers.get("access-control-expose-headers", "")
            assert got.status_code in (200, 400) and "X-WardSim-Request" in exposed
