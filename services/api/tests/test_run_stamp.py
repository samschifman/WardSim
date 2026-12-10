# SPDX-License-Identifier: Apache-2.0
"""Every answer to an agent or to the control face says where the run stands (H37)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

STAMP = {
    "status": "ok",
    "runId": "run-7",
    "simSeconds": 90.0,
    "simTime": "2027-03-01T00:01:30+00:00",
    "sequence": 41,
}


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[TestClient, AsyncMock]]:
    monkeypatch.setenv("WARDSIM_STAMP_ANSWERS", "1")
    monkeypatch.delenv("WARDSIM_IDENTITIES", raising=False)
    monkeypatch.delenv("WARDSIM_API_TOKEN", raising=False)
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        nc.drain = AsyncMock()
        mock_nats.connect = AsyncMock(return_value=nc)
        from wardsim_api.main import app

        with TestClient(app) as c:

            async def answer(subject: str, data: bytes, timeout: float = 0.0) -> Any:
                msg = MagicMock()
                if subject == "wardsim.ctrl.stamp":
                    msg.data = json.dumps(STAMP).encode()
                else:
                    msg.data = json.dumps({"status": "ok", "runState": "RUNNING"}).encode()
                return msg

            nc.request = AsyncMock(side_effect=answer)
            yield c, nc.request


def test_a_control_answer_carries_the_run_its_simulated_time_and_its_sequence(
    client: tuple[TestClient, AsyncMock],
) -> None:
    http, _ = client
    response = http.get("/api/sim/clock")
    assert response.headers["X-WardSim-Run"] == "run-7"
    assert response.headers["X-WardSim-Sim-Time"] == "2027-03-01T00:01:30+00:00"
    assert response.headers["X-WardSim-Sequence"] == "41"


def test_an_answer_that_refuses_is_stamped_too(client: tuple[TestClient, AsyncMock]) -> None:
    http, _ = client
    response = http.post("/fhir/Patient/$everything")
    assert response.status_code >= 400
    assert response.headers["X-WardSim-Sequence"] == "41"


def test_other_paths_are_not_stamped(client: tuple[TestClient, AsyncMock]) -> None:
    http, request = client
    response = http.get("/health")
    assert "X-WardSim-Sequence" not in response.headers
    assert not [c for c in request.call_args_list if c.args[0] == "wardsim.ctrl.stamp"]
