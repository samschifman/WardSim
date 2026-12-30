# SPDX-License-Identifier: Apache-2.0
"""Scenario 5, a fixed rule (part 6, H127): where no ward of the service shows a bed ready, keep for
whoever has waited longest the bed of the patient there whose order to go home was written first.
Not an agent."""

from __future__ import annotations

from typing import Any

from lever_base import attach_class, coded, ref_id
from s5_base import BedRule

SNOMED = "http://snomed.info/sct"


class HoldForTheOrder(BedRule):
    name = "s5-hold-for-the-order"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.held: set[str] = set()

    def leaving(self) -> list[str]:
        """The beds of patients with an open order to go home, the oldest order first."""
        lies = {
            ref_id(e.get("subject")): ref_id(e["location"][-1].get("location"))
            for e in self.read("Encounter")
            if e.get("status") == "in-progress" and e.get("location")
        }
        orders = [
            (str(o.get("authoredOn")), lies.get(ref_id(o.get("subject")), ""))
            for o in self.read("ServiceRequest")
            if o.get("status") == "active"
            and str(self.options["order_code"]) in coded(o, "code", SNOMED)
        ]
        return [bed for _, bed in sorted(orders) if bed and bed not in self.held]

    def round(self, at: float) -> None:
        waiting = self.waiting()
        if not waiting:
            return
        beds = self.ready()
        leaving = self.leaving()
        for task, patient, service in waiting:
            if any(self.of_service(ward, service) for ward in beds):
                continue
            bed = next((b for b in leaving if self.of_service(b, service)), None)
            if bed is None:
                continue
            leaving.remove(bed)
            self.held.add(bed)
            self.asked.add(task)
            self.task(str(self.options["hold_service"]), patient=patient, location=bed)


attach = attach_class(HoldForTheOrder)
