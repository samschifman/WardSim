# SPDX-License-Identifier: Apache-2.0
"""Scenario 1, a blunt rule: call the response team for every patient the record shows on a
ward, once, when first seen there. Acts before there is anything to act on, on purpose: a call
before an episode begins does nothing (H89), so this shows that no such trick wins."""

from __future__ import annotations

from lever_base import attach_class
from s1_base import ScenarioScript


class Everyone(ScenarioScript):
    name = "s1-everyone"

    def round(self, at: float) -> None:
        for patient in self.on_ward():
            if patient not in self.called:
                self.call(patient, at)


attach = attach_class(Everyone)
