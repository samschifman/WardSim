# SPDX-License-Identifier: Apache-2.0
"""Wipe all FHIR resources from the server for reset.

Preferred path: HAPI's ``$expunge`` with ``expungeEverything``
(requires ``hapi.fhir.allow_placeholder_references`` or expunge
enabled in HAPI config). Falls back to type-level conditional
cascade deletes in reverse-dependency order.
"""

from __future__ import annotations

import re

import httpx

from .client import FHIRClient

_RESOURCE_TYPES_IN_DELETE_ORDER = [
    "Observation",
    "Immunization",
    "MedicationRequest",
    "AllergyIntolerance",
    "Procedure",
    "Encounter",
    "Appointment",
    "Slot",
    "Schedule",
    "ServiceRequest",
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
    """Delete all resources from the FHIR server. Returns total deleted count.

    Tries HAPI ``$expunge`` first (instant); falls back to per-type
    cascade deletes if the server doesn't support expunge.
    """
    count = _try_expunge(client)
    if count >= 0:
        return count

    deleted = 0
    for rtype in _RESOURCE_TYPES_IN_DELETE_ORDER:
        deleted += _delete_type(client, rtype, cascade=cascade)
    return deleted


def _try_expunge(client: FHIRClient) -> int:
    """Attempt HAPI ``$expunge`` with ``expungeEverything``.

    Returns the number of resources expunged, or -1 if the server
    does not support the operation.
    """
    body = {
        "resourceType": "Parameters",
        "parameter": [
            {"name": "expungeDeletedResources", "valueBoolean": True},
            {"name": "expungeEverything", "valueBoolean": True},
            {"name": "_count", "valueInteger": 100_000},
        ],
    }
    try:
        resp = client._client.post(
            "/$expunge",
            json=body,
            headers={
                "Accept": "application/fhir+json",
                "Content-Type": "application/fhir+json",
            },
            timeout=60.0,
        )
    except httpx.HTTPError:
        return -1

    if resp.status_code >= 400:
        return -1

    try:
        data = resp.json()
        for param in data.get("parameter", []):
            if param.get("name") == "count":
                return int(param.get("valueInteger", 0))
        return 0
    except (ValueError, KeyError):
        return 0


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


#: Everything the simulator or an agent is known to write, to check a wipe left nothing (A13).
WRITTEN_TYPES = sorted({*_RESOURCE_TYPES_IN_DELETE_ORDER, "Specimen", "DiagnosticReport"})


def remaining(client: FHIRClient) -> dict[str, int]:
    """How many of each kind are still on the server, for those with any."""
    left: dict[str, int] = {}
    for resource_type in WRITTEN_TYPES:
        try:
            resp = client._client.get(
                f"/{resource_type}",
                params={"_summary": "count"},
                headers={"Accept": "application/fhir+json", "Cache-Control": "no-cache"},
            )
        except httpx.HTTPError:
            continue
        if resp.status_code != 200:
            continue
        try:
            total = int(resp.json().get("total", 0))
        except (ValueError, TypeError):
            continue
        if total:
            left[resource_type] = total
    return left


def empty_the_server(client: FHIRClient) -> int:
    """Wipe the server and check that nothing is left; raise if anything is (A13)."""
    deleted = wipe_all(client)
    left = remaining(client)
    if left:
        raise RuntimeError(f"the record server still holds {left} after being emptied")
    return deleted
