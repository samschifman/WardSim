# SPDX-License-Identifier: Apache-2.0
"""Seed loader — POST transaction bundles and capture server-assigned IDs."""

from __future__ import annotations

import re

from fhir.resources.R4B.bundle import Bundle

from .client import FHIRClient


def load_seed(client: FHIRClient, bundle: Bundle) -> dict[str, str]:
    """POST a transaction bundle and return a mapping of urn:uuid -> server-assigned reference.

    The returned dict maps each request ``fullUrl`` (e.g. ``urn:uuid:abc...``)
    to the server-assigned reference (e.g. ``Patient/123``), extracted from
    the response bundle's ``entry[].response.location``.
    """
    response = client.transaction(bundle)
    id_map: dict[str, str] = {}

    if not response.entry or not bundle.entry:
        return id_map

    for req_entry, resp_entry in zip(bundle.entry, response.entry, strict=False):
        urn = str(req_entry.fullUrl) if req_entry.fullUrl else None
        if urn is None:
            continue

        location = None
        if resp_entry.response and resp_entry.response.location:
            location = str(resp_entry.response.location)
            match = re.match(r"(\w+/[^/]+)", location)
            if match:
                location = match.group(1)

        if location:
            id_map[urn] = location

    return id_map
