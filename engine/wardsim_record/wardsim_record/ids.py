# SPDX-License-Identifier: Apache-2.0
"""Resource ids: assigned by the engine, never learned from the server."""

from __future__ import annotations

import hashlib
import re

_UNSAFE = re.compile(r"[^A-Za-z0-9\-.]")


def fhir_id(entity_id: str) -> str:
    """A FHIR-legal id (letters, digits, ``-`` and ``.``, at most 64) for an engine entity id.

    Engine ids contain ``/``. Anything illegal becomes ``-``; an id that would be too long is
    shortened and given a digest so two long ids never collide.
    """
    safe = _UNSAFE.sub("-", entity_id)
    if len(safe) <= 64:
        return safe
    digest = hashlib.sha256(entity_id.encode()).hexdigest()[:10]
    return f"{safe[:53]}-{digest}"
