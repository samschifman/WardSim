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


class CaseOutcome(StrEnum):
    """What happened to a disrupted case (DOMAIN §7b)."""

    SAVED = "saved"
    RESCHEDULED = "rescheduled"
    CANCELLED = "cancelled"


class CaseOutcomeRecord(BaseModel):
    """Per-disrupted-case outcome with score (DOMAIN §7b)."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    appointment_ref: str = Field(alias="appointmentRef")
    patient_name: str = Field(default="", alias="patientName")
    outcome: CaseOutcome
    delay_minutes: float | None = Field(default=None, alias="delayMinutes")
    score: float


class ORUtilizationRecord(BaseModel):
    """Per-OR-room utilization snapshot."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    location_ref: str = Field(alias="locationRef")
    location_name: str = Field(default="", alias="locationName")
    used_minutes: float = Field(alias="usedMinutes")
    available_minutes: float = Field(alias="availableMinutes")
    utilization_pct: float = Field(alias="utilizationPct")


class MetricsSnapshot(BaseModel):
    """A point-in-time OR scoreboard.

    Example (ARCHITECTURE §17)::

        {"firstCaseOnTime": true, "cancellations": 0, "utilizationPct": 92,
         "turnoverMinAvg": 28, "caseStatus": "on_track", "runScore": 0.85}
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    first_case_on_time: bool | None = Field(default=None, alias="firstCaseOnTime")
    cancellations: int = 0
    utilization_pct: float | None = Field(default=None, alias="utilizationPct")
    turnover_min_avg: float | None = Field(default=None, alias="turnoverMinAvg")
    case_status: CaseStatus = Field(default=CaseStatus.ON_TRACK, alias="caseStatus")
    case_outcomes: list[CaseOutcomeRecord] = Field(
        default_factory=list,
        alias="caseOutcomes",
    )
    or_utilization: list[ORUtilizationRecord] = Field(
        default_factory=list,
        alias="orUtilization",
    )
    run_score: float | None = Field(default=None, alias="runScore")


class RunScorecard(BaseModel):
    """Persisted end-of-run scorecard for run-to-run comparison (DOMAIN §7b)."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    run_id: str = Field(alias="runId")
    scenario_id: str = Field(alias="scenarioId")
    completed_at: str = Field(alias="completedAt")
    run_score: float = Field(alias="runScore")
    final_metrics: MetricsSnapshot = Field(alias="finalMetrics")
