# SPDX-License-Identifier: Apache-2.0
"""Unit tests for FHIRClient, for what production uses of it: ``upsert`` (the record writer)
and the client as a context manager (the API's reset). Against a mocked HTTP transport; the real
server is the nightly integration test's."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from wardsim_fhir.client import FHIRClient
from wardsim_fhir.exceptions import FHIRTransactionError


def client_answering(status: int, body: dict[str, Any], seen: list[httpx.Request]) -> FHIRClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=body)

    http = httpx.Client(base_url="http://fhir.test/fhir", transport=httpx.MockTransport(handler))
    return FHIRClient(client=http)


def test_upsert_puts_each_resource_at_its_id_in_one_transaction_and_reads_the_versions() -> None:
    seen: list[httpx.Request] = []
    answer = {
        "resourceType": "Bundle",
        "type": "transaction-response",
        "entry": [
            {"response": {"status": "201 Created", "etag": 'W/"1"'}},
            {"response": {"status": "200 OK", "location": "Task/t1/_history/4"}},
        ],
    }
    client = client_answering(200, answer, seen)
    resources = [{"resourceType": "Patient", "id": "p1"}, {"resourceType": "Task", "id": "t1"}]
    assert client.upsert(resources) == {("Patient", "p1"): 1, ("Task", "t1"): 4}
    (request,) = seen
    sent = json.loads(request.content)
    assert request.method == "POST" and sent["type"] == "transaction"
    assert [e["request"] for e in sent["entry"]] == [
        {"method": "PUT", "url": "Patient/p1"},
        {"method": "PUT", "url": "Task/t1"},
    ]
    assert client.upsert([]) == {} and len(seen) == 1  # nothing to send, nothing sent


def test_a_refused_upsert_raises_with_the_servers_answer() -> None:
    client = client_answering(400, {"resourceType": "OperationOutcome"}, [])
    with pytest.raises(FHIRTransactionError) as caught:
        client.upsert([{"resourceType": "Patient", "id": "p1"}])
    assert caught.value.status_code == 400


def test_as_a_context_manager_it_closes_the_connection_it_made_and_not_one_it_was_given() -> None:
    with FHIRClient(base_url="http://fhir.test/fhir") as made:
        own = made._client
    assert own.is_closed
    given = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200)))
    with FHIRClient(client=given):
        pass
    assert not given.is_closed
