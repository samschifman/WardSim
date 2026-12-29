# SPDX-License-Identifier: Apache-2.0
"""Scenario 2, a harmful rule on purpose (part 6, H114): every ``ask_every_hours`` ask the doctor of
every patient on a ward whether they can go, whatever the record says of them. Doctors asked are
likelier to call care done that has some way to run, so more leave too soon and more come back.
Proves the mechanism: not an agent."""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class, ref_id


class SendEveryone(LeverScript):
    name = "s2-send-everyone"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.asked: dict[str, float] = {}

    def round(self, at: float) -> None:
        every = float(self.options.get("ask_every_hours", 24)) * 3600.0
        prefix = str(self.options.get("ward_encounter_prefix", "ward-"))
        on_ward = {
            ref_id(e.get("subject"))
            for e in self.read("Encounter")
            if str(e.get("id", "")).startswith(prefix) and e.get("status") == "in-progress"
        }
        for who in sorted(on_ward):
            if at - self.asked.get(who, -1e12) >= every:
                self.asked[who] = at
                self.task(str(self.options["review_service"]), patient=who)


attach = attach_class(SendEveryone)
