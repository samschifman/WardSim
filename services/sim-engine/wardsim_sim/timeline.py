# SPDX-License-Identifier: Apache-2.0
"""Timeline offset parser and resolver.

Parses ``T-Nd``, ``T-Nh``, ``T-Nm``, ``T-0`` offsets (relative to an anchor
datetime) and resolves parameterized offsets like ``T-{param}h``. Offsets
represent time *before* the anchor (ARCHITECTURE §6). ISO 8601 datetime
strings are also accepted for absolute scheduling.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any

from wardsim_contracts.scenario import TimelineEntry

_FIXED_RE = re.compile(r"^T-(\d+)([dhm])$")
_PARAM_RE = re.compile(r"^T-\{(\w+)\}([dhm])$")
_ZERO_RE = re.compile(r"^T-0$")
_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T")

_UNIT_MAP = {"d": "days", "h": "hours", "m": "minutes"}


def parse_offset(offset: str) -> timedelta:
    """Parse a fixed offset string into a timedelta (negative = before anchor).

    Raises ``ValueError`` for unrecognized formats or parameterized offsets.
    """
    if _ZERO_RE.match(offset):
        return timedelta(0)

    m = _FIXED_RE.match(offset)
    if m:
        value = int(m.group(1))
        unit = _UNIT_MAP[m.group(2)]
        return -timedelta(**{unit: value})

    if _PARAM_RE.match(offset):
        raise ValueError(
            f"Parameterized offset {offset!r} requires resolve_offset()"
        )

    raise ValueError(f"Invalid timeline offset: {offset!r}")


def resolve_offset(offset: str, params: dict[str, Any]) -> timedelta:
    """Resolve a possibly-parameterized offset into a timedelta."""
    if _ZERO_RE.match(offset):
        return timedelta(0)

    m = _FIXED_RE.match(offset)
    if m:
        return parse_offset(offset)

    m = _PARAM_RE.match(offset)
    if m:
        key = m.group(1)
        unit = _UNIT_MAP[m.group(2)]
        if key not in params:
            raise ValueError(f"Missing parameter {key!r} for offset {offset!r}")
        value = int(params[key])
        return -timedelta(**{unit: value})

    raise ValueError(f"Invalid timeline offset: {offset!r}")


def resolve_timeline(
    entries: list[TimelineEntry],
    params: dict[str, Any],
    anchor: datetime,
) -> list[tuple[datetime, TimelineEntry]]:
    """Resolve all timeline entries to absolute datetimes, sorted chronologically."""
    resolved = []
    for entry in entries:
        if _ISO_RE.match(entry.at):
            dt = _parse_iso(entry.at)
            resolved.append((dt, entry))
        else:
            delta = resolve_offset(entry.at, params)
            resolved.append((anchor + delta, entry))
    resolved.sort(key=lambda x: x[0])
    return resolved


def _parse_iso(value: str) -> datetime:
    """Parse an ISO 8601 datetime string, ensuring timezone awareness."""
    value = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt


def compute_sim_start(
    resolved: list[tuple[datetime, TimelineEntry]],
) -> datetime:
    """Return the earliest datetime from a resolved timeline."""
    if not resolved:
        raise ValueError("Cannot compute sim start from empty timeline")
    return resolved[0][0]
