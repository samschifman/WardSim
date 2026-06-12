# SPDX-License-Identifier: Apache-2.0
"""Agent command contracts (the initial scenario-#1 catalog).

Commands are named verbs with a validated JSON body (ARCHITECTURE.md §8/§17). Agents may only
take actions a real participant could take *within* the hospital — never clock/scenario/reset
control. New scenarios extend the catalog via their handlers; the *shape* (named verb + validated
JSON body) is constant. JSON uses camelCase keys (aliases below).
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CommandName(StrEnum):
    """The initial command catalog (ARCHITECTURE §8)."""

    RESCHEDULE_APPOINTMENT = "reschedule_appointment"
    ASSIGN_ALTERNATE_REP = "assign_alternate_rep"
    SWAP_PROCEDURE_INTO_SLOT = "swap_procedure_into_slot"
    ASSIGN_STAFF = "assign_staff"
    SEND_COMMUNICATION = "send_communication"
    CANCEL_APPOINTMENT = "cancel_appointment"


class CommandStatus(StrEnum):
    """Lifecycle of a submitted command."""

    ACCEPTED = "accepted"  # validated & queued (HTTP 202 response)
    REJECTED = "rejected"  # failed validation / illegal for current state
    APPLIED = "applied"  # effects committed to FHIR + events emitted


class RejectReason(StrEnum):
    """Well-known rejection reasons (free-form strings are also permitted)."""

    NOT_FOUND = "not_found"  # a referenced resource does not exist
    SLOT_BUSY = "slot_busy"  # target slot already occupied
    ILLEGAL_STATE = "illegal_state"  # command not valid for the current run state
    INVALID_BODY = "invalid_body"  # body failed schema validation


class _Body(BaseModel):
    """Base for command bodies: forbid unknown keys, accept field name or camelCase alias."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")


class RescheduleAppointmentBody(_Body):
    appointment_id: str = Field(alias="appointmentId")
    new_slot_id: str | None = Field(default=None, alias="newSlotId")
    new_start: str | None = Field(default=None, alias="newStart")
    new_end: str | None = Field(default=None, alias="newEnd")
    location_id: str | None = Field(default=None, alias="locationId")


class AssignAlternateRepBody(_Body):
    appointment_id: str = Field(alias="appointmentId")
    practitioner_id: str | None = Field(default=None, alias="practitionerId")
    organization_id: str | None = Field(default=None, alias="organizationId")

    @model_validator(mode="after")
    def _require_one_target(self) -> AssignAlternateRepBody:
        if not (self.practitioner_id or self.organization_id):
            raise ValueError("assign_alternate_rep requires practitionerId or organizationId")
        return self


class SwapProcedureIntoSlotBody(_Body):
    slot_id: str = Field(alias="slotId")
    appointment_id: str = Field(alias="appointmentId")


class AssignStaffBody(_Body):
    appointment_id: str = Field(alias="appointmentId")
    practitioner_role_id: str = Field(alias="practitionerRoleId")


class SendCommunicationBody(_Body):
    recipient_ref: str = Field(alias="recipientRef")
    payload: str


class CancelAppointmentBody(_Body):
    appointment_id: str = Field(alias="appointmentId")
    reason: str


#: Maps each command name to its body model. The single source of truth for command validation.
COMMAND_BODY_MODELS: dict[CommandName, type[_Body]] = {
    CommandName.RESCHEDULE_APPOINTMENT: RescheduleAppointmentBody,
    CommandName.ASSIGN_ALTERNATE_REP: AssignAlternateRepBody,
    CommandName.SWAP_PROCEDURE_INTO_SLOT: SwapProcedureIntoSlotBody,
    CommandName.ASSIGN_STAFF: AssignStaffBody,
    CommandName.SEND_COMMUNICATION: SendCommunicationBody,
    CommandName.CANCEL_APPOINTMENT: CancelAppointmentBody,
}


def parse_command_body(name: CommandName, data: dict[str, object]) -> _Body:
    """Validate ``data`` against the body model for ``name`` (raises ``ValidationError``)."""
    return COMMAND_BODY_MODELS[name].model_validate(data)


class CommandAccepted(BaseModel):
    """The synchronous response to ``POST /api/commands/{name}`` (HTTP 202)."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    command_id: str = Field(alias="commandId")
    status: CommandStatus = CommandStatus.ACCEPTED


class CommandRejectedPayload(BaseModel):
    """Payload of a ``command.rejected`` event."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    command_id: str = Field(alias="commandId")
    reason: str
