# SPDX-License-Identifier: Apache-2.0
"""Local timezone utilities for FHIR datetime generation."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from zoneinfo import ZoneInfo


def sim_timezone() -> ZoneInfo:
    """Return the ``ZoneInfo`` for the configured ``WARDSIM_TZ``."""
    tz_name = os.environ.get("WARDSIM_TZ", "UTC")
    try:
        return ZoneInfo(tz_name)
    except (KeyError, ValueError):
        return ZoneInfo("UTC")


def local_offset_str() -> str:
    """Return the UTC offset for the configured timezone as ``-04:00``.

    Reads the ``WARDSIM_TZ`` environment variable (an IANA zone name such as
    ``America/New_York``).  Falls back to ``UTC`` if unset.
    """
    tz_name = os.environ.get("WARDSIM_TZ", "UTC")
    try:
        tz = ZoneInfo(tz_name)
    except (KeyError, ValueError):
        return "+00:00"
    now = datetime.now(UTC).astimezone(tz)
    offset = now.utcoffset()
    if offset is None:
        return "+00:00"
    total_seconds = int(offset.total_seconds())
    sign = "+" if total_seconds >= 0 else "-"
    total_seconds = abs(total_seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60
    return f"{sign}{hours:02d}:{minutes:02d}"
