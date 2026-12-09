# SPDX-License-Identifier: Apache-2.0
"""Tests for the scenario-pack contract models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from wardsim_contracts.scenario import (
    BranchSpec,
    EffectSpec,
    EffectVerb,
    ParameterType,
    ScenarioManifest,
    ScenarioParameter,
    SeedConfig,
    TimelineEntry,
)


def _minimal_manifest(**overrides: object) -> dict:
    base: dict = {
        "id": "test_scenario",
        "name": "Test Scenario",
        "description": "A test.",
        "seed": {"loader": "test.seed:build"},
        "anchor": "surgery_time",
        "parameters": [
            {"key": "surgery_time", "type": "datetime", "default": "2026-06-15T07:30:00Z"},
        ],
        "timeline": [],
        "branches": [],
    }
    base.update(overrides)
    return base


class TestScenarioManifest:
    def test_parse_minimal(self) -> None:
        m = ScenarioManifest.model_validate(_minimal_manifest())
        assert m.id == "test_scenario"
        assert m.seed.loader == "test.seed:build"
        assert m.anchor == "surgery_time"

    def test_full_manifest_parses(self) -> None:
        data = _minimal_manifest(
            parameters=[
                {"key": "rep_delay_hours", "type": "int", "default": 14, "min": 1, "max": 48},
                {"key": "surgery_time", "type": "datetime", "default": "2026-06-15T07:30:00Z"},
            ],
            timeline=[
                {
                    "at": "T-7d",
                    "event": "pre_op_done",
                    "effects": [
                        {"verb": "create_resource", "params": {"resourceType": "Observation"}},
                    ],
                },
                {"at": "T-{rep_delay_hours}h", "event": "vendor_rep_delayed", "effects": []},
                {"at": "T-0", "event": "surgery_start"},
            ],
            branches=[
                {
                    "onCommand": "assign_alternate_rep",
                    "effects": [{"verb": "clear_flag", "params": {}}],
                },
                {"onCommand": "cancel_appointment", "handler": "test.handlers:handle_cancel"},
            ],
        )
        m = ScenarioManifest.model_validate(data)
        assert len(m.parameters) == 2
        assert len(m.timeline) == 3
        assert len(m.branches) == 2

    def test_missing_id_raises(self) -> None:
        data = _minimal_manifest()
        del data["id"]
        with pytest.raises(ValidationError):
            ScenarioManifest.model_validate(data)

    def test_missing_seed_raises(self) -> None:
        data = _minimal_manifest()
        del data["seed"]
        with pytest.raises(ValidationError):
            ScenarioManifest.model_validate(data)

    def test_missing_anchor_raises(self) -> None:
        data = _minimal_manifest()
        del data["anchor"]
        with pytest.raises(ValidationError):
            ScenarioManifest.model_validate(data)

    def test_extra_fields_rejected(self) -> None:
        data = _minimal_manifest(bogus="value")
        with pytest.raises(ValidationError):
            ScenarioManifest.model_validate(data)

    def test_timeline_loader_defaults_none(self) -> None:
        m = ScenarioManifest.model_validate(_minimal_manifest())
        assert m.timeline_loader is None

    def test_timeline_loader_parses(self) -> None:
        m = ScenarioManifest.model_validate(_minimal_manifest(timelineLoader="pack.mod:func"))
        assert m.timeline_loader == "pack.mod:func"

    def test_timeline_loader_python_field_name(self) -> None:
        m = ScenarioManifest.model_validate(_minimal_manifest(timeline_loader="pack.mod:func"))
        assert m.timeline_loader == "pack.mod:func"


class TestEffectVerb:
    def test_known_verbs(self) -> None:
        assert EffectVerb("create_resource") is EffectVerb.CREATE_RESOURCE
        assert EffectVerb("emit_communication") is EffectVerb.EMIT_COMMUNICATION
        assert EffectVerb("transition_run_state") is EffectVerb.TRANSITION_RUN_STATE

    def test_unknown_verb_raises(self) -> None:
        with pytest.raises(ValueError):
            EffectVerb("nonexistent_verb")


class TestEffectSpec:
    def test_parse(self) -> None:
        e = EffectSpec.model_validate({"verb": "raise_flag", "params": {"subject": "@patient"}})
        assert e.verb is EffectVerb.RAISE_FLAG
        assert e.params["subject"] == "@patient"

    def test_unknown_verb_rejected(self) -> None:
        with pytest.raises(ValidationError):
            EffectSpec.model_validate({"verb": "bogus", "params": {}})

    def test_default_params(self) -> None:
        e = EffectSpec.model_validate({"verb": "clear_flag"})
        assert e.params == {}


class TestTimelineEntry:
    def test_parse_fixed_offset(self) -> None:
        t = TimelineEntry.model_validate({"at": "T-7d", "event": "pre_op"})
        assert t.at == "T-7d"
        assert t.event == "pre_op"
        assert t.effects == []
        assert t.condition is None

    def test_parse_parameterized_offset(self) -> None:
        t = TimelineEntry.model_validate({"at": "T-{rep_delay_hours}h", "event": "delayed"})
        assert "{rep_delay_hours}" in t.at

    def test_with_effects(self) -> None:
        t = TimelineEntry.model_validate(
            {
                "at": "T-1d",
                "event": "incident",
                "effects": [
                    {"verb": "emit_communication", "params": {"message": "delayed"}},
                    {"verb": "raise_flag", "params": {"subject": "@appointment"}},
                ],
            }
        )
        assert len(t.effects) == 2

    def test_with_condition(self) -> None:
        t = TimelineEntry.model_validate(
            {
                "at": "T-0",
                "event": "surgery_start",
                "condition": "not resolved",
            }
        )
        assert t.condition == "not resolved"


class TestBranchSpec:
    def test_parse_with_effects(self) -> None:
        b = BranchSpec.model_validate(
            {
                "onCommand": "cancel_appointment",
                "effects": [{"verb": "set_appointment_status", "params": {"status": "cancelled"}}],
            }
        )
        assert b.on_command == "cancel_appointment"
        assert len(b.effects) == 1

    def test_parse_with_handler(self) -> None:
        b = BranchSpec.model_validate(
            {
                "onCommand": "assign_alternate_rep",
                "handler": "knee.handlers:handle_assign",
            }
        )
        assert b.handler == "knee.handlers:handle_assign"

    def test_parse_with_python_field_name(self) -> None:
        b = BranchSpec.model_validate(
            {
                "on_command": "cancel_appointment",
            }
        )
        assert b.on_command == "cancel_appointment"


class TestScenarioParameter:
    def test_parse_int_param(self) -> None:
        p = ScenarioParameter.model_validate(
            {
                "key": "delay",
                "type": "int",
                "default": 14,
                "min": 1,
                "max": 48,
            }
        )
        assert p.type is ParameterType.INT
        assert p.default == 14

    def test_parse_datetime_param(self) -> None:
        p = ScenarioParameter.model_validate(
            {
                "key": "surgery_time",
                "type": "datetime",
                "default": "2026-06-15T07:30:00Z",
            }
        )
        assert p.type is ParameterType.DATETIME

    def test_unknown_type_raises(self) -> None:
        with pytest.raises(ValidationError):
            ScenarioParameter.model_validate({"key": "x", "type": "bogus", "default": 1})


class TestSeedConfig:
    def test_parse(self) -> None:
        s = SeedConfig.model_validate({"loader": "mod:func"})
        assert s.loader == "mod:func"

    def test_missing_loader_raises(self) -> None:
        with pytest.raises(ValidationError):
            SeedConfig.model_validate({})
