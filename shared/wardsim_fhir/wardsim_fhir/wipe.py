# SPDX-License-Identifier: Apache-2.0
"""Wipe all FHIR resources from the server for reset.

Uses cascading delete when available (HAPI ``allow_cascading_deletes`` must
be enabled). Deletes in reverse-dependency order to minimize reference errors.
"""

from __future__ import annotations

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


def wipe_all(client: FHIRClient, cascade: bool = True) -> int:
    """Delete all resources from the FHIR server. Returns total deleted count."""
    deleted = 0
    for rtype in _RESOURCE_TYPES_IN_DELETE_ORDER:
        deleted += _delete_all_of_type(client, rtype, cascade=cascade)
    return deleted


def _delete_all_of_type(client: FHIRClient, resource_type: str, cascade: bool) -> int:
    deleted = 0
    params: dict[str, str] = {}
    if cascade:
        params["_cascade"] = "delete"

    while True:
        resp = client._client.get(
            f"/{resource_type}",
            params={"_count": "50"},
            headers={"Accept": "application/fhir+json"},
        )
        if resp.status_code != 200:
            break

        data = resp.json()
        entries = data.get("entry", [])
        if not entries:
            break

        for entry in entries:
            resource = entry.get("resource", {})
            rid = resource.get("id")
            if not rid:
                continue
            try:
                del_resp = client._client.delete(
                    f"/{resource_type}/{rid}",
                    params=params,
                    headers={"Accept": "application/fhir+json"},
                )
                if del_resp.status_code in (200, 204):
                    deleted += 1
            except httpx.HTTPError:
                continue

    return deleted
