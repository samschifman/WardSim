# SPDX-License-Identifier: Apache-2.0
"""Tests for MetricsComputer — OR scoreboard state machine."""

from __future__ import annotations

from wardsim_contracts.metrics import CaseStatus
from wardsim_contracts.scenario import EffectVerb
from wardsim_sim.metrics_computer import MetricsComputer


class TestInitialState:
    def test_starts_on_track(self) -> None:
        mc = MetricsComputer()
        snap = mc.snapshot
        assert snap.case_status == CaseStatus.ON_TRACK
        assert snap.cancellations == 0
        assert snap.first_case_on_time is None


class TestTransitions:
    def test_raise_flag_moves_to_at_risk(self) -> None:
        mc = MetricsComputer()
        changed = mc.on_effect(EffectVerb.RAISE_FLAG, {})
        assert changed
        assert mc.snapshot.case_status == CaseStatus.AT_RISK

    def test_clear_flag_moves_to_saved(self) -> None:
        mc = MetricsComputer()
        mc.on_effect(EffectVerb.RAISE_FLAG, {})
        changed = mc.on_effect(EffectVerb.CLEAR_FLAG, {})
        assert changed
        snap = mc.snapshot
        assert snap.case_status == CaseStatus.SAVED
        assert snap.first_case_on_time is True
        assert snap.cancellations == 0

    def test_cancel_from_at_risk(self) -> None:
        mc = MetricsComputer()
        mc.on_effect(EffectVerb.RAISE_FLAG, {})
        changed = mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS, {"status": "cancelled"}
        )
        assert changed
        snap = mc.snapshot
        assert snap.case_status == CaseStatus.CANCELLED
        assert snap.cancellations == 1
        assert snap.first_case_on_time is False

    def test_cancel_from_on_track(self) -> None:
        mc = MetricsComputer()
        changed = mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS, {"status": "cancelled"}
        )
        assert changed
        assert mc.snapshot.case_status == CaseStatus.CANCELLED

    def test_clear_flag_without_raise_is_noop(self) -> None:
        mc = MetricsComputer()
        changed = mc.on_effect(EffectVerb.CLEAR_FLAG, {})
        assert not changed
        assert mc.snapshot.case_status == CaseStatus.ON_TRACK

    def test_second_raise_flag_is_noop(self) -> None:
        mc = MetricsComputer()
        mc.on_effect(EffectVerb.RAISE_FLAG, {})
        changed = mc.on_effect(EffectVerb.RAISE_FLAG, {})
        assert not changed

    def test_non_cancel_status_is_noop(self) -> None:
        mc = MetricsComputer()
        mc.on_effect(EffectVerb.RAISE_FLAG, {})
        changed = mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS, {"status": "booked"}
        )
        assert not changed
        assert mc.snapshot.case_status == CaseStatus.AT_RISK

    def test_unrelated_verb_is_noop(self) -> None:
        mc = MetricsComputer()
        changed = mc.on_effect(EffectVerb.EMIT_COMMUNICATION, {})
        assert not changed
