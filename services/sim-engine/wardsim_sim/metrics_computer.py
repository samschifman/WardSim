# SPDX-License-Identifier: Apache-2.0
"""OR metrics scoreboard computation (DOMAIN §7, §7b).

Tracks ``CaseStatus`` transitions driven by effect verbs, computes OR
utilization / turnover / per-case scoring, and produces ``MetricsSnapshot``
values for ``metrics.updated`` events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from wardsim_contracts.metrics import (
    CaseOutcome,
    CaseOutcomeRecord,
    CaseStatus,
    MetricsSnapshot,
    ORUtilizationRecord,
)
from wardsim_contracts.scenario import EffectVerb

logger = logging.getLogger(__name__)

RESCHEDULE_MAX_DELAY_MIN = 10_080.0
RESCHEDULE_FLOOR_SCORE = 0.1
DEFAULT_AVAILABLE_MINUTES = 600.0


@dataclass
class _CaseTracker:
    """Tracks a single appointment through disruption → outcome."""

    appointment_ref: str
    patient_ref: str = ""
    patient_name: str = ""
    original_start: datetime | None = None
    outcome: CaseOutcome | None = None
    delay_minutes: float | None = None
    is_disrupted: bool = False


@dataclass
class _ORTracker:
    """Tracks utilization and turnover for a single OR room."""

    location_ref: str
    location_name: str = ""
    used_minutes: float = 0.0
    available_minutes: float = DEFAULT_AVAILABLE_MINUTES
    last_wheels_out: datetime | None = None
    turnover_intervals: list[float] = field(default_factory=list)
    current_case_start: datetime | None = None


class MetricsComputer:
    """OR scoreboard with per-case scoring and utilization tracking.

    State transitions (original)::

        ON_TRACK ──(raise_flag)──▶ AT_RISK
        AT_RISK  ──(clear_flag)──▶ SAVED
        AT_RISK  ──(set_appointment_status cancelled)──▶ CANCELLED

    Extended KPI tracking (DOMAIN §7b):
    - Per-disrupted-case outcome scoring (saved=1.0, rescheduled=decay, cancelled=0.0)
    - Per-OR utilization % and turnover time
    - Aggregate run score
    """

    def __init__(self) -> None:
        self._case_status = CaseStatus.ON_TRACK
        self._cancellations = 0
        self._first_case_on_time: bool | None = None

        self._cases: dict[str, _CaseTracker] = {}
        self._patient_to_appt: dict[str, str] = {}
        self._or_rooms: dict[str, _ORTracker] = {}
        self._encounter_to_or: dict[str, str] = {}
        self._encounter_start: dict[str, datetime] = {}

    def initialize(
        self,
        backend: Any,
    ) -> None:
        """Build initial appointment→patient and encounter→OR mappings from FHIR.

        Called once after scenario seed is loaded.
        """
        try:
            appointments = backend.search("Appointment", {"_count": "500"})
        except Exception:
            logger.warning("Could not read Appointments for metrics init")
            return

        for appt in appointments:
            appt_id = appt.get("id", "")
            appt_ref = f"Appointment/{appt_id}"
            patient_ref = ""
            patient_name = ""
            for p in appt.get("participant", []):
                ref = p.get("actor", {}).get("reference", "")
                disp = p.get("actor", {}).get("display", "")
                if ref.startswith("Patient/"):
                    patient_ref = ref
                    patient_name = disp

            start_str = appt.get("start", "")
            original_start = None
            if start_str:
                try:
                    original_start = datetime.fromisoformat(
                        str(start_str).replace("Z", "+00:00")
                    )
                except ValueError:
                    pass

            tracker = _CaseTracker(
                appointment_ref=appt_ref,
                patient_ref=patient_ref,
                patient_name=patient_name,
                original_start=original_start,
            )
            self._cases[appt_ref] = tracker
            if patient_ref:
                self._patient_to_appt[patient_ref] = appt_ref

        try:
            locations = backend.search("Location", {"_count": "100"})
        except Exception:
            logger.warning("Could not read Locations for metrics init")
            return

        for loc in locations:
            loc_types = loc.get("type", [])
            is_or = any(
                coding.get("code") == "OR"
                for t in loc_types
                for coding in t.get("coding", [])
            )
            if is_or:
                loc_ref = f"Location/{loc.get('id', '')}"
                self._or_rooms[loc_ref] = _ORTracker(
                    location_ref=loc_ref,
                    location_name=loc.get("name", loc_ref),
                )

        try:
            encounters = backend.search("Encounter", {"_count": "500"})
        except Exception:
            logger.warning("Could not read Encounters for metrics init")
            return

        for enc in encounters:
            enc_id = enc.get("id", "")
            enc_ref = f"Encounter/{enc_id}"
            enc_locations = enc.get("location", [])
            if enc_locations:
                loc_entry = enc_locations[0]
                loc_ref = loc_entry.get("location", {}).get("reference", "")
                if loc_ref in self._or_rooms:
                    self._encounter_to_or[enc_ref] = loc_ref

    @property
    def snapshot(self) -> MetricsSnapshot:
        case_outcomes = self._build_case_outcomes()
        or_util = self._build_or_utilization()
        run_score = self._compute_run_score(case_outcomes)

        avg_util = None
        if or_util:
            avg_util = sum(r.utilization_pct for r in or_util) / len(or_util)

        all_turnovers: list[float] = []
        for room in self._or_rooms.values():
            all_turnovers.extend(room.turnover_intervals)
        avg_turnover = None
        if all_turnovers:
            avg_turnover = sum(all_turnovers) / len(all_turnovers)

        return MetricsSnapshot(
            case_status=self._case_status,
            cancellations=self._cancellations,
            first_case_on_time=self._first_case_on_time,
            utilization_pct=round(avg_util, 1) if avg_util is not None else None,
            turnover_min_avg=(
                round(avg_turnover, 1) if avg_turnover is not None else None
            ),
            case_outcomes=case_outcomes,
            or_utilization=or_util,
            run_score=round(run_score, 3) if run_score is not None else None,
        )

    def on_effect(self, verb: str, params: dict[str, object]) -> bool:
        """Update metrics based on an effect verb. Returns True if metrics changed."""
        changed = False

        if verb == EffectVerb.RAISE_FLAG:
            if self._case_status == CaseStatus.ON_TRACK:
                self._case_status = CaseStatus.AT_RISK
                changed = True
            subject = str(params.get("subject", ""))
            if subject in self._patient_to_appt:
                appt_ref = self._patient_to_appt[subject]
                case = self._cases.get(appt_ref)
                if case and not case.is_disrupted:
                    case.is_disrupted = True
                    changed = True

        elif verb == EffectVerb.CLEAR_FLAG:
            if self._case_status == CaseStatus.AT_RISK:
                self._case_status = CaseStatus.SAVED
                self._first_case_on_time = True
                changed = True

        elif verb == EffectVerb.SET_APPOINTMENT_STATUS:
            status = params.get("status")
            # The cancel half of a reschedule is not a cancellation: the case
            # outcome (RESCHEDULED, delay-scored) is recorded by
            # on_command_result instead.
            if status == "cancelled" and params.get("reason") != "rescheduled":
                if self._case_status in (CaseStatus.AT_RISK, CaseStatus.ON_TRACK):
                    self._case_status = CaseStatus.CANCELLED
                    self._cancellations += 1
                    self._first_case_on_time = False
                    changed = True
                ref = str(params.get("ref", ""))
                case = self._cases.get(ref)
                if case and case.is_disrupted and case.outcome is None:
                    case.outcome = CaseOutcome.CANCELLED
                    case.delay_minutes = None
                    changed = True

        elif verb == EffectVerb.UPDATE_RESOURCE:
            ref = str(params.get("ref", ""))
            status = params.get("status")
            if ref.startswith("Encounter/") and status == "in-progress":
                changed |= self._on_encounter_started(ref)
            elif ref.startswith("Encounter/") and status == "finished":
                changed |= self._on_encounter_finished(ref)

        return changed

    def on_effect_with_time(
        self, verb: str, params: dict[str, object], sim_time: datetime
    ) -> bool:
        """Like on_effect but with sim clock time for utilization tracking."""
        if verb == EffectVerb.UPDATE_RESOURCE:
            ref = str(params.get("ref", ""))
            status = params.get("status")
            if ref.startswith("Encounter/") and status == "in-progress":
                self._encounter_start[ref] = sim_time
                or_ref = self._encounter_to_or.get(ref)
                if or_ref:
                    room = self._or_rooms.get(or_ref)
                    if room:
                        room.current_case_start = sim_time
                        if room.last_wheels_out is not None:
                            turnover = (
                                sim_time - room.last_wheels_out
                            ).total_seconds() / 60.0
                            if 0 < turnover < 180:
                                room.turnover_intervals.append(turnover)
                        return True
            elif ref.startswith("Encounter/") and status == "finished":
                start_time = self._encounter_start.get(ref)
                or_ref = self._encounter_to_or.get(ref)
                if or_ref and start_time:
                    room = self._or_rooms.get(or_ref)
                    if room:
                        used = (sim_time - start_time).total_seconds() / 60.0
                        room.used_minutes += used
                        room.last_wheels_out = sim_time
                        room.current_case_start = None
                        return True

        return self.on_effect(verb, params)

    def on_command_result(
        self,
        command_name: str,
        result: dict[str, Any],
        body: dict[str, Any] | None = None,
    ) -> bool:
        """Process a successful command handler result. Returns True if metrics changed."""
        if result.get("status") != "applied":
            return False

        if command_name == "reschedule_appointment":
            return self._on_reschedule(result)

        if command_name in ("assign_staff", "assign_alternate_rep"):
            return self._on_disruption_resolved(body or {})

        return False

    def _on_reschedule(self, result: dict[str, Any]) -> bool:
        cancelled_ref = result.get("cancelled_appointment", "")
        if cancelled_ref and not cancelled_ref.startswith("Appointment/"):
            cancelled_ref = f"Appointment/{cancelled_ref}"

        case = self._cases.get(cancelled_ref)
        if not case or not case.is_disrupted:
            return False

        new_start_str = result.get("new_start", "")
        if not new_start_str:
            return False

        try:
            new_start = datetime.fromisoformat(
                str(new_start_str).replace("Z", "+00:00")
            )
        except ValueError:
            return False

        delay_min = None
        if case.original_start:
            delay_min = (new_start - case.original_start).total_seconds() / 60.0
            if delay_min < 0:
                delay_min = 0.0

        case.outcome = CaseOutcome.RESCHEDULED
        case.delay_minutes = delay_min

        new_encounter_id = result.get("new_encounter_id", "")
        location_id = result.get("location_id", "")
        if new_encounter_id and location_id:
            or_ref = f"Location/{location_id}"
            if or_ref in self._or_rooms:
                self._encounter_to_or[f"Encounter/{new_encounter_id}"] = or_ref

        return True

    def _on_disruption_resolved(self, body: dict[str, Any]) -> bool:
        """Mark the targeted disrupted case as SAVED.

        Only the appointment named in the command body is resolved; other
        concurrent disruptions keep their pending outcome. Falls back to
        resolving all pending disruptions when no appointment is named.
        """
        target_ref = str(body.get("appointmentId", ""))
        if target_ref and not target_ref.startswith("Appointment/"):
            target_ref = f"Appointment/{target_ref}"

        changed = False
        for case in self._cases.values():
            if not (case.is_disrupted and case.outcome is None):
                continue
            if target_ref and case.appointment_ref != target_ref:
                continue
            case.outcome = CaseOutcome.SAVED
            case.delay_minutes = None
            changed = True
        return changed

    def _on_encounter_started(self, enc_ref: str) -> bool:
        return enc_ref in self._encounter_to_or

    def _on_encounter_finished(self, enc_ref: str) -> bool:
        return enc_ref in self._encounter_to_or

    def _build_case_outcomes(self) -> list[CaseOutcomeRecord]:
        outcomes: list[CaseOutcomeRecord] = []
        for case in self._cases.values():
            if not case.is_disrupted:
                continue
            outcome = case.outcome or CaseOutcome.CANCELLED
            score = _compute_case_score(outcome, case.delay_minutes)
            outcomes.append(CaseOutcomeRecord(
                appointment_ref=case.appointment_ref,
                patient_name=case.patient_name,
                outcome=outcome,
                delay_minutes=case.delay_minutes,
                score=round(score, 3),
            ))
        return outcomes

    def _build_or_utilization(self) -> list[ORUtilizationRecord]:
        records: list[ORUtilizationRecord] = []
        for room in self._or_rooms.values():
            if room.available_minutes <= 0:
                continue
            pct = (room.used_minutes / room.available_minutes) * 100.0
            records.append(ORUtilizationRecord(
                location_ref=room.location_ref,
                location_name=room.location_name,
                used_minutes=round(room.used_minutes, 1),
                available_minutes=room.available_minutes,
                utilization_pct=round(min(pct, 100.0), 1),
            ))
        return records

    def _compute_run_score(
        self, outcomes: list[CaseOutcomeRecord]
    ) -> float | None:
        if not outcomes:
            return None
        return sum(o.score for o in outcomes) / len(outcomes)


def _compute_case_score(
    outcome: CaseOutcome, delay_minutes: float | None
) -> float:
    """Score a single disrupted case (DOMAIN §7b)."""
    if outcome == CaseOutcome.SAVED:
        return 1.0
    if outcome == CaseOutcome.CANCELLED:
        return 0.0
    if delay_minutes is None:
        return RESCHEDULE_FLOOR_SCORE
    return max(
        RESCHEDULE_FLOOR_SCORE,
        1.0 - delay_minutes / RESCHEDULE_MAX_DELAY_MIN,
    )
