# SPDX-License-Identifier: Apache-2.0
"""Unit tests for FHIRClient (mocked httpx)."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import httpx
import pytest
from fhir.resources.R4B.bundle import Bundle, BundleEntry, BundleEntryRequest
from fhir.resources.R4B.patient import Patient
from wardsim_fhir.client import FHIRClient
from wardsim_fhir.exceptions import (
    FHIRRequestError,
    FHIRResourceNotFoundError,
    FHIRTransactionError,
    FHIRValidationError,
)


def _response(status: int = 200, body: dict | None = None) -> httpx.Response:
    """Build a minimal httpx.Response for testing."""
    content = json.dumps(body or {}).encode()
    return httpx.Response(status_code=status, content=content)


_PATIENT_DICT = {
    "resourceType": "Patient",
    "id": "42",
    "name": [{"given": ["Test"], "family": "Patient"}],
}


# -- create ----------------------------------------------------------------


def test_create_sends_post_and_returns_resource() -> None:
    mock = MagicMock(spec=httpx.Client)
    mock.post.return_value = _response(201, _PATIENT_DICT)
    client = FHIRClient(client=mock)

    patient = Patient(name=[{"given": ["Test"], "family": "Patient"}])
    result = client.create(patient)

    mock.post.assert_called_once()
    call_args = mock.post.call_args
    assert call_args[0][0] == "/Patient"
    assert result.id == "42"


# -- read ------------------------------------------------------------------


def test_read_sends_get_and_returns_resource() -> None:
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(200, _PATIENT_DICT)
    client = FHIRClient(client=mock)

    result = client.read(Patient, "42")

    mock.get.assert_called_once()
    assert "/Patient/42" in mock.get.call_args[0][0]
    assert result.id == "42"


def test_read_not_found_raises() -> None:
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(404, {"resourceType": "OperationOutcome"})
    client = FHIRClient(client=mock)

    with pytest.raises(FHIRResourceNotFoundError) as exc_info:
        client.read(Patient, "999")
    assert exc_info.value.resource_type == "Patient"
    assert exc_info.value.resource_id == "999"


# -- update ----------------------------------------------------------------


def test_update_sends_put() -> None:
    mock = MagicMock(spec=httpx.Client)
    mock.put.return_value = _response(200, _PATIENT_DICT)
    client = FHIRClient(client=mock)

    patient = Patient(id="42", name=[{"given": ["Test"], "family": "Patient"}])
    result = client.update(patient)

    mock.put.assert_called_once()
    assert "/Patient/42" in mock.put.call_args[0][0]
    assert result.id == "42"


def test_update_without_id_raises() -> None:
    mock = MagicMock(spec=httpx.Client)
    client = FHIRClient(client=mock)
    patient = Patient(name=[{"given": ["Test"], "family": "Patient"}])

    with pytest.raises(Exception, match="without an id"):
        client.update(patient)


# -- search ----------------------------------------------------------------


def test_search_parses_bundle_entries() -> None:
    bundle_dict = {
        "resourceType": "Bundle",
        "type": "searchset",
        "entry": [
            {"resource": _PATIENT_DICT},
            {"resource": {**_PATIENT_DICT, "id": "43"}},
        ],
    }
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(200, bundle_dict)
    client = FHIRClient(client=mock)

    results = client.search(Patient, {"family": "Patient"})

    assert len(results) == 2
    assert results[0].id == "42"
    assert results[1].id == "43"


def test_search_empty_results() -> None:
    bundle_dict = {"resourceType": "Bundle", "type": "searchset"}
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(200, bundle_dict)
    client = FHIRClient(client=mock)

    results = client.search(Patient)
    assert results == []


# -- transaction -----------------------------------------------------------


def test_transaction_sends_post_to_base() -> None:
    resp_dict = {"resourceType": "Bundle", "type": "transaction-response"}
    mock = MagicMock(spec=httpx.Client)
    mock.post.return_value = _response(200, resp_dict)
    client = FHIRClient(client=mock)

    bundle = Bundle(
        type="transaction",
        entry=[
            BundleEntry(
                fullUrl="urn:uuid:test",
                resource=Patient(name=[{"given": ["A"], "family": "B"}]),
                request=BundleEntryRequest(method="POST", url="Patient"),
            )
        ],
    )
    result = client.transaction(bundle)

    mock.post.assert_called_once()
    assert mock.post.call_args[0][0] == "/"
    assert result.type == "transaction-response"


def test_transaction_rejects_non_transaction_bundle() -> None:
    mock = MagicMock(spec=httpx.Client)
    client = FHIRClient(client=mock)
    bundle = Bundle(type="searchset")

    with pytest.raises(ValueError, match="transaction"):
        client.transaction(bundle)


def test_transaction_error_on_failure() -> None:
    mock = MagicMock(spec=httpx.Client)
    mock.post.return_value = _response(400, {"resourceType": "OperationOutcome"})
    client = FHIRClient(client=mock)

    bundle = Bundle(
        type="transaction",
        entry=[
            BundleEntry(
                fullUrl="urn:uuid:test",
                resource=Patient(name=[{"given": ["A"], "family": "B"}]),
                request=BundleEntryRequest(method="POST", url="Patient"),
            )
        ],
    )
    with pytest.raises(FHIRTransactionError):
        client.transaction(bundle)


# -- metadata --------------------------------------------------------------


def test_metadata_returns_capability_statement() -> None:
    cs_dict = {
        "resourceType": "CapabilityStatement",
        "status": "active",
        "kind": "instance",
        "date": "2026-01-01",
        "fhirVersion": "4.0.1",
        "format": ["json"],
    }
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(200, cs_dict)
    client = FHIRClient(client=mock)

    result = client.metadata()
    assert result.fhirVersion == "4.0.1"


# -- error mapping ---------------------------------------------------------


def test_validation_error_on_422() -> None:
    mock = MagicMock(spec=httpx.Client)
    mock.post.return_value = _response(422, {"resourceType": "OperationOutcome"})
    client = FHIRClient(client=mock)

    patient = Patient(name=[{"given": ["Test"], "family": "Patient"}])
    with pytest.raises(FHIRValidationError) as exc_info:
        client.create(patient)
    assert exc_info.value.status_code == 422


def test_request_error_on_500() -> None:
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(500, {"error": "internal"})
    client = FHIRClient(client=mock)

    with pytest.raises(FHIRRequestError) as exc_info:
        client.metadata()
    assert exc_info.value.status_code == 500


# -- context manager -------------------------------------------------------


def test_context_manager() -> None:
    mock = MagicMock(spec=httpx.Client)
    with FHIRClient(client=mock) as client:
        assert client is not None


def test_search_bypasses_hapi_search_cache() -> None:
    """Searches must send Cache-Control: no-cache — HAPI's per-URL search
    cache (default 60s) otherwise serves stale results to read-before-write
    validation like the OR overlap check."""
    bundle_dict = {"resourceType": "Bundle", "type": "searchset"}
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(200, bundle_dict)
    client = FHIRClient(client=mock)

    client.search(Patient, {"family": "Adams"})

    headers = mock.get.call_args.kwargs["headers"]
    assert headers["Cache-Control"] == "no-cache"


def test_read_does_not_send_no_cache() -> None:
    """Direct reads aren't served from the search cache; keep them plain."""
    mock = MagicMock(spec=httpx.Client)
    mock.get.return_value = _response(200, _PATIENT_DICT)
    client = FHIRClient(client=mock)

    client.read(Patient, "42")

    headers = mock.get.call_args.kwargs["headers"]
    assert "Cache-Control" not in headers
