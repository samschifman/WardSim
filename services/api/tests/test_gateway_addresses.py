# SPDX-License-Identifier: Apache-2.0
"""Every address in an answer is the gateway's (WardLab request 1, 0.10.1).

The record server writes its own address into what it answers: a search's ``next`` link, each
entry's ``fullUrl``, a write's ``Location``. A system attached to WardSim reaches only the
gateway, so each is rewritten to the address the caller used, and a ``next`` link
(``<base>?_getpages=…``) is answered at the gateway's bare ``/fhir``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from wardsim_api.gateway import REFUSALS, Result, rebase
from wardsim_api.testing import FakeFhirServer


class FakeMsg:
    def __init__(self, data: bytes) -> None:
        self.data = data


class EngineOnTheBus:
    """The engine's side of the gateway's messages: every write taken, every read noted."""

    is_connected = True

    async def request(self, subject: str, data: bytes, timeout: float = 0) -> FakeMsg:
        if subject.startswith("wardsim.gateway."):
            return FakeMsg(json.dumps({"status": "ok"}).encode())
        return FakeMsg(json.dumps({"state": "RUNNING", "runId": "run-1"}).encode())

    async def publish(self, *_: Any, **__: Any) -> None:
        return None

    async def subscribe(self, *_: Any, **__: Any) -> Any:
        raise AssertionError("not used")

    async def close(self) -> None:
        return None

    async def drain(self) -> None:
        return None


@pytest.fixture
def gateway() -> Iterator[tuple[TestClient, FakeFhirServer]]:
    server = FakeFhirServer()
    server.address = "http://record-server:8080/fhir"
    bus = EngineOnTheBus()
    with patch("wardsim_api.main.nats") as mock_nats:
        mock_nats.connect = AsyncMock(return_value=bus)
        from wardsim_api.main import app

        with TestClient(app, base_url="http://gateway.test:8000") as client:
            app.state.nc = bus
            app.state.fhir_http = httpx.AsyncClient(
                transport=httpx.MockTransport(server), base_url="http://record-server:8080/fhir"
            )
            yield client, server
            app.state.fhir_http = None


def patient(n: int) -> dict[str, Any]:
    return {"resourceType": "Patient", "identifier": [{"system": "urn:test", "value": str(n)}]}


def test_a_search_of_two_pages_is_read_to_its_end_through_the_gateway_only(
    gateway: tuple[TestClient, FakeFhirServer],
) -> None:
    client, server = gateway
    for n in range(5):
        assert client.post("/fhir/Patient", json=patient(n)).status_code == 201
    seen: list[str] = []
    url: str | None = "http://gateway.test:8000/fhir/Patient?_count=3"
    pages = 0
    while url is not None:
        assert url.startswith("http://gateway.test:8000/fhir")  # never the record server's
        bundle = client.get(url).json()
        pages += 1
        for entry in bundle["entry"]:
            assert entry["fullUrl"].startswith("http://gateway.test:8000/fhir/Patient/")
            seen.append(entry["resource"]["id"])
        url = next((li["url"] for li in bundle["link"] if li["relation"] == "next"), None)
        assert all("record-server" not in li["url"] for li in bundle["link"])
    assert pages == 2 and len(seen) == len(set(seen)) == 5


def test_a_created_resources_location_is_the_gateways(
    gateway: tuple[TestClient, FakeFhirServer],
) -> None:
    client, _ = gateway
    answer = client.post("/fhir/Patient", json=patient(1))
    assert answer.status_code == 201
    assert answer.headers["location"].startswith("http://gateway.test:8000/fhir/Patient/")


def test_behind_a_proxy_the_address_is_the_one_the_caller_used(
    gateway: tuple[TestClient, FakeFhirServer],
) -> None:
    client, _ = gateway
    client.post("/fhir/Patient", json=patient(1))
    headers = {"X-Forwarded-Proto": "https", "X-Forwarded-Host": "ward.example:3000"}
    bundle = client.get("/fhir/Patient?_count=1", headers=headers).json()
    assert bundle["entry"][0]["fullUrl"].startswith("https://ward.example:3000/fhir/Patient/")


def test_a_page_asked_for_after_the_record_was_emptied_is_refused_plainly(
    gateway: tuple[TestClient, FakeFhirServer],
) -> None:
    client, server = gateway
    for n in range(3):
        client.post("/fhir/Patient", json=patient(n))
    bundle = client.get("/fhir/Patient?_count=2").json()
    following = next(li["url"] for li in bundle["link"] if li["relation"] == "next")
    server.expunge()  # a new run empties the record and the searches with it
    answer = client.get(following)
    assert answer.status_code == 410
    assert answer.json()["issue"][0]["diagnostics"] == REFUSALS["page_gone"][1]


def test_only_addresses_on_the_servers_base_are_rewritten() -> None:
    body = {
        "resourceType": "Bundle",
        "link": [{"relation": "self", "url": "http://other.example/fhir/Patient"}],
        "entry": [
            {"fullUrl": "urn:uuid:1", "response": {"location": "Patient/1/_history/1"}},
            {"fullUrl": "http://hapi:8080/fhirx/Patient/2"},
        ],
    }
    result = Result(200, json.dumps(body).encode(), {"content-type": "application/fhir+json"})
    out = json.loads(rebase(result, "/fhir", "http://gw/fhir").content)
    assert out["link"][0]["url"] == "http://gw/fhir/Patient"  # absolute on the base path: ours
    assert out["entry"][0] == body["entry"][0]  # a relative or urn reference is left alone
    assert out["entry"][1]["fullUrl"] == "http://hapi:8080/fhirx/Patient/2"
