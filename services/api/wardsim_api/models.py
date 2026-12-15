# SPDX-License-Identifier: Apache-2.0
"""API request/response models — thin wrappers for REST-specific shapes.

Shapes the engine and the API must agree on come from wardsim_contracts.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


class EventsResponse(BaseModel):
    events: list[dict[str, Any]]


class NatsReply(BaseModel):
    """Generic reply envelope from NATS request/reply."""

    model_config = ConfigDict(populate_by_name=True)

    status: str
    reason: str | None = None
    run_id: str | None = Field(default=None, alias="runId")


class WorkStartRequest(BaseModel):
    """Report that a piece of agent work has started (the control face, ARCHITECTURE §10.3)."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    ttl_seconds: float | None = Field(default=None, alias="ttlSeconds", gt=0)
    #: The sequence of the event this work answers (part 4, H79): the event or timer that woke
    #: it, or the latest the agent had seen. Required of an attachment's agents; a lease that
    #: arrives after the clock has left that event's instant is written down as late.
    after: int | None = Field(default=None, ge=0)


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
    #: A number, or a string of digits as a browser sends it so it stays exact (U21).
    seed: int | None = Field(default=None, ge=0)

    @field_validator("seed", mode="before")
    @classmethod
    def _seed_from_digits(cls, value: Any) -> Any:
        return int(value) if isinstance(value, str) and value.strip().isdigit() else value

    #: A run set (``wardsim.run-set/1``) to make the run from, as ``wardsim run set`` makes one
    #: (part 4, H75). With it, ``seed`` is required; the answer comes at once and the run is
    #: made behind it: ``GET /api/sim/state`` says when (``made``).
    run_set: dict[str, Any] | None = Field(default=None, alias="runSet")
    #: With a run set: what is attached, by label (its issuer and keys, the digests of its
    #: declaration and options, what it follows). Nothing else about it reaches the simulator.
    attachments: list[dict[str, Any]] | None = None
    #: With a run set: the caller's id for this attempt. Asked again with the same id, the
    #: answer is the same run, and no other is made (part 4, plan §4.12).
    attempt: str | None = Field(default=None, max_length=128)
    #: The name of a run manifest in the content directory. If given, it defines the run.
    manifest: str | None = None
    #: A configuration under ``content/configurations/`` to run the manifest on (part 3, H64):
    #: packages that stand in for the ones the manifest names. Each may also be given alone.
    configuration: str | None = None
    hospital: str | None = None
    population: str | None = None
    behaviour: str | None = None
