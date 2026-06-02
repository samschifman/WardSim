# SPDX-License-Identifier: Apache-2.0
"""Scenario-pack contracts: manifest, timeline, effects, and branches.

Defines the ``scenario.yaml`` schema as pydantic v2 models (ARCHITECTURE §6).
These are the data-driven declarations that make a scenario pack valid and
playable without engine changes. JSON uses camelCase aliases.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ParameterType(StrEnum):
    """Allowed types for scenario parameters."""

    INT = "int"
    FLOAT = "float"
    STR = "str"
    DATETIME = "datetime"


class ScenarioParameter(BaseModel):
    """A tunable scenario parameter surfaced in the UI."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    key: str
    type: ParameterType
    default: Any
    min: float | int | None = None
    max: float | int | None = None
    description: str | None = None


class SeedConfig(BaseModel):
    """Seed-loading configuration — how to produce the initial FHIR bundle."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    loader: str = Field(
        description=(
            "Python callable dotted path, e.g."
            " 'knee_replacement.seed.baseline:build_baseline_bundle'"
        ),
    )


class EffectVerb(StrEnum):
    """The engine-recognized effect-verb catalog (ARCHITECTURE §6)."""

    CREATE_RESOURCE = "create_resource"
    UPDATE_RESOURCE = "update_resource"
    SET_APPOINTMENT_STATUS = "set_appointment_status"
    EMIT_COMMUNICATION = "emit_communication"
    RAISE_FLAG = "raise_flag"
    CLEAR_FLAG = "clear_flag"
    OPEN_TASK = "open_task"
    CLOSE_TASK = "close_task"
    MARK_DEVICE_UNAVAILABLE = "mark_device_unavailable"
    MARK_DEVICE_AVAILABLE = "mark_device_available"
    CANCEL_SLOT = "cancel_slot"
    TRANSITION_RUN_STATE = "transition_run_state"


class EffectSpec(BaseModel):
    """A single effect: a verb plus its parameters."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    verb: EffectVerb
    params: dict[str, Any] = Field(default_factory=dict)


class TimelineEntry(BaseModel):
    """A scheduled event on the scenario timeline."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    at: str = Field(description="Offset like 'T-7d', 'T-{param}h', 'T-0'")
    event: str = Field(description="Event name for this timeline entry")
    effects: list[EffectSpec] = Field(default_factory=list)
    condition: str | None = Field(
        default=None, description="Optional guard expression"
    )


class BranchSpec(BaseModel):
    """Maps a command to its effects (declarative) or a handler (code)."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    on_command: str = Field(alias="onCommand")
    effects: list[EffectSpec] = Field(default_factory=list)
    handler: str | None = Field(
        default=None,
        description="Python callable dotted path for complex logic",
    )


class ScenarioManifest(BaseModel):
    """Top-level scenario.yaml schema (ARCHITECTURE §6)."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    id: str
    name: str
    description: str = ""
    parameters: list[ScenarioParameter] = Field(default_factory=list)
    seed: SeedConfig
    anchor: str = Field(description="Parameter key that defines T-0")
    timeline: list[TimelineEntry] = Field(default_factory=list)
    timeline_loader: str | None = Field(
        default=None,
        alias="timelineLoader",
        description=(
            "Python callable dotted path returning list[TimelineEntry], e.g."
            " 'perioperative.seed.timeline_gen:generate_timeline'"
        ),
    )
    branches: list[BranchSpec] = Field(default_factory=list)
