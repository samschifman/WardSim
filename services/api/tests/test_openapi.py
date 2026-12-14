# SPDX-License-Identifier: Apache-2.0
"""Verify the OpenAPI schema includes all expected endpoints."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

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


class TestOpenAPI:
    def test_openapi_schema_exists(self, client: TestClient) -> None:
        resp = client.get("/openapi.json")
        assert resp.status_code == 200
        schema = resp.json()
        assert schema["info"]["title"] == "WardSim API"

    def test_all_endpoints_present(self, client: TestClient) -> None:
        resp = client.get("/openapi.json")
        paths = resp.json()["paths"]

        expected = [
            "/healthz",
            "/readyz",
            "/api/sim/start",
            "/api/sim/stop",
            "/api/sim/pause",
            "/api/sim/resume",
            "/api/sim/reset",
            "/api/sim/clock",
            "/api/sim/runs",
            "/api/sim/state",
            "/api/manifests",
            "/api/events",
            "/fhir/{path}",
            "/api/stream",
        ]
        for path in expected:
            assert path in paths, f"Missing path: {path}"

    def test_no_command_or_scorecard_endpoint_remains(self, client: TestClient) -> None:
        paths = client.get("/openapi.json").json()["paths"]
        for path in paths:
            for retired in ("command", "scorecard", "scenario", "metrics", "mcp", "/step"):
                assert retired not in path, path
