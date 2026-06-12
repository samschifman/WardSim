# SPDX-License-Identifier: Apache-2.0
"""Tests for the command catalog and bodies (ARCHITECTURE §8/§17)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from wardsim_contracts import (
    COMMAND_BODY_MODELS,
    AssignAlternateRepBody,
    CommandAccepted,
    CommandName,
    CommandStatus,
    parse_command_body,
)


def test_catalog_has_a_body_model_for_every_command() -> None:
    assert set(COMMAND_BODY_MODELS) == set(CommandName)


def test_assign_alternate_rep_example_parses() -> None:
    # The exact request body from ARCHITECTURE §17.
    body = parse_command_body(
        CommandName.ASSIGN_ALTERNATE_REP,
        {"appointmentId": "Appointment/123", "organizationId": "Organization/ortho-supply-2"},
    )
    assert isinstance(body, AssignAlternateRepBody)
    assert body.organization_id == "Organization/ortho-supply-2"


def test_assign_alternate_rep_accepts_appointment_only() -> None:
    # Both targets are optional — the handler resolves the disruption from
    # the appointment alone (matches the MCP tool contract).
    body = parse_command_body(
        CommandName.ASSIGN_ALTERNATE_REP, {"appointmentId": "Appointment/1"}
    )
    assert isinstance(body, AssignAlternateRepBody)
    assert body.practitioner_id is None
    assert body.organization_id is None


def test_unknown_field_rejected() -> None:
    with pytest.raises(ValidationError):
        parse_command_body(
            CommandName.CANCEL_APPOINTMENT,
            {"appointmentId": "Appointment/1", "reason": "x", "bogus": True},
        )


def test_reschedule_accepts_appointment_only() -> None:
    body = parse_command_body(
        CommandName.RESCHEDULE_APPOINTMENT, {"appointmentId": "Appointment/1"},
    )
    assert body.appointment_id == "Appointment/1"
    assert body.new_slot_id is None
    assert body.new_start is None


def test_command_accepted_response_shape() -> None:
    accepted = CommandAccepted(commandId="cmd_01HQ")
    assert accepted.status is CommandStatus.ACCEPTED
    dumped = accepted.model_dump(by_alias=True, mode="json")
    assert dumped == {"commandId": "cmd_01HQ", "status": "accepted"}
