# SPDX-License-Identifier: Apache-2.0
"""When someone is expected to leave, as it is written down (part 6, stage C).

Off unless a unit's definition ``foretells``. Then, each day at the stated time, a date is written
for a share of the patients whose stay is there. It is a guess about when the care they came for
will be done, right as often as content says for how far off that is: the truth stays hidden, and
the guess says nothing of whether the patient is fit. It takes nobody's time, and nothing in the
hospital acts on it: it is there for whoever reads the record.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Foretells

from wardsim_world.entities import Case, Patient

if TYPE_CHECKING:
    from wardsim_world.world import World

DAY = 86400.0
E_FORETELL = "foretelling.day"


class Foretelling:
    def __init__(self, world: World) -> None:
        self.world = world
        self.units: dict[str, Foretells] = {
            unit: definition.foretells
            for unit, definition in sorted(world.units.items())
            if definition.foretells is not None
        }
        world.clock.register_handler(E_FORETELL, self._on_day)

    def start(self) -> None:
        for unit in self.units:
            self._next(unit)

    def _next(self, unit: str) -> None:
        w = self.world
        _, start, _ = w.params.hours(self.units[unit].at[6:])
        wait = (start - w.calendar.second_of_day(w.clock.now)) % DAY
        w.clock.schedule_event(wait or DAY, E_FORETELL, {"unit": unit})

    def _on_day(self, payload: dict[str, Any]) -> None:
        w = self.world
        unit = str(payload["unit"])
        spec = self.units[unit]
        midnight = w.calendar.second_of_day(0.0)
        day = int((w.clock.now + midnight) // DAY)
        for case in sorted(w.truth.query(Case, unit=unit, status="active"), key=lambda c: c.id):
            patient = w.truth.get(Patient, case.subject) if case.service else None
            if patient is None or not w.chain(unit, case.chain).patient_comes:
                continue
            due = patient.clinical.get("care_until")
            if due is None or w.rng.uniform("foretold", patient.id, day) >= w.params.fixed(
                spec.share[6:]
            ):
                continue
            left = max(0, int((float(due) + midnight) // DAY) - day)
            ahead = left + self._error(spec, patient.id, day, left)
            w.note("expected_to_leave", subject=patient.id, unit=unit, days=ahead, by_nature=left)
            w._document(spec.documents_as, case, expected_on=w.clock.now + ahead * DAY)
        self._next(unit)

    def _error(self, spec: Foretells, patient: str, day: int, left: int) -> int:
        """How many days out the guess is: never before today."""
        w = self.world
        draw = w.rng.uniform("foretold-right", patient, day)
        if draw < self._by_days(spec.exact, left):
            return 0
        size = 1
        if draw >= self._by_days(spec.within_a_day, left):
            tail = -math.log(1.0 - w.rng.uniform("foretold-far", patient, day))
            size = 2 + int(tail * self._by_days(spec.beyond, left))
        early = w.rng.uniform("foretold-early", patient, day) < self._by_days(spec.early, left)
        return -size if early and size <= left else size

    def _by_days(self, ref: str, left: int) -> float:
        """A number by days still to go: each key of the table stands for that many days up to the
        next."""
        table = {int(k): float(v) for k, v in self.world.params.table(ref[6:]).items()}
        return table[max((k for k in table if k <= left), default=min(table))]
