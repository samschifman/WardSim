# SPDX-License-Identifier: Apache-2.0
"""Domain/lifecycle event contracts.

Event taxonomy and envelope per ARCHITECTURE.md §8 and §17. Events are published to NATS
(``wardsim.event.<type>``) and fanned out over SSE. JSON uses camelCase keys (aliases below).

`causedBy` records what triggered the event: a ``command`` (carries ``commandId``) or a scheduled
``timeline`` entry (carries the ``event`` name). It is optional on the envelope: domain and
command-result events always set it, while pure operator lifecycle ticks may omit it.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EventType(StrEnum):
    """All event types WardSim emits (ARCHITECTURE §8)."""

    # Lifecycle
    SIM_STARTED = "sim.started"
    SIM_PAUSED = "sim.paused"
    SIM_RESUMED = "sim.resumed"
    SIM_STEPPED = "sim.stepped"
    SIM_COMPLETED = "sim.completed"
    SIM_RESET = "sim.reset"
    # Clinical / operational
    APPOINTMENT_CREATED = "appointment.created"
    APPOINTMENT_UPDATED = "appointment.updated"
    APPOINTMENT_CANCELLED = "appointment.cancelled"
    # A reschedule's internal cancel-then-rebook: deliberately distinct from
    # APPOINTMENT_CANCELLED so consumers don't classify a resolution as a new
    # disruption. Payload carries both sides (original + newAppointment).
    APPOINTMENT_RESCHEDULED = "appointment.rescheduled"
    ENCOUNTER_UPDATED = "encounter.updated"
    STAFF_ASSIGNED = "staff.assigned"
    DEVICE_UNAVAILABLE = "device.unavailable"
    DEVICE_AVAILABLE = "device.available"
    SUPPLY_DELAYED = "supply.delayed"
    INSTRUMENTS_UNSTERILIZED = "instruments.unsterilized"
    COMMUNICATION_RECEIVED = "communication.received"
    TASK_CREATED = "task.created"
    TASK_CLOSED = "task.closed"
    FLAG_RAISED = "flag.raised"
    FLAG_CLEARED = "flag.cleared"
    # Metrics
    METRICS_UPDATED = "metrics.updated"
    # Command results
    COMMAND_ACCEPTED = "command.accepted"
    COMMAND_REJECTED = "command.rejected"
    COMMAND_APPLIED = "command.applied"
    # Errors
    ERROR_OCCURRED = "error.occurred"


class CausedByKind(StrEnum):
    """What kind of trigger produced an event (ARCHITECTURE §17)."""

    COMMAND = "command"
    TIMELINE = "timeline"


class CausedBy(BaseModel):
    """Provenance of an event: a command (``commandId``) or a timeline entry (``event``)."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    kind: CausedByKind
    command_id: str | None = Field(default=None, alias="commandId")
    event: str | None = None  # the timeline event name when kind == timeline

    @model_validator(mode="after")
    def _require_matching_field(self) -> CausedBy:
        if self.kind is CausedByKind.COMMAND and not self.command_id:
            raise ValueError("causedBy.kind == 'command' requires 'commandId'")
        if self.kind is CausedByKind.TIMELINE and not self.event:
            raise ValueError("causedBy.kind == 'timeline' requires 'event'")
        return self


class Event(BaseModel):
    """The event envelope every WardSim event conforms to (ARCHITECTURE §17).

    Example::

        {"id": "evt_01HQ...", "type": "flag.cleared",
         "simTime": "2026-06-01T18:00:00Z", "wallTime": "2026-05-29T14:32:10Z",
         "payload": {"flag": "Flag/77", "subject": "Appointment/123"},
         "causedBy": {"kind": "command", "commandId": "cmd_01HQ..."}}
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    id: str
    type: EventType
    sim_time: datetime = Field(alias="simTime")
    wall_time: datetime = Field(alias="wallTime")
    payload: dict[str, Any] = Field(default_factory=dict)
    caused_by: CausedBy | None = Field(default=None, alias="causedBy")
