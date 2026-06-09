# SPDX-License-Identifier: Apache-2.0
"""WardSim shared contracts: the cross-service source of truth for run state, events,
commands, and metrics (ARCHITECTURE.md §7, §8, §17).

Import these models in every service rather than redefining shapes locally.
"""

from __future__ import annotations

from .commands import (
    COMMAND_BODY_MODELS,
    AssignAlternateRepBody,
    AssignStaffBody,
    CancelAppointmentBody,
    CommandAccepted,
    CommandName,
    CommandRejectedPayload,
    CommandStatus,
    RejectReason,
    RescheduleAppointmentBody,
    SendCommunicationBody,
    SwapProcedureIntoSlotBody,
    parse_command_body,
)
from .events import CausedBy, CausedByKind, Event, EventType
from .metrics import (
    CaseOutcome,
    CaseOutcomeRecord,
    CaseStatus,
    MetricsSnapshot,
    ORUtilizationRecord,
    RunScorecard,
)
from .run_state import (
    TERMINAL_STATES,
    VALID_TRANSITIONS,
    RunState,
    can_reset,
    can_transition,
)
from .scenario import (
    BranchSpec,
    EffectSpec,
    EffectVerb,
    ParameterType,
    ScenarioManifest,
    ScenarioParameter,
    SeedConfig,
    TimelineEntry,
)

__all__ = [
    # run state
    "RunState",
    "VALID_TRANSITIONS",
    "TERMINAL_STATES",
    "can_transition",
    "can_reset",
    # events
    "Event",
    "EventType",
    "CausedBy",
    "CausedByKind",
    # metrics
    "MetricsSnapshot",
    "CaseStatus",
    "CaseOutcome",
    "CaseOutcomeRecord",
    "ORUtilizationRecord",
    "RunScorecard",
    # commands
    "CommandName",
    "CommandStatus",
    "RejectReason",
    "CommandAccepted",
    "CommandRejectedPayload",
    "COMMAND_BODY_MODELS",
    "parse_command_body",
    "RescheduleAppointmentBody",
    "AssignAlternateRepBody",
    "SwapProcedureIntoSlotBody",
    "AssignStaffBody",
    "SendCommunicationBody",
    "CancelAppointmentBody",
    # scenario
    "ScenarioManifest",
    "ScenarioParameter",
    "ParameterType",
    "SeedConfig",
    "EffectVerb",
    "EffectSpec",
    "TimelineEntry",
    "BranchSpec",
]

__version__ = "0.4.3"
