# SPDX-License-Identifier: Apache-2.0
"""Scenario 5, a fixed list of asks (0.13.1): each is made at the moment the list gives, whatever
the record says then. ``attachOptions.asks`` is a list, or a JSON file holding one, of ``{at,
service, patient, location}``: ``at`` in seconds from the start of the measured period, the rest as
the record names them. For making again what some other system once asked. Not an agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lever_base import LeverScript, attach_class


class AsksFromAList(LeverScript):
    name = "s5-asks-from-a-list"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        asks = self.options["asks"]
        self.asks = json.loads(Path(asks).read_text()) if isinstance(asks, str) else list(asks)
        self.began = float(self.host.read_clock().get("simSeconds", 0.0))

    def round(self, at: float) -> None:
        due = [a for a in self.asks if a["at"] <= at - self.began]
        self.asks = [a for a in self.asks if a["at"] > at - self.began]
        for ask in due:
            self.task(ask["service"], patient=ask["patient"], location=ask.get("location"))


attach = attach_class(AsksFromAList)
