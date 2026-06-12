# SPDX-License-Identifier: Apache-2.0
"""Tests for the FHIR proxy — GET /fhir/{path}."""

from __future__ import annotations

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


class TestFhirProxy:
    def test_proxies_get_to_hapi(self, client: TestClient) -> None:
        mock_resp = MagicMock()
        mock_resp.content = b'{"resourceType": "Patient", "id": "1"}'
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "application/fhir+json"}

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch(
            "wardsim_api.routers.fhir.httpx.AsyncClient",
            return_value=mock_client,
        ):
            resp = client.get("/fhir/Patient/1")

        assert resp.status_code == 200
        assert resp.json()["resourceType"] == "Patient"

    def test_forwards_query_params(self, client: TestClient) -> None:
        mock_resp = MagicMock()
        mock_resp.content = b'{"resourceType": "Bundle"}'
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "application/fhir+json"}

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch(
            "wardsim_api.routers.fhir.httpx.AsyncClient",
            return_value=mock_client,
        ):
            resp = client.get(
                "/fhir/Appointment?name=Smith&date=ge2026-06-10&date=lt2026-06-11"
            )

        assert resp.status_code == 200
        params = mock_client.get.call_args.kwargs["params"]
        # Repeated keys (FHIR date ranges) must be preserved, not collapsed.
        assert ("name", "Smith") in params
        assert ("date", "ge2026-06-10") in params
        assert ("date", "lt2026-06-11") in params

    def test_forwards_error_status(self, client: TestClient) -> None:
        mock_resp = MagicMock()
        mock_resp.content = b'{"issue": [{"severity": "error"}]}'
        mock_resp.status_code = 404
        mock_resp.headers = {"content-type": "application/fhir+json"}

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch(
            "wardsim_api.routers.fhir.httpx.AsyncClient",
            return_value=mock_client,
        ):
            resp = client.get("/fhir/Patient/nonexistent")

        assert resp.status_code == 404
