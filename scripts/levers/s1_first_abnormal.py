# SPDX-License-Identifier: Apache-2.0
"""Scenario 1, a blunt rule: call the response team at the first score of ``at_least`` (5), and
again at each new such score after ``again_hours``. Reads only the record."""

from __future__ import annotations

from lever_base import attach_class
from s1_base import ScenarioScript


class FirstAbnormal(ScenarioScript):
    name = "s1-first-abnormal"

    def round(self, at: float) -> None:
        level = float(self.options.get("at_least", 5))
        again = float(self.options.get("again_hours", 6)) * 3600.0
        ward = set(self.on_ward())
        for patient, seen in sorted(self.scores().items()):
            if patient not in ward or not seen:
                continue
            last_at, last = seen[-1]
            done = self.called.get(patient)
            if last >= level and (done is None or (last_at > done and at - done >= again)):
                self.call(patient, at)


attach = attach_class(FirstAbnormal)
