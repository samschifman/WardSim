# SPDX-License-Identifier: Apache-2.0
"""Integration tests for FHIRClient against a running HAPI FHIR server.

These require the EHR compose stack to be up::

    make compose-up
    uv run pytest -m integration
"""

from __future__ import annotations

import uuid

import pytest
from fhir.resources.R4B.condition import Condition
from fhir.resources.R4B.patient import Patient

from wardsim_fhir import FHIRClient, FHIRResourceNotFoundError, TransactionBundleBuilder

pytestmark = pytest.mark.integration

FHIR_BASE = "http://localhost:8080/fhir"


@pytest.fixture()
def client() -> FHIRClient:
    return FHIRClient(base_url=FHIR_BASE)


def test_metadata_returns_capability_statement(client: FHIRClient) -> None:
    cs = client.metadata()
    assert cs.fhirVersion == "4.0.1"


def test_create_and_read_patient_roundtrip(client: FHIRClient) -> None:
    tag = str(uuid.uuid4())
    patient = Patient(
        name=[{"given": ["Integration"], "family": "Test"}],
        identifier=[{"system": "urn:wardsim:test", "value": tag}],
    )
    created = client.create(patient)
    assert created.id is not None

    read_back = client.read(Patient, str(created.id))
    assert read_back.id == created.id
    assert read_back.name is not None
    assert read_back.name[0].family == "Test"


def test_search_by_identifier(client: FHIRClient) -> None:
    tag = str(uuid.uuid4())
    patient = Patient(
        name=[{"given": ["Search"], "family": "Test"}],
        identifier=[{"system": "urn:wardsim:test", "value": tag}],
    )
    client.create(patient)

    results = client.search(Patient, {"identifier": f"urn:wardsim:test|{tag}"})
    assert len(results) == 1
    assert results[0].identifier is not None
    assert results[0].identifier[0].value == tag


def test_update_patient(client: FHIRClient) -> None:
    patient = Patient(name=[{"given": ["Before"], "family": "Update"}])
    created = client.create(patient)
    assert created.id is not None

    created.name = [{"given": ["After"], "family": "Update"}]  # type: ignore[assignment]
    updated = client.update(created)
    assert updated.name is not None
    assert updated.name[0].given is not None
    assert updated.name[0].given[0] == "After"


def test_read_nonexistent_raises(client: FHIRClient) -> None:
    with pytest.raises(FHIRResourceNotFoundError):
        client.read(Patient, "nonexistent-99999")


def test_transaction_bundle_creates_linked_resources(client: FHIRClient) -> None:
    builder = TransactionBundleBuilder()
    patient = Patient(
        name=[{"given": ["Transaction"], "family": "Test"}],
        identifier=[{"system": "urn:wardsim:test", "value": str(uuid.uuid4())}],
    )
    patient_urn = builder.add(patient, label="patient")

    condition = Condition(
        subject={"reference": patient_urn},
        code={
            "coding": [{"system": "http://snomed.info/sct", "code": "239873007"}],
            "text": "Osteoarthritis of knee",
        },
    )
    builder.add(condition)

    bundle = builder.build()
    resp = client.transaction(bundle)

    assert resp.type == "transaction-response"
    assert resp.entry is not None
    assert len(resp.entry) == 2
