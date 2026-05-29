# SPDX-License-Identifier: Apache-2.0
"""Tests for the FHIR client exception hierarchy."""

from __future__ import annotations

from wardsim_fhir.exceptions import (
    FHIRClientError,
    FHIRRequestError,
    FHIRResourceNotFoundError,
    FHIRTransactionError,
    FHIRValidationError,
)


def test_hierarchy() -> None:
    assert issubclass(FHIRRequestError, FHIRClientError)
    assert issubclass(FHIRResourceNotFoundError, FHIRRequestError)
    assert issubclass(FHIRValidationError, FHIRRequestError)
    assert issubclass(FHIRTransactionError, FHIRRequestError)


def test_request_error_carries_status_and_body() -> None:
    err = FHIRRequestError(422, '{"issue": []}')
    assert err.status_code == 422
    assert err.body == '{"issue": []}'
    assert "422" in str(err)


def test_not_found_error_includes_resource_info() -> None:
    err = FHIRResourceNotFoundError("Patient", "123")
    assert err.resource_type == "Patient"
    assert err.resource_id == "123"
    assert err.status_code == 404
    assert "Patient/123" in str(err)
