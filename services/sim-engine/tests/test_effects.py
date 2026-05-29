# SPDX-License-Identifier: Apache-2.0
"""Tests for the effect-verb engine."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from wardsim_contracts.scenario import EffectSpec, EffectVerb
from wardsim_sim.effects import (
    DryRunFHIRBackend,
    EffectContext,
    apply_effect,
    apply_effects,
    resolve_ref,
)


@pytest.fixture()
def backend() -> DryRunFHIRBackend:
    return DryRunFHIRBackend()


@pytest.fixture()
def context() -> EffectContext:
    return EffectContext(
        label_refs={
            "patient": "Patient/1",
            "appointment": "Appointment/2",
            "device": "Device/3",
        },
        params={"rep_delay_hours": 14},
        run_id="run-test",
        sim_time=datetime(2026, 6, 14, 17, 30, tzinfo=UTC),
    )


class TestResolveRef:
    def test_label_ref(self) -> None:
        refs = {"patient": "Patient/1"}
        assert resolve_ref("@patient", refs) == "Patient/1"

    def test_direct_ref(self) -> None:
        assert resolve_ref("Patient/1", {}) == "Patient/1"

    def test_unknown_label_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown label"):
            resolve_ref("@bogus", {})


class TestCreateResource:
    def test_creates(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.CREATE_RESOURCE,
            params={"resourceType": "Observation", "status": "final"},
        )
        result = apply_effect(backend, effect, context)
        assert result.verb == "create_resource"
        assert len(backend.operations) == 1
        assert backend.operations[0].method == "CREATE"
        assert backend.operations[0].resource_type == "Observation"


class TestUpdateResource:
    def test_updates(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.UPDATE_RESOURCE,
            params={"ref": "@patient", "active": False},
        )
        result = apply_effect(backend, effect, context)
        assert result.verb == "update_resource"
        assert len(backend.operations) == 1
        op = backend.operations[0]
        assert op.method == "UPDATE"
        assert op.resource_type == "Patient"
        assert op.resource_id == "1"


class TestSetAppointmentStatus:
    def test_sets_status(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.SET_APPOINTMENT_STATUS,
            params={"ref": "@appointment", "status": "cancelled"},
        )
        result = apply_effect(backend, effect, context)
        assert result.verb == "set_appointment_status"
        op = backend.operations[0]
        assert op.method == "UPDATE"
        assert op.data["status"] == "cancelled"


class TestEmitCommunication:
    def test_creates_communication(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.EMIT_COMMUNICATION,
            params={
                "message": "Vendor rep delayed",
                "subject": "@appointment",
            },
        )
        result = apply_effect(backend, effect, context)
        assert result.verb == "emit_communication"
        op = backend.operations[0]
        assert op.method == "CREATE"
        assert op.resource_type == "Communication"


class TestRaiseFlag:
    def test_creates_flag(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.RAISE_FLAG,
            params={
                "subject": "@appointment",
                "code": "instruments-unavailable",
                "text": "TKA at risk",
            },
        )
        result = apply_effect(backend, effect, context)
        assert result.verb == "raise_flag"
        op = backend.operations[0]
        assert op.method == "CREATE"
        assert op.resource_type == "Flag"
        assert op.data["status"] == "active"


class TestClearFlag:
    def test_clears(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.CLEAR_FLAG,
            params={"ref": "Flag/99"},
        )
        apply_effect(backend, effect, context)
        op = backend.operations[0]
        assert op.method == "UPDATE"
        assert op.data["status"] == "inactive"


class TestOpenTask:
    def test_creates_task(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.OPEN_TASK,
            params={
                "description": "Resolve instrument availability",
                "for": "@appointment",
            },
        )
        apply_effect(backend, effect, context)
        op = backend.operations[0]
        assert op.method == "CREATE"
        assert op.resource_type == "Task"
        assert op.data["status"] == "requested"


class TestCloseTask:
    def test_closes(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.CLOSE_TASK,
            params={"ref": "Task/55"},
        )
        apply_effect(backend, effect, context)
        op = backend.operations[0]
        assert op.method == "UPDATE"
        assert op.data["status"] == "completed"


class TestDeviceToggle:
    def test_unavailable(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.MARK_DEVICE_UNAVAILABLE,
            params={"ref": "@device"},
        )
        apply_effect(backend, effect, context)
        op = backend.operations[0]
        assert op.method == "UPDATE"
        assert op.resource_type == "Device"
        assert op.data["status"] == "inactive"

    def test_available(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.MARK_DEVICE_AVAILABLE,
            params={"ref": "@device"},
        )
        apply_effect(backend, effect, context)
        op = backend.operations[0]
        assert op.data["status"] == "active"


class TestTransitionRunState:
    def test_returns_signal(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effect = EffectSpec(
            verb=EffectVerb.TRANSITION_RUN_STATE,
            params={"target": "completed"},
        )
        result = apply_effect(backend, effect, context)
        assert result.result["signal"] == "transition_run_state"
        assert result.result["target"] == "completed"
        assert len(backend.operations) == 0


class TestApplyEffects:
    def test_multiple(
        self, backend: DryRunFHIRBackend, context: EffectContext
    ) -> None:
        effects = [
            EffectSpec(
                verb=EffectVerb.EMIT_COMMUNICATION,
                params={"message": "test"},
            ),
            EffectSpec(
                verb=EffectVerb.RAISE_FLAG,
                params={"subject": "@patient", "code": "alert"},
            ),
            EffectSpec(
                verb=EffectVerb.MARK_DEVICE_UNAVAILABLE,
                params={"ref": "@device"},
            ),
        ]
        results = apply_effects(backend, effects, context)
        assert len(results) == 3
        assert len(backend.operations) == 3
