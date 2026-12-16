# SPDX-License-Identifier: Apache-2.0
"""The two calls to a real HAPI FHIR server that production makes: the record writer's
``upsert`` and the reset's ``empty_the_server`` (``EngineHost``'s record backend). Run nightly
against a HAPI started for the job (`.github/workflows/nightly.yml`), or by hand::

    FHIR_BASE_URL=http://localhost:8080/fhir uv run pytest -m integration

Never against the development stack: ``empty_the_server`` empties the server.
"""

from __future__ import annotations

import os
import uuid

import httpx
import pytest
from wardsim_fhir.wipe import empty_the_server
from wardsim_testing import wait_until

from wardsim_fhir import FHIRClient

pytestmark = pytest.mark.integration

FHIR_BASE = os.environ.get("FHIR_BASE_URL", "http://localhost:8080/fhir")


def _answers() -> bool:
    try:
        return httpx.get(f"{FHIR_BASE}/metadata", timeout=5.0).status_code == 200
    except httpx.HTTPError:
        return False


@pytest.fixture(scope="module")
def client() -> FHIRClient:
    wait_until(_answers, timeout=300, what=f"HAPI answering at {FHIR_BASE}")
    return FHIRClient(base_url=FHIR_BASE)


def test_upsert_writes_resources_at_the_ids_given_and_says_their_versions(
    client: FHIRClient,
) -> None:
    tag = uuid.uuid4().hex[:12]
    patient = {"resourceType": "Patient", "id": f"p-{tag}", "name": [{"family": "Test"}]}
    task = {
        "resourceType": "Task",
        "id": f"t-{tag}",
        "status": "requested",
        "intent": "order",
        "for": {"reference": f"Patient/p-{tag}"},
    }
    versions = client.upsert([patient, task])
    assert versions == {("Patient", f"p-{tag}"): 1, ("Task", f"t-{tag}"): 1}
    again = client.upsert([{**task, "status": "completed"}])
    assert again == {("Task", f"t-{tag}"): 2}
    read = httpx.get(f"{FHIR_BASE}/Task/t-{tag}", timeout=10.0).json()
    assert read["status"] == "completed" and read["for"]["reference"] == f"Patient/p-{tag}"


def test_emptying_the_server_leaves_nothing(client: FHIRClient) -> None:
    tag = uuid.uuid4().hex[:12]
    client.upsert([{"resourceType": "Patient", "id": f"gone-{tag}"}])
    empty_the_server(client)  # raises if anything is left
    assert httpx.get(f"{FHIR_BASE}/Patient/gone-{tag}", timeout=10.0).status_code in (404, 410)
