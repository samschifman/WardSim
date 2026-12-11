# SPDX-License-Identifier: Apache-2.0
"""Minimal threaded HTTP health server for the engine service.

Serves ``/healthz`` (liveness) and ``/readyz`` (readiness) on a configurable
port (default 8081). Runs in a daemon thread so it doesn't block the main
simulation loop.
"""

from __future__ import annotations

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

logger = logging.getLogger(__name__)


def start_health_server(
    host: str,
    port: int,
    engine: Any,
    bridge: Any,
) -> HTTPServer:
    """Start the health HTTP server in a daemon thread and return it."""

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/healthz":
                self._respond(200, {"status": "ok"})
            elif self.path == "/readyz":
                self._check_ready()
            else:
                self._respond(404, {"error": "not found"})

        def _check_ready(self) -> None:
            reasons = []
            if hasattr(bridge, "is_connected") and not bridge.is_connected:
                reasons.append("NATS not connected")
            state = getattr(getattr(engine, "state", None), "value", None)
            if state == "FAILED":
                reasons.append("the run has failed; see its run log, and reset")
            if reasons:
                self._respond(503, {"status": "not_ready", "reasons": reasons})
            else:
                self._respond(200, {"status": "ready"})

        def _respond(self, code: int, body: dict[str, Any]) -> None:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            logger.debug(format, *args)

    server = HTTPServer((host, port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True, name="health-http")
    thread.start()
    logger.info("Health server listening on %s:%d", host, port)
    return server
