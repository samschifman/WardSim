# SPDX-License-Identifier: Apache-2.0
"""Scenario 4, the blunt flood of part 6's H129: at night, ask the ward's doctors to review every
patient on a ward every ``every_minutes`` (120). ``service`` names what is asked for; ``hours``
the first and last hour of the night. It reads only who is on a ward. Not an agent, and nobody's
idea of a good rule: it shows what the doctor's urgent work waits when they are asked for
everything."""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class, ref_id


class ReviewEveryone(LeverScript):
    name = "s4-review-everyone"

    def round(self, at: float) -> None:
        first, last = [float(h) for h in self.options.get("hours", (19, 7))]
        hour = at / 3600.0 % 24
        if not (hour >= first or hour < last):
            return
        wards: set[str] = set()
        for e in self.read("Encounter"):
            if e.get("status") == "in-progress" and str(e.get("id", "")).startswith("ward-"):
                wards.add(ref_id(e.get("subject")))
        for patient in sorted(wards):
            for effect in self.task(str(self.options["service"]), patient=patient):
                self.tally[effect.split(" (")[0].split(":")[0]] += 1


def attach(host: Any, control: Any, options: dict[str, Any]) -> Any:
    return attach_class(ReviewEveryone)(host, control, options)
