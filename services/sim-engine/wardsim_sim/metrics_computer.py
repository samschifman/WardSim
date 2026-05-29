# SPDX-License-Identifier: Apache-2.0
"""OR metrics scoreboard computation (DOMAIN §7).

Tracks ``CaseStatus`` transitions driven by effect verbs and produces
``MetricsSnapshot`` values for ``metrics.updated`` events.
"""

from __future__ import annotations

from wardsim_contracts.metrics import CaseStatus, MetricsSnapshot
from wardsim_contracts.scenario import EffectVerb


class MetricsComputer:
    """Simple state machine tracking the OR scoreboard.

    State transitions::

        ON_TRACK ──(raise_flag)──▶ AT_RISK
        AT_RISK  ──(clear_flag)──▶ SAVED
        AT_RISK  ──(set_appointment_status cancelled)──▶ CANCELLED
    """

    def __init__(self) -> None:
        self._case_status = CaseStatus.ON_TRACK
        self._cancellations = 0
        self._first_case_on_time: bool | None = None

    @property
    def snapshot(self) -> MetricsSnapshot:
        return MetricsSnapshot(
            case_status=self._case_status,
            cancellations=self._cancellations,
            first_case_on_time=self._first_case_on_time,
        )

    def on_effect(self, verb: str, params: dict[str, object]) -> bool:
        """Update metrics based on an effect verb. Returns True if metrics changed."""
        if verb == EffectVerb.RAISE_FLAG:
            if self._case_status == CaseStatus.ON_TRACK:
                self._case_status = CaseStatus.AT_RISK
                return True

        elif verb == EffectVerb.CLEAR_FLAG:
            if self._case_status == CaseStatus.AT_RISK:
                self._case_status = CaseStatus.SAVED
                self._first_case_on_time = True
                return True

        elif verb == EffectVerb.SET_APPOINTMENT_STATUS:
            if params.get("status") == "cancelled":
                if self._case_status in (CaseStatus.AT_RISK, CaseStatus.ON_TRACK):
                    self._case_status = CaseStatus.CANCELLED
                    self._cancellations += 1
                    self._first_case_on_time = False
                    return True

        return False
