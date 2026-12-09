# SPDX-License-Identifier: Apache-2.0
"""FHIR client exception hierarchy."""

from __future__ import annotations


class FHIRClientError(Exception):
    """Base exception for all FHIR client errors."""


class FHIRRequestError(FHIRClientError):
    """An HTTP request to the FHIR server failed."""

    def __init__(self, status_code: int, body: str, message: str | None = None) -> None:
        self.status_code = status_code
        self.body = body
        super().__init__(message or f"FHIR request failed (HTTP {status_code})")


class FHIRResourceNotFoundError(FHIRRequestError):
    """The requested resource does not exist (HTTP 404/410)."""

    def __init__(self, resource_type: str, resource_id: str, body: str = "") -> None:
        self.resource_type = resource_type
        self.resource_id = resource_id
        super().__init__(404, body, f"{resource_type}/{resource_id} not found")


class FHIRValidationError(FHIRRequestError):
    """The server rejected the resource as invalid (HTTP 422 or OperationOutcome error)."""


class FHIRTransactionError(FHIRRequestError):
    """A transaction bundle was rejected or partially failed."""

    def __init__(self, status_code: int, body: str, message: str | None = None) -> None:
        # Say what the server said: a bare "transaction failed" cannot be acted on.
        said = " ".join(body.split())[:400]
        super().__init__(
            status_code, body, f"{message or 'Transaction failed'} (HTTP {status_code}): {said}"
        )
