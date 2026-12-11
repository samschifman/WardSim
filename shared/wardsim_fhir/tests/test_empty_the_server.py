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
