# SPDX-License-Identifier: Apache-2.0
"""OR performance metrics — the demo "scoreboard".

Shape per ARCHITECTURE.md §17; rationale in DOMAIN.md §7. Delivered on ``GET /api/sim/metrics``
and carried by ``metrics.updated`` events. JSON uses camelCase keys (aliases below).
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class CaseStatus(StrEnum):
    """Headline status of the scenario's focal case."""

    ON_TRACK = "on_track"
    AT_RISK = "at_risk"
    DELAYED = "delayed"
    SAVED = "saved"
    CANCELLED = "cancelled"


class MetricsSnapshot(BaseModel):
    """A point-in-time OR scoreboard.

    Example (ARCHITECTURE §17)::

        {"firstCaseOnTime": true, "cancellations": 0, "utilizationPct": 92,
         "turnoverMinAvg": 28, "caseStatus": "on_track"}
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    first_case_on_time: bool | None = Field(default=None, alias="firstCaseOnTime")
    cancellations: int = 0
    utilization_pct: float | None = Field(default=None, alias="utilizationPct")
    turnover_min_avg: float | None = Field(default=None, alias="turnoverMinAvg")
    case_status: CaseStatus = Field(default=CaseStatus.ON_TRACK, alias="caseStatus")
