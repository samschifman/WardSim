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
from .extensions import (
    CS_OR_ROOM_STATUS,
    CS_SHIFT_TYPE,
    CS_SURGICAL_PHASE,
    EXT_OR_STATUS_SINCE,
    EXT_SHIFT_TYPE,
    EXT_SURGICAL_PHASE,
    or_status_coding,
    or_status_since_extension,
    shift_type_extension,
    surgical_phase_extension,
)
from .seed_loader import load_seed
from .terminology import find as terminology_find
from .terminology import verify as terminology_verify
from .wipe import wipe_all

__all__ = [
    "CS_OR_ROOM_STATUS",
    "CS_SHIFT_TYPE",
    "CS_SURGICAL_PHASE",
    "EXT_OR_STATUS_SINCE",
    "EXT_SHIFT_TYPE",
    "EXT_SURGICAL_PHASE",
    "FHIRClient",
    "FHIRClientError",
    "FHIRRequestError",
    "FHIRResourceNotFoundError",
    "FHIRTransactionError",
    "FHIRValidationError",
    "TransactionBundleBuilder",
    "load_seed",
    "or_status_coding",
    "or_status_since_extension",
    "shift_type_extension",
    "surgical_phase_extension",
    "terminology_find",
    "terminology_verify",
    "wipe_all",
]

__version__ = "0.1.0"
