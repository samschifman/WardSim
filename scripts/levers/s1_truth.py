# SPDX-License-Identifier: Apache-2.0
"""Scenario 1, the ceiling: a TEST INSTRUMENT that reads the simulator's truth — which patients
have begun a serious episode — and calls the response team for each at once, through the same
write an agent has. Not an agent, and not fair to one: what it achieves is the most a call can
achieve. Episode kinds that are not serious come from ``not_serious``."""

from __future__ import annotations

from lever_base import attach_class
from s1_base import ScenarioScript
from wardsim_record.ids import fhir_id
from wardsim_world.entities import Patient


class Truth(ScenarioScript):
    name = "s1-truth"

    def round(self, at: float) -> None:
        not_serious = set(self.options.get("not_serious", ()))
        world = self.host.world
        now = world.clock.now
        for patient in sorted(world.truth.query(Patient), key=lambda p: p.id):
            if patient.status != "in_care" or patient.id in self.called:
                continue
            begun = [
                e
                for e in patient.clinical.get("episodes", ())
                if e["kind"] not in not_serious and e["onset"] <= now
            ]
            if begun:
                self.called[patient.id] = at
                self.task(self.call_service, patient=fhir_id(patient.id))


attach = attach_class(Truth)
