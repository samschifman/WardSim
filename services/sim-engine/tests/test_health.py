# SPDX-License-Identifier: Apache-2.0
"""Tests for the sim-engine health HTTP server."""

from __future__ import annotations

import json
import urllib.request
from unittest.mock import MagicMock, PropertyMock

from wardsim_sim.health import start_health_server


class TestHealthServer:
    def setup_method(self) -> None:
        self.engine = MagicMock()
        self.bridge = MagicMock()
        type(self.bridge).is_connected = PropertyMock(return_value=True)
        self.server = start_health_server(
            "127.0.0.1", 0, self.engine, self.bridge
        )
        self.port = self.server.server_address[1]

    def teardown_method(self) -> None:
        self.server.shutdown()

    def _get(self, path: str) -> tuple[int, dict[str, object]]:
        url = f"http://127.0.0.1:{self.port}{path}"
        try:
            with urllib.request.urlopen(url) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_healthz_returns_ok(self) -> None:
        status, body = self._get("/healthz")
        assert status == 200
        assert body["status"] == "ok"

    def test_readyz_returns_ready_when_connected(self) -> None:
        status, body = self._get("/readyz")
        assert status == 200
        assert body["status"] == "ready"

    def test_readyz_returns_not_ready_when_nats_disconnected(self) -> None:
        type(self.bridge).is_connected = PropertyMock(return_value=False)
        status, body = self._get("/readyz")
        assert status == 503
        assert body["status"] == "not_ready"
        assert "NATS not connected" in body["reasons"]

    def test_readyz_ready_when_bridge_has_no_is_connected(self) -> None:
        bridge_no_attr = object()
        server = start_health_server(
            "127.0.0.1", 0, self.engine, bridge_no_attr
        )
        port = server.server_address[1]
        try:
            url = f"http://127.0.0.1:{port}/readyz"
            with urllib.request.urlopen(url) as resp:
                body = json.loads(resp.read())
            assert body["status"] == "ready"
        finally:
            server.shutdown()

    def test_unknown_path_returns_404(self) -> None:
        status, body = self._get("/unknown")
        assert status == 404
