# SPDX-License-Identifier: Apache-2.0
"""Wipe all FHIR resources from the server for reset.

Uses type-level conditional deletes with cascading (HAPI
``allow_cascading_deletes`` must be enabled). Deletes in
reverse-dependency order to minimize reference errors.
"""

from __future__ import annotations

import re

import httpx

from .client import FHIRClient

_RESOURCE_TYPES_IN_DELETE_ORDER = [
    "Observation",
    "Appointment",
    "Slot",
    "Schedule",
    "ServiceRequest",
    "Procedure",
    "Flag",
    "Communication",
    "Task",
    "Condition",
    "Device",
    "DeviceDefinition",
    "PlanDefinition",
    "HealthcareService",
    "PractitionerRole",
    "Practitioner",
    "Organization",
    "Location",
    "Patient",
]

_DELETED_RE = re.compile(r"Successfully deleted (\d+)")


def wipe_all(client: FHIRClient, cascade: bool = True) -> int:
    """Delete all resources from the FHIR server. Returns total deleted count."""
    deleted = 0
    for rtype in _RESOURCE_TYPES_IN_DELETE_ORDER:
        deleted += _delete_type(client, rtype, cascade=cascade)
    return deleted


def _delete_type(client: FHIRClient, resource_type: str, cascade: bool) -> int:
    """Issue a type-level conditional delete for all instances."""
    params: dict[str, str] = {}
    if cascade:
        params["_cascade"] = "delete"

    try:
        resp = client._client.delete(
            f"/{resource_type}",
            params=params,
            headers={"Accept": "application/fhir+json"},
        )
    except httpx.HTTPError:
        return 0

    if resp.status_code not in (200, 204):
        return 0

    try:
        data = resp.json()
        diag = data.get("issue", [{}])[0].get("diagnostics", "")
        m = _DELETED_RE.search(diag)
        return int(m.group(1)) if m else 0
    except (ValueError, KeyError, IndexError):
        return 0
