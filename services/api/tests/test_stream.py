# SPDX-License-Identifier: Apache-2.0
"""Tests for the SSE stream endpoint — GET /api/stream.

SSE streaming is hard to test with sync TestClient, so we verify the
endpoint exists and test the framing logic in the integration tests.
"""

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


class TestSSEEndpoint:
    def test_stream_endpoint_exists(self, client: TestClient) -> None:
        """Verify the /api/stream route is registered."""
        routes = [r.path for r in client.app.routes]
        assert "/api/stream" in routes

    def test_stream_returns_event_stream_content_type(
        self, client: TestClient
    ) -> None:
        """Verify the endpoint returns SSE content type.

        We set up a fake subscription that immediately cancels to avoid
        blocking. The important thing is the response content type.
        """
        import asyncio

        class _QuickSub:
            async def next_msg(self) -> None:
                raise asyncio.CancelledError

            async def unsubscribe(self) -> None:
                pass

        nc = client.app.state.nc
        nc.subscribe = AsyncMock(return_value=_QuickSub())

        with client.stream("GET", "/api/stream") as resp:
            assert resp.status_code == 200
            ct = resp.headers.get("content-type", "")
            assert "text/event-stream" in ct
