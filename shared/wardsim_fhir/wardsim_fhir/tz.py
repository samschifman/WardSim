# SPDX-License-Identifier: Apache-2.0
"""Local timezone utilities for FHIR datetime generation."""

from __future__ import annotations

from datetime import UTC, datetime


def local_offset_str() -> str:
    """Return the local UTC offset as a FHIR-compatible string, e.g. ``-04:00``.

    Uses the system timezone at call time. Falls back to ``+00:00`` if
    the offset cannot be determined.
    """
    now = datetime.now(UTC).astimezone()
    offset = now.utcoffset()
    if offset is None:
        return "+00:00"
    total_seconds = int(offset.total_seconds())
    sign = "+" if total_seconds >= 0 else "-"
    total_seconds = abs(total_seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60
    return f"{sign}{hours:02d}:{minutes:02d}"
