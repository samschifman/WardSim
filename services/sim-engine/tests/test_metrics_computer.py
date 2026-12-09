# SPDX-License-Identifier: Apache-2.0
"""Tests for MetricsComputer — OR scoreboard state machine and KPI scoring."""

from __future__ import annotations

from datetime import UTC, datetime

from wardsim_contracts.metrics import CaseOutcome, CaseStatus
from wardsim_contracts.scenario import EffectVerb
from wardsim_sim.metrics_computer import (
    MetricsComputer,
    _compute_case_score,
)


class TestInitialState:
    def test_starts_on_track(self) -> None:
        mc = MetricsComputer()
        snap = mc.snapshot
        assert snap.case_status == CaseStatus.ON_TRACK
        assert snap.cancellations == 0
        assert snap.first_case_on_time is None

    def test_initial_snapshot_has_empty_outcomes(self) -> None:
        mc = MetricsComputer()
        snap = mc.snapshot
        assert snap.case_outcomes == []
        assert snap.or_utilization == []
        assert snap.run_score is None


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
        changed = mc.on_effect(EffectVerb.SET_APPOINTMENT_STATUS, {"status": "cancelled"})
        assert changed
        snap = mc.snapshot
        assert snap.case_status == CaseStatus.CANCELLED
        assert snap.cancellations == 1
        assert snap.first_case_on_time is False

    def test_cancel_from_on_track(self) -> None:
        mc = MetricsComputer()
        changed = mc.on_effect(EffectVerb.SET_APPOINTMENT_STATUS, {"status": "cancelled"})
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
        changed = mc.on_effect(EffectVerb.SET_APPOINTMENT_STATUS, {"status": "booked"})
        assert not changed
        assert mc.snapshot.case_status == CaseStatus.AT_RISK

    def test_unrelated_verb_is_noop(self) -> None:
        mc = MetricsComputer()
        changed = mc.on_effect(EffectVerb.EMIT_COMMUNICATION, {})
        assert not changed


class TestCaseScoring:
    def test_saved_scores_1(self) -> None:
        assert _compute_case_score(CaseOutcome.SAVED, None) == 1.0

    def test_cancelled_scores_0(self) -> None:
        assert _compute_case_score(CaseOutcome.CANCELLED, None) == 0.0

    def test_rescheduled_same_day(self) -> None:
        score = _compute_case_score(CaseOutcome.RESCHEDULED, 240.0)
        assert 0.97 < score < 0.98

    def test_rescheduled_next_day(self) -> None:
        score = _compute_case_score(CaseOutcome.RESCHEDULED, 1440.0)
        assert 0.85 < score < 0.87

    def test_rescheduled_3_days(self) -> None:
        score = _compute_case_score(CaseOutcome.RESCHEDULED, 4320.0)
        assert 0.56 < score < 0.58

    def test_rescheduled_7_days_hits_floor(self) -> None:
        score = _compute_case_score(CaseOutcome.RESCHEDULED, 10_080.0)
        assert score == 0.1

    def test_rescheduled_beyond_7_days_stays_at_floor(self) -> None:
        score = _compute_case_score(CaseOutcome.RESCHEDULED, 20_000.0)
        assert score == 0.1

    def test_rescheduled_no_delay_uses_floor(self) -> None:
        score = _compute_case_score(CaseOutcome.RESCHEDULED, None)
        assert score == 0.1


class TestDisruptionTracking:
    """Test the per-case disruption tracking with a mock backend."""

    def _make_mc_with_case(self) -> MetricsComputer:
        mc = MetricsComputer()
        mc._cases["Appointment/100"] = mc._cases.get("Appointment/100", None)  # type: ignore[assignment]
        from wardsim_sim.metrics_computer import _CaseTracker

        mc._cases["Appointment/100"] = _CaseTracker(
            appointment_ref="Appointment/100",
            patient_ref="Patient/1",
            patient_name="Test Patient",
            original_start=datetime(2026, 6, 10, 11, 30, tzinfo=UTC),
        )
        mc._patient_to_appt["Patient/1"] = "Appointment/100"
        return mc

    def test_raise_flag_marks_disrupted(self) -> None:
        mc = self._make_mc_with_case()
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        case = mc._cases["Appointment/100"]
        assert case.is_disrupted

    def test_cancel_disrupted_case(self) -> None:
        mc = self._make_mc_with_case()
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"ref": "Appointment/100", "status": "cancelled"},
        )
        snap = mc.snapshot
        assert len(snap.case_outcomes) == 1
        assert snap.case_outcomes[0].outcome == CaseOutcome.CANCELLED
        assert snap.case_outcomes[0].score == 0.0
        assert snap.run_score == 0.0

    def test_save_disrupted_case(self) -> None:
        mc = self._make_mc_with_case()
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc.on_command_result("assign_staff", {"status": "applied"})
        snap = mc.snapshot
        assert len(snap.case_outcomes) == 1
        assert snap.case_outcomes[0].outcome == CaseOutcome.SAVED
        assert snap.case_outcomes[0].score == 1.0
        assert snap.run_score == 1.0

    def test_reschedule_disrupted_case(self) -> None:
        mc = self._make_mc_with_case()
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"ref": "Appointment/100", "status": "cancelled"},
        )
        mc.on_command_result(
            "reschedule_appointment",
            {
                "status": "applied",
                "cancelled_appointment": "100",
                "new_start": "2026-06-11T11:30:00+00:00",
                "new_appointment_id": "200",
                "new_encounter_id": "300",
            },
        )
        snap = mc.snapshot
        assert len(snap.case_outcomes) == 1
        assert snap.case_outcomes[0].outcome == CaseOutcome.RESCHEDULED
        assert snap.case_outcomes[0].delay_minutes is not None
        assert snap.case_outcomes[0].delay_minutes == 1440.0
        assert 0.85 < snap.case_outcomes[0].score < 0.87

    def test_sooner_reschedule_scores_higher(self) -> None:
        mc1 = self._make_mc_with_case()
        mc1.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc1.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"ref": "Appointment/100", "status": "cancelled"},
        )
        mc1.on_command_result(
            "reschedule_appointment",
            {
                "status": "applied",
                "cancelled_appointment": "100",
                "new_start": "2026-06-10T15:30:00+00:00",
                "new_appointment_id": "200",
                "new_encounter_id": "300",
            },
        )

        mc2 = self._make_mc_with_case()
        mc2.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc2.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS,
            {"ref": "Appointment/100", "status": "cancelled"},
        )
        mc2.on_command_result(
            "reschedule_appointment",
            {
                "status": "applied",
                "cancelled_appointment": "100",
                "new_start": "2026-06-15T11:30:00+00:00",
                "new_appointment_id": "200",
                "new_encounter_id": "300",
            },
        )

        assert mc1.snapshot.run_score is not None
        assert mc2.snapshot.run_score is not None
        assert mc1.snapshot.run_score > mc2.snapshot.run_score

    def test_no_disrupted_cases_no_score(self) -> None:
        mc = self._make_mc_with_case()
        snap = mc.snapshot
        assert snap.run_score is None


class TestORUtilization:
    def test_utilization_tracking(self) -> None:
        mc = MetricsComputer()
        mc._or_rooms["Location/1"] = mc._or_rooms.get("Location/1", None)  # type: ignore[assignment]
        from wardsim_sim.metrics_computer import _ORTracker

        mc._or_rooms["Location/1"] = _ORTracker(
            location_ref="Location/1",
            location_name="OR Suite 1",
            available_minutes=600.0,
        )
        mc._encounter_to_or["Encounter/10"] = "Location/1"

        t1 = datetime(2026, 6, 10, 7, 30, tzinfo=UTC)
        t2 = datetime(2026, 6, 10, 9, 30, tzinfo=UTC)

        mc.on_effect_with_time(
            EffectVerb.UPDATE_RESOURCE,
            {"ref": "Encounter/10", "status": "in-progress"},
            t1,
        )
        mc.on_effect_with_time(
            EffectVerb.UPDATE_RESOURCE,
            {"ref": "Encounter/10", "status": "finished"},
            t2,
        )

        snap = mc.snapshot
        assert snap.utilization_pct is not None
        assert 19 < snap.utilization_pct < 21

    def test_turnover_tracking(self) -> None:
        mc = MetricsComputer()
        from wardsim_sim.metrics_computer import _ORTracker

        mc._or_rooms["Location/1"] = _ORTracker(
            location_ref="Location/1",
            location_name="OR Suite 1",
        )
        mc._encounter_to_or["Encounter/10"] = "Location/1"
        mc._encounter_to_or["Encounter/20"] = "Location/1"

        t1 = datetime(2026, 6, 10, 7, 30, tzinfo=UTC)
        t2 = datetime(2026, 6, 10, 9, 30, tzinfo=UTC)
        t3 = datetime(2026, 6, 10, 10, 0, tzinfo=UTC)
        t4 = datetime(2026, 6, 10, 12, 0, tzinfo=UTC)

        mc.on_effect_with_time(
            EffectVerb.UPDATE_RESOURCE,
            {"ref": "Encounter/10", "status": "in-progress"},
            t1,
        )
        mc.on_effect_with_time(
            EffectVerb.UPDATE_RESOURCE,
            {"ref": "Encounter/10", "status": "finished"},
            t2,
        )
        mc.on_effect_with_time(
            EffectVerb.UPDATE_RESOURCE,
            {"ref": "Encounter/20", "status": "in-progress"},
            t3,
        )
        mc.on_effect_with_time(
            EffectVerb.UPDATE_RESOURCE,
            {"ref": "Encounter/20", "status": "finished"},
            t4,
        )

        snap = mc.snapshot
        assert snap.turnover_min_avg is not None
        assert snap.turnover_min_avg == 30.0


class TestTargetedResolution:
    """A resolution command saves only the case named in its body."""

    def _make_mc_with_two_cases(self) -> MetricsComputer:
        from wardsim_sim.metrics_computer import _CaseTracker

        mc = MetricsComputer()
        for i in (1, 2):
            appt_ref = f"Appointment/{i}00"
            mc._cases[appt_ref] = _CaseTracker(
                appointment_ref=appt_ref,
                patient_ref=f"Patient/{i}",
                patient_name=f"Patient {i}",
                original_start=datetime(2026, 6, 10, 11, 30, tzinfo=UTC),
            )
            mc._patient_to_appt[f"Patient/{i}"] = appt_ref
        return mc

    def test_only_named_case_is_saved(self) -> None:
        mc = self._make_mc_with_two_cases()
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/2"})

        mc.on_command_result("assign_staff", {"status": "applied"}, {"appointmentId": "100"})

        assert mc._cases["Appointment/100"].outcome == CaseOutcome.SAVED
        assert mc._cases["Appointment/200"].outcome is None

    def test_no_body_falls_back_to_all_pending(self) -> None:
        mc = self._make_mc_with_two_cases()
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/2"})

        mc.on_command_result("assign_staff", {"status": "applied"})

        assert mc._cases["Appointment/100"].outcome == CaseOutcome.SAVED
        assert mc._cases["Appointment/200"].outcome == CaseOutcome.SAVED

    def test_reschedule_maps_new_encounter_to_target_or(self) -> None:
        from wardsim_sim.metrics_computer import _ORTracker

        mc = self._make_mc_with_two_cases()
        mc._or_rooms["Location/5"] = _ORTracker(
            location_ref="Location/5", location_name="OR Suite 5"
        )
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        mc.on_command_result(
            "reschedule_appointment",
            {
                "status": "applied",
                "cancelled_appointment": "100",
                "new_start": "2026-06-11T11:30:00+00:00",
                "new_appointment_id": "900",
                "new_encounter_id": "901",
                "location_id": "5",
            },
        )

        assert mc._encounter_to_or["Encounter/901"] == "Location/5"


class TestRescheduleNotCountedAsCancellation:
    """The cancel half of a reschedule must not register as a cancellation."""

    def _make_disrupted_mc(self) -> MetricsComputer:
        from wardsim_sim.metrics_computer import _CaseTracker

        mc = MetricsComputer()
        mc._cases["Appointment/100"] = _CaseTracker(
            appointment_ref="Appointment/100",
            patient_ref="Patient/1",
            patient_name="Patricia Adams",
            original_start=datetime(2026, 6, 10, 11, 30, tzinfo=UTC),
        )
        mc._patient_to_appt["Patient/1"] = "Appointment/100"
        mc.on_effect(EffectVerb.RAISE_FLAG, {"subject": "Patient/1"})
        return mc

    def test_reschedule_cancel_does_not_bump_cancellations(self) -> None:
        mc = self._make_disrupted_mc()
        changed = mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS,
            {
                "ref": "Appointment/100",
                "status": "cancelled",
                "reason": "rescheduled",
            },
        )

        assert changed is False
        assert mc.snapshot.cancellations == 0
        assert mc.snapshot.case_status == CaseStatus.AT_RISK
        assert mc._cases["Appointment/100"].outcome is None

    def test_full_reschedule_flow_scores_rescheduled(self) -> None:
        mc = self._make_disrupted_mc()
        mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS,
            {
                "ref": "Appointment/100",
                "status": "cancelled",
                "reason": "rescheduled",
            },
        )
        mc.on_command_result(
            "reschedule_appointment",
            {
                "status": "applied",
                "cancelled_appointment": "100",
                "new_start": "2026-06-11T11:30:00+00:00",
                "new_appointment_id": "200",
                "new_encounter_id": "300",
            },
        )

        snap = mc.snapshot
        assert snap.cancellations == 0
        assert len(snap.case_outcomes) == 1
        assert snap.case_outcomes[0].outcome == CaseOutcome.RESCHEDULED

    def test_plain_cancel_still_counts(self) -> None:
        mc = self._make_disrupted_mc()
        mc.on_effect(
            EffectVerb.SET_APPOINTMENT_STATUS,
            {
                "ref": "Appointment/100",
                "status": "cancelled",
            },
        )

        assert mc.snapshot.cancellations == 1
        assert mc.snapshot.case_status == CaseStatus.CANCELLED
        assert mc._cases["Appointment/100"].outcome == CaseOutcome.CANCELLED
