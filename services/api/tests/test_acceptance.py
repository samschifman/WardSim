# SPDX-License-Identifier: Apache-2.0
"""Phase 7 acceptance test — full scenario driven entirely via the HTTP API.

Requires running NATS + sim-engine. Mark with ``@pytest.mark.integration``.

Acceptance criteria (DEVELOPMENT_PLAN Phase 7):
  A curl/script client selects the scenario, starts it, streams events
  via SSE, observes vendor_rep_delayed, POSTs assign_alternate_rep, and
  watches command.applied + flag.cleared — entirely over the API.
"""

from __future__ import annotations

import json
import os
import threading
import time
from typing import Any

import httpx
import pytest

pytestmark = pytest.mark.integration

API_URL = os.environ.get("WARDSIM_API_URL", "http://localhost:8000")


def _get(path: str) -> httpx.Response:
    return httpx.get(f"{API_URL}{path}", timeout=10.0)


def _post(path: str, body: dict[str, Any] | None = None) -> httpx.Response:
    return httpx.post(
        f"{API_URL}{path}",
        json=body or {},
        timeout=10.0,
    )


class TestAcceptanceScenario:
    """Drive the knee_replacement scenario entirely over the API."""

    def test_full_saved_scenario(self) -> None:
        resp = _get("/api/scenarios")
        assert resp.status_code == 200
        scenarios = resp.json()["scenarios"]
        assert "knee_replacement" in scenarios

        resp = _post(
            "/api/sim/scenario",
            {
                "scenario": "knee_replacement",
                "factor": 10_000_000,
            },
        )
        assert resp.status_code == 200

        resp = _post("/api/sim/start")
        assert resp.status_code == 200
        run_id = resp.json().get("runId")
        assert run_id is not None

        resp = _get("/api/sim/state")
        assert resp.status_code == 200
        assert resp.json()["state"] in ("RUNNING", "SEEDING")

        sse_events: list[dict[str, Any]] = []
        stop_sse = threading.Event()

        def _collect_sse() -> None:
            try:
                with httpx.stream(
                    "GET", f"{API_URL}/api/stream", timeout=60.0
                ) as resp:
                    for line in resp.iter_lines():
                        if stop_sse.is_set():
                            break
                        if line.startswith("data: "):
                            try:
                                data = json.loads(line[6:])
                                sse_events.append(data)
                            except json.JSONDecodeError:
                                pass
            except Exception:
                pass

        sse_thread = threading.Thread(target=_collect_sse, daemon=True)
        sse_thread.start()

        flag_seen = False
        for _ in range(100):
            time.sleep(0.1)
            flag_events = [
                e for e in sse_events if e.get("type") == "flag.raised"
            ]
            if flag_events:
                flag_seen = True
                break

        assert flag_seen, "Never saw flag.raised event on SSE"

        resp = _post(
            "/api/commands/assign_alternate_rep",
            {
                "appointmentId": "Appointment/1",
                "organizationId": "Organization/2",
            },
        )
        assert resp.status_code == 202
        cmd_id = resp.json().get("commandId")
        assert cmd_id is not None

        for _ in range(100):
            time.sleep(0.1)
            applied = [
                e
                for e in sse_events
                if e.get("type") == "command.applied"
            ]
            cleared = [
                e
                for e in sse_events
                if e.get("type") == "flag.cleared"
            ]
            if applied and cleared:
                break

        stop_sse.set()
        sse_thread.join(timeout=5)

        assert any(
            e.get("type") == "command.applied" for e in sse_events
        ), "Never saw command.applied on SSE"
        assert any(
            e.get("type") == "flag.cleared" for e in sse_events
        ), "Never saw flag.cleared on SSE"

        for _ in range(100):
            time.sleep(0.1)
            resp = _get("/api/sim/state")
            if resp.json()["state"] in ("COMPLETED", "STOPPED"):
                break

        resp = _get("/api/sim/metrics")
        assert resp.status_code == 200
        metrics = resp.json()
        assert metrics["caseStatus"] == "saved"
