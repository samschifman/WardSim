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

    Tries HAPI ``$expunge`` first (instant); falls back to per-type cascade deletes, over every
    type the server says it holds (R1-5), the known ones first in reverse-dependency order.
    """
    count = _try_expunge(client)
    if count >= 0:
        return count

    deleted = 0
    known = list(_RESOURCE_TYPES_IN_DELETE_ORDER)
    try:
        others = [t for t in server_types(client) if t not in known]
    except RuntimeError:
        others = []  # the check that follows will say what is left
    for rtype in known + others:
        deleted += _delete_type(client, rtype, cascade=cascade)
    return deleted


def server_types(client: FHIRClient) -> list[str]:
    """Every resource type the server's CapabilityStatement says it holds. Raises if it cannot
    say: a wipe is checked over all of them, not over a list of what is expected (R1-5)."""
    try:
        resp = client._client.get("/metadata", headers={"Accept": "application/fhir+json"})
    except httpx.HTTPError as exc:
        raise RuntimeError(f"the record server's capabilities could not be read: {exc}") from exc
    if resp.status_code != 200:
        raise RuntimeError(f"the record server's capabilities: HTTP {resp.status_code}")
    try:
        types = sorted(
            {
                str(r["type"])
                for rest in resp.json().get("rest", [])
                for r in rest.get("resource", [])
                if r.get("type")
            }
        )
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise RuntimeError("the record server's capabilities could not be read") from exc
    if not types:
        raise RuntimeError("the record server lists no resource types")
    return types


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


def remaining(client: FHIRClient) -> dict[str, int]:
    """How many of each kind are still on the server, for those with any — over every type the
    server holds. Raises unless every count is a plain answer (R1-5): a server that cannot say
    how much it holds is not taken to hold nothing."""
    left: dict[str, int] = {}
    for resource_type in server_types(client):
        try:
            resp = client._client.get(
                f"/{resource_type}",
                params={"_summary": "count"},
                headers={"Accept": "application/fhir+json", "Cache-Control": "no-cache"},
            )
        except httpx.HTTPError as exc:
            raise RuntimeError(f"could not count {resource_type} on the record server") from exc
        if resp.status_code != 200:
            raise RuntimeError(f"could not count {resource_type}: HTTP {resp.status_code}")
        try:
            total = int(resp.json()["total"])
        except (ValueError, TypeError, KeyError) as exc:
            raise RuntimeError(f"the count of {resource_type} gave no total") from exc
        if total:
            left[resource_type] = total
    return left


def empty_the_server(client: FHIRClient) -> int:
    """Wipe the server and check that nothing is left; raise if anything is, or if the server
    cannot show that nothing is (A13, R1-5)."""
    deleted = wipe_all(client)
    left = remaining(client)
    if left:
        raise RuntimeError(f"the record server still holds {left} after being emptied")
    return deleted
