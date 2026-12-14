# SPDX-License-Identifier: Apache-2.0
"""Shared FHIR client, bundle helpers, terminology lookup, and seeding for WardSim."""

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
from .seed_loader import load_seed
from .terminology import find as terminology_find
from .terminology import verify as terminology_verify
from .wipe import wipe_all

__all__ = [
    "FHIRClient",
    "FHIRClientError",
    "FHIRRequestError",
    "FHIRResourceNotFoundError",
    "FHIRTransactionError",
    "FHIRValidationError",
    "TransactionBundleBuilder",
    "load_seed",
    "terminology_find",
    "terminology_verify",
    "wipe_all",
]

__version__ = "0.1.0"
