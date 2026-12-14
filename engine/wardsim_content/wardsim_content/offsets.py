# SPDX-License-Identifier: Apache-2.0
"""Durations and timeline offsets in content.

Carries the v0.5 timeline grammar across (``T-Nd`` before an anchor became ``T+Nd`` after the
start of a run), with parameterised offsets such as ``T+{surge_day}d`` and absolute ISO
date-times kept.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

_UNIT_SECONDS = {"d": 86400.0, "h": 3600.0, "m": 60.0, "s": 1.0}
_PART = re.compile(r"(\d+(?:\.\d+)?|\{\w+\})([dhms])")
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T")


def parse_duration(text: str, params: dict[str, float] | None = None) -> float:
    """``28d``, ``36h``, ``3d3h``, ``{key}h`` — as seconds."""
    params = params or {}
    text = text.strip()
    position, total = 0, 0.0
    for match in _PART.finditer(text):
        if match.start() != position:
            raise ValueError(f"not a duration: '{text}'")
        amount, unit = match.group(1), match.group(2)
        if amount.startswith("{"):
            key = amount[1:-1]
            if key not in params:
                raise ValueError(f"missing parameter '{key}' for '{text}'")
            number = float(params[key])
        else:
            number = float(amount)
        total += number * _UNIT_SECONDS[unit]
        position = match.end()
    if position != len(text) or position == 0:
        raise ValueError(f"not a duration: '{text}'")
    return total


def resolve_offset(at: str, start: datetime, params: dict[str, float] | None = None) -> float:
    """When a disruption event falls, in simulated seconds after the start of the run.

    ``at`` is ``T+<duration>`` or an ISO 8601 date-time.
    """
    at = at.strip()
    if _ISO.match(at):
        moment = datetime.fromisoformat(at.replace("Z", "+00:00"))
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        seconds = (moment - start).total_seconds()
    elif at == "T+0":
        seconds = 0.0
    elif at.startswith("T+"):
        seconds = parse_duration(at[2:], params)
    else:
        raise ValueError(f"an offset is 'T+<duration>' or a date-time, not '{at}'")
    if seconds < 0:
        raise ValueError(f"'{at}' is before the start of the run")
    return seconds


def parse_time_of_day(text: str) -> float:
    """``07:30`` as seconds after midnight."""
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", text.strip())
    if not match or int(match.group(1)) > 24 or int(match.group(2)) > 59:
        raise ValueError(f"not a time of day: '{text}'")
    return int(match.group(1)) * 3600.0 + int(match.group(2)) * 60.0


def resolve_changes(
    changes: list[dict[str, Any]],
    start: datetime,
    params: dict[str, float] | None = None,
    origin: float = 0.0,
) -> list[dict[str, Any]]:
    """A disruption event's changes with their moments made simulated time (C1): ``rostered_at``
    — whom a change takes, those rostered on then — given as ``T+...`` like an event's ``at``."""
    out = []
    for change in changes:
        change = dict(change)
        if isinstance(change.get("rostered_at"), str):
            change["rostered_at"] = origin + resolve_offset(change["rostered_at"], start, params)
        out.append(change)
    return out
