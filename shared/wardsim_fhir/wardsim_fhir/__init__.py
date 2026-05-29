# SPDX-License-Identifier: Apache-2.0
"""Shared FHIR client and bundle helpers for WardSim.

The FHIR REST client (httpx + fhir.resources) provides create/read/update/search
and transaction-bundle POST per FHIR.md §8. The ``terminology_lookup`` helper
(FHIR.md §4.4/§10) is added in Phase 2.
"""

from __future__ import annotations

from .bundle_builder import TransactionBundleBuilder
from .client import FHIRClient
from .exceptions import (
    FHIRClientError,
    FHIRRequestError,
    FHIRResourceNotFoundError,
    FHIRTransactionError,
    FHIRValidationError,
)

__all__ = [
    "FHIRClient",
    "TransactionBundleBuilder",
    "FHIRClientError",
    "FHIRRequestError",
    "FHIRResourceNotFoundError",
    "FHIRTransactionError",
    "FHIRValidationError",
]

__version__ = "0.1.0"
