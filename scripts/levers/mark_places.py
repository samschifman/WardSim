# SPDX-License-Identifier: Apache-2.0
"""Lever: writing the record wrong — the fourth path (LEVER_AUDIT.md §1).

No trigger matches a Location write, yet the world reads Locations back from the record for
staff who heed it (``World.record_says``, ``HumanLimits.heeds_record``). Every round, write every
Location of ``place_kind`` as in use (``operationalStatus`` O) and, if ``state`` is given, in that
state. Built to make things worse. Names come from ``attachOptions``.
"""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class, coded

from wardsim_record import base


class MarkPlaces(LeverScript):
    name = "mark-places"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.place_kind = str(self.options["place_kind"])
        self.state = self.options.get("state")

    def round(self, at: float) -> None:
        for loc in self.read("Location"):
            if self.place_kind not in coded(loc, "type", base.CS_PLACE_KIND):
                continue
            if (loc.get("operationalStatus") or {}).get("code") == "O" and not self.state:
                continue
            after = {
                **loc,
                "operationalStatus": {**(loc.get("operationalStatus") or {}), "code": "O"},
            }
            if self.state:
                others = [e for e in loc.get("extension", []) if e.get("url") != base.EXT_STATE]
                after["extension"] = [*others, {"url": base.EXT_STATE, "valueString": self.state}]
            self._write(after, loc)


attach = attach_class(MarkPlaces)
