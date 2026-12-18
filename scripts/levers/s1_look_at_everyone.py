# SPDX-License-Identifier: Apache-2.0
"""Scenario 1, a blunt rule: ask a ward nurse to look at every patient on a ward every
``look_every_hours`` (1), and call the response team at a score of ``at_least`` (7) from any
look. Reads only the record."""

from __future__ import annotations

from lever_base import attach_class
from s1_base import ScenarioScript


class LookAtEveryone(ScenarioScript):
    name = "s1-look-at-everyone"

    def round(self, at: float) -> None:
        every = float(self.options.get("look_every_hours", 1)) * 3600.0
        level = float(self.options.get("at_least", 7))
        scores = self.scores()
        for patient in self.on_ward():
            if at - self.looked.get(patient, -1e12) >= every:
                self.look(patient, at)
            seen = scores.get(patient) or []
            if seen and seen[-1][1] >= level and patient not in self.called:
                self.call(patient, at)


attach = attach_class(LookAtEveryone)
