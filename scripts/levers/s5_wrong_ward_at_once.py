# SPDX-License-Identifier: Apache-2.0
"""Scenario 5, a fixed rule (part 6, H127): never wait for a bed of the service. Where no ward of it
shows one ready, ask for the ward of another service that shows most. Not an agent."""

from __future__ import annotations

from lever_base import attach_class
from s5_base import BedRule


class WrongWardAtOnce(BedRule):
    name = "s5-wrong-ward-at-once"

    def round(self, at: float) -> None:
        beds = self.ready()
        for task, patient, service in self.waiting():
            if any(self.of_service(ward, service) for ward in beds):
                continue
            if not beds:
                return
            ward = max(sorted(beds), key=lambda w: beds[w])
            self.asked.add(task)
            self.task(str(self.options["choice_service"]), patient=patient, location=ward)
            beds[ward] -= 1
            if not beds[ward]:
                del beds[ward]


attach = attach_class(WrongWardAtOnce)
