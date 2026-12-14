# SPDX-License-Identifier: Apache-2.0
"""Emptying the record server before a run, and checking it is empty (A13)."""

from __future__ import annotations

import json

import httpx
import pytest
from wardsim_fhir.client import FHIRClient
from wardsim_fhir.wipe import empty_the_server


def server(left: dict[str, int]) -> FHIRClient:
    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/$expunge"):
            return httpx.Response(200, json={"resourceType": "Parameters", "parameter": []})
        if request.url.path.endswith("/metadata"):
            types = sorted({"Patient", "Task", "Goal", *left})
            rest = [{"resource": [{"type": t} for t in types]}]
            return httpx.Response(200, json={"resourceType": "CapabilityStatement", "rest": rest})
        kind = request.url.path.rsplit("/", 1)[-1]
        body = {"resourceType": "Bundle", "type": "searchset", "total": left.get(kind, 0)}
        return httpx.Response(200, content=json.dumps(body).encode())

    http = httpx.Client(transport=httpx.MockTransport(answer), base_url="http://fake/fhir")
    return FHIRClient(base_url="http://fake/fhir", client=http)


def test_an_emptied_server_is_checked_and_passes() -> None:
    empty_the_server(server({}))


def test_a_server_that_still_holds_something_is_refused() -> None:
    with pytest.raises(RuntimeError, match="Patient"):
        empty_the_server(server({"Patient": 2}))


def test_r1_5_a_server_that_answers_nothing_is_not_taken_to_be_empty() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    http = httpx.Client(transport=httpx.MockTransport(refuse), base_url="http://fake/fhir")
    with pytest.raises(RuntimeError):
        empty_the_server(FHIRClient(base_url="http://fake/fhir", client=http))


def test_r1_5_a_count_with_no_total_is_refused() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/metadata"):
            body = {
                "resourceType": "CapabilityStatement",
                "rest": [{"resource": [{"type": "Task"}]}],
            }
            return httpx.Response(200, json=body)
        return httpx.Response(200, json={"resourceType": "Bundle", "type": "searchset"})

    http = httpx.Client(transport=httpx.MockTransport(answer), base_url="http://fake/fhir")
    with pytest.raises(RuntimeError, match="no total"):
        empty_the_server(FHIRClient(base_url="http://fake/fhir", client=http))


def test_r1_5_a_type_outside_the_expected_list_is_counted_too() -> None:
    with pytest.raises(RuntimeError, match="Goal"):
        empty_the_server(server({"Goal": 1}))
