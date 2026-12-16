# SPDX-License-Identifier: Apache-2.0
"""Typed FHIR R4 client over httpx.

Thin wrapper providing create/read/update/search and transaction-bundle POST
(the v0.5 ``docs/FHIR.md`` §8, at the tag ``v0.5.0``). Sync-only — matches SimPy's
single-threaded model. Uses
``fhir.resources.R4B`` pydantic models for typed serialization/deserialization.
"""

from __future__ import annotations

from types import TracebackType
from typing import Any, TypeVar

import httpx
from fhir.resources.R4B.bundle import Bundle
from fhir.resources.R4B.capabilitystatement import CapabilityStatement
from fhir.resources.R4B.resource import Resource

from .exceptions import (
    FHIRClientError,
    FHIRRequestError,
    FHIRResourceNotFoundError,
    FHIRTransactionError,
    FHIRValidationError,
)

R = TypeVar("R", bound=Resource)

_FHIR_HEADERS = {
    "Accept": "application/fhir+json",
    "Content-Type": "application/fhir+json",
}

# HAPI caches search result sets per search URL for
# reuse_cached_search_results_millis (default 60s), so a search repeated
# shortly after a write returns stale results — which breaks
# read-before-write validation (e.g. OR overlap checks). The cache buys
# nothing for a single-tenant sim store, so always bypass it on searches.
_FHIR_SEARCH_HEADERS = {**_FHIR_HEADERS, "Cache-Control": "no-cache"}


class FHIRClient:
    """Synchronous FHIR R4 client backed by ``httpx.Client``."""

    def __init__(
        self,
        base_url: str = "http://localhost:8080/fhir",
        *,
        client: httpx.Client | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=self._base_url, headers=_FHIR_HEADERS, timeout=timeout
        )

    # -- context manager --------------------------------------------------

    def __enter__(self) -> FHIRClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    # -- CRUD --------------------------------------------------------------

    def create(self, resource: R) -> R:
        """POST a new resource; returns the created resource with server-assigned id."""
        rtype = resource.__resource_type__
        body = resource.model_dump(mode="json", exclude_none=True)
        resp = self._client.post(f"/{rtype}", json=body, headers=_FHIR_HEADERS)
        self._raise_for_status(resp, rtype)
        return type(resource).model_validate(resp.json())

    def read(self, resource_type: type[R], resource_id: str) -> R:
        """GET a resource by type and id."""
        rtype = resource_type.__resource_type__
        resp = self._client.get(f"/{rtype}/{resource_id}", headers=_FHIR_HEADERS)
        if resp.status_code in (404, 410):
            raise FHIRResourceNotFoundError(str(rtype), resource_id, resp.text)
        self._raise_for_status(resp, str(rtype))
        return resource_type.model_validate(resp.json())

    def update(self, resource: R) -> R:
        """PUT (full update) an existing resource. The resource must have an ``id``."""
        rtype = resource.__resource_type__
        rid = getattr(resource, "id", None)
        if not rid:
            raise FHIRClientError("Cannot update a resource without an id")
        body = resource.model_dump(mode="json", exclude_none=True)
        resp = self._client.put(f"/{rtype}/{rid}", json=body, headers=_FHIR_HEADERS)
        self._raise_for_status(resp, rtype)
        return type(resource).model_validate(resp.json())

    def search(
        self,
        resource_type: type[R],
        params: dict[str, str] | list[tuple[str, str]] | None = None,
    ) -> list[R]:
        """GET a search bundle and return the list of matching resources.

        *params* may be a list of pairs to repeat a key (FHIR range
        searches like ``date=ge…&date=lt…``).
        """
        rtype = resource_type.__resource_type__
        # tuple-of-pairs (not list) so the invariant list type doesn't fight
        # httpx's broader value union.
        query = tuple(params) if isinstance(params, list) else (params or {})
        resp = self._client.get(f"/{rtype}", params=query, headers=_FHIR_SEARCH_HEADERS)
        self._raise_for_status(resp, str(rtype))
        bundle = Bundle.model_validate(resp.json())
        if not bundle.entry:
            return []
        return [
            resource_type.model_validate(e.resource.model_dump(mode="json", exclude_none=True))
            for e in bundle.entry
            if e.resource is not None
        ]

    # -- transaction -------------------------------------------------------

    def transaction(self, bundle: Bundle) -> Bundle:
        """POST a transaction ``Bundle`` to the server base."""
        if bundle.type != "transaction":
            raise ValueError(f"Expected bundle type 'transaction', got '{bundle.type}'")
        body = bundle.model_dump(mode="json", exclude_none=True)
        resp = self._client.post("/", json=body, headers=_FHIR_HEADERS)
        if resp.status_code >= 400:
            raise FHIRTransactionError(resp.status_code, resp.text, "Transaction bundle failed")
        return Bundle.model_validate(resp.json())

    def upsert(self, resources: list[dict[str, Any]]) -> dict[tuple[str, str], int]:
        """Write resources as one transaction of ``PUT``s with client-assigned ids, and return
        the version the server gave each (E14), as far as its response says.

        The caller assigns every id, so there is no round trip to learn what the server called
        anything. A resource may appear once only: the server refuses a transaction that names
        one resource twice.
        """
        if not resources:
            return {}
        resp = self._client.post("/", json=upsert_bundle(resources), headers=_FHIR_HEADERS)
        if resp.status_code >= 400:
            raise FHIRTransactionError(resp.status_code, resp.text, "Upsert transaction failed")
        try:
            entries = resp.json().get("entry", [])
        except ValueError:
            return {}
        return transaction_versions(resources, entries)

    # -- metadata ----------------------------------------------------------

    def metadata(self) -> CapabilityStatement:
        """GET ``/metadata`` — the server's CapabilityStatement (health check)."""
        resp = self._client.get("/metadata", headers=_FHIR_HEADERS)
        self._raise_for_status(resp, "CapabilityStatement")
        return CapabilityStatement.model_validate(resp.json())

    # -- internals ---------------------------------------------------------

    @staticmethod
    def _raise_for_status(resp: httpx.Response, context: str | None = None) -> None:
        if resp.status_code < 400:
            return
        ctx = f" ({context})" if context else ""
        if resp.status_code == 422:
            raise FHIRValidationError(resp.status_code, resp.text, f"Validation failed{ctx}")
        if resp.status_code in (404, 410):
            raise FHIRRequestError(resp.status_code, resp.text, f"Not found{ctx}")
        raise FHIRRequestError(resp.status_code, resp.text, f"FHIR request failed{ctx}")


def upsert_bundle(resources: list[dict[str, Any]]) -> dict[str, Any]:
    """A transaction bundle that ``PUT``s each resource at its own id."""
    seen: set[str] = set()
    entries = []
    for resource in resources:
        key = f"{resource['resourceType']}/{resource['id']}"
        if key in seen:
            raise ValueError(f"{key} appears twice; a transaction may name a resource once")
        seen.add(key)
        entries.append({"resource": resource, "request": {"method": "PUT", "url": key}})
    return {"resourceType": "Bundle", "type": "transaction", "entry": entries}


def transaction_versions(
    resources: list[dict[str, Any]], entries: list[dict[str, Any]]
) -> dict[tuple[str, str], int]:
    """The version a transaction response gives each resource sent, matched in order (E14):
    from ``response.etag`` (``W/"3"``) or the ``_history`` in ``response.location``."""
    found: dict[tuple[str, str], int] = {}
    for resource, entry in zip(resources, entries, strict=False):
        answer = entry.get("response") or {}
        version: str | None = None
        etag = str(answer.get("etag") or "")
        if etag:
            version = etag.removeprefix("W/").strip('"')
        elif "/_history/" in str(answer.get("location") or ""):
            version = str(answer["location"]).rsplit("/_history/", 1)[1].split("/")[0]
        if version and version.isdigit():
            found[(str(resource["resourceType"]), str(resource["id"]))] = int(version)
    return found
