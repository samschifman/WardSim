# SPDX-License-Identifier: Apache-2.0
"""Shortened case schedule — filters the full 4-week schedule to June 8-26."""

from __future__ import annotations

from knee_replacement.seed.schedule import CaseDef, _generate_case_schedule

START_DATE = "2026-06-08"
END_DATE = "2026-06-26"


def _generate_short_schedule() -> list[CaseDef]:
    """Return cases from the full schedule filtered to the short date range."""
    all_cases = _generate_case_schedule()
    return [c for c in all_cases if START_DATE <= c.date <= END_DATE]
