# SPDX-License-Identifier: Apache-2.0
"""Phase 0 acceptance: the shared contracts import cleanly into the api service."""

from __future__ import annotations

from wardsim_contracts import CommandName


def test_api_exposes_command_catalog() -> None:
    commands = [c.value for c in CommandName]
    assert "assign_alternate_rep" in commands
    assert "reschedule_appointment" in commands
