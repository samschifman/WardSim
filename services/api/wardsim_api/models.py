# SPDX-License-Identifier: Apache-2.0
"""API request/response models — thin wrappers for REST-specific shapes.

Domain models (MetricsSnapshot, CommandAccepted, Event, etc.) are reused
directly from wardsim_contracts.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScenarioSelectRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    scenario: str
    overrides: dict[str, Any] | None = None
    factor: float | None = None
    rng_seed: int | None = Field(default=None, alias="rngSeed")


class SetFactorRequest(BaseModel):
    factor: float


class SimStateResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    state: str
    run_id: str | None = Field(default=None, alias="runId")


class ClockResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    sim_time: str = Field(alias="simTime")
    factor: float
    running: bool


class ScenariosResponse(BaseModel):
    scenarios: list[str]


class EventsResponse(BaseModel):
    events: list[dict[str, Any]]


class NatsReply(BaseModel):
    """Generic reply envelope from NATS request/reply."""

    model_config = ConfigDict(populate_by_name=True)

    status: str
    reason: str | None = None
    run_id: str | None = Field(default=None, alias="runId")
    advanced: bool | None = None


class WorkStartRequest(BaseModel):
    """Report that a piece of agent work has started (the control face, ARCHITECTURE §10.3)."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    ttl_seconds: float | None = Field(default=None, alias="ttlSeconds", gt=0)


class WorkFinishRequest(BaseModel):
    id: str


class TimerRequest(BaseModel):
    """Ask for an event on ``topic`` when simulated time reaches ``at``.

    ``at`` is either simulated seconds since the start of the run or an ISO 8601 date-time.
    """

    at: float | str
    topic: str = Field(min_length=1)


class RunCreateRequest(BaseModel):
    """Create a run. The full run manifest replaces this in a later phase."""

    model_config = ConfigDict(populate_by_name=True)

    length_seconds: float | None = Field(default=None, alias="lengthSeconds", gt=0)
    start: str | None = None
    clock: dict[str, Any] | None = None
    #: Leave out to have a seed drawn and recorded.
    seed: int | None = Field(default=None, ge=0)
    #: The name of a run manifest in the content directory. If given, it defines the run.
    manifest: str | None = None
