# SPDX-License-Identifier: Apache-2.0
"""How the API resolves paths it does not have.

Written before MCP was removed (phase H22): MCP was mounted at the root and caught every request
no route matched, so taking it away changed what answers them. Unknown paths must still be 404.
"""

from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

UNKNOWN = [
    ("GET", "/"),
    ("GET", "/nope"),
    ("GET", "/api/nope"),
    ("GET", "/api/sim/nope"),
    ("POST", "/api/nope"),
    ("GET", "/fhirx"),
    ("GET", "/observer/nope"),
]


@pytest.fixture()
def client() -> Iterator[TestClient]:
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        nc.drain = AsyncMock()
        mock_nats.connect = AsyncMock(return_value=nc)

        from wardsim_api.main import app

        with TestClient(app) as c:
            yield c


@pytest.mark.parametrize(("method", "path"), UNKNOWN)
def test_a_path_the_api_does_not_have_is_not_found(
    client: TestClient, method: str, path: str
) -> None:
    assert client.request(method, path).status_code == 404


def test_not_found_is_the_apis_own_json_answer(client: TestClient) -> None:
    answer = client.get("/nope")
    assert answer.headers["content-type"].startswith("application/json")
    assert answer.json() == {"detail": "Not Found"}


@pytest.mark.parametrize(
    "path", ["/mcp", "/mcp/", "/api/commands/reschedule_appointment", "/api/sim/scorecards"]
)
def test_what_was_retired_is_gone(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 404
    assert client.post(path, json={}).status_code == 404


def test_a_known_path_with_the_wrong_method_says_so(client: TestClient) -> None:
    # With MCP mounted at the root this fell through to it and came back 404.
    assert client.delete("/api/sim/state").status_code == 405


def test_known_paths_still_answer(client: TestClient) -> None:
    assert client.get("/healthz").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_the_record_against_the_truth_is_on_the_observer_face(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    assert any(path.endswith("/divergence") for path in paths)
    assert any(path.endswith("/measures") for path in paths)
