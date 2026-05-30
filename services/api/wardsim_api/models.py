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
