# SPDX-License-Identifier: Apache-2.0
"""Helper for constructing FHIR transaction Bundles with ``urn:uuid`` references.

Follows the v0.5 seeding conventions (``docs/FHIR.md`` §8, at the tag ``v0.5.0``): each entry
gets a ``urn:uuid:`` fullUrl, a POST request, and resources can cross-reference each other by label.
"""

from __future__ import annotations

import uuid

from fhir.resources.R4B.bundle import Bundle, BundleEntry, BundleEntryRequest
from fhir.resources.R4B.resource import Resource


class TransactionBundleBuilder:
    """Build a FHIR transaction ``Bundle`` with ``urn:uuid`` references."""

    def __init__(self) -> None:
        self._entries: list[BundleEntry] = []
        self._labels: dict[str, str] = {}

    def add(self, resource: Resource, label: str | None = None) -> str:
        """Add a resource to the bundle.

        Returns the ``urn:uuid:...`` reference for cross-linking. If *label* is
        given, the reference can also be retrieved later via :meth:`ref`.
        """
        urn = f"urn:uuid:{uuid.uuid4()}"

        if label is not None:
            if label in self._labels:
                raise ValueError(f"Duplicate label: {label!r}")
            self._labels[label] = urn

        rtype = resource.__resource_type__
        entry = BundleEntry(
            fullUrl=urn,
            resource=resource,
            request=BundleEntryRequest(method="POST", url=str(rtype)),
        )
        self._entries.append(entry)
        return urn

    @property
    def labels(self) -> dict[str, str]:
        """Return a copy of the label → ``urn:uuid`` mapping."""
        return dict(self._labels)

    def ref(self, label: str) -> str:
        """Return the ``urn:uuid:...`` for a previously labeled resource."""
        try:
            return self._labels[label]
        except KeyError:
            raise KeyError(f"Unknown label: {label!r}") from None

    def build(self) -> Bundle:
        """Assemble and return the transaction ``Bundle``."""
        return Bundle(type="transaction", entry=self._entries or None)
