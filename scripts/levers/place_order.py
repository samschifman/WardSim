# SPDX-License-Identifier: Apache-2.0
"""Lever: giving places, in an order of the script's choosing, before staff do.

Every round (every minute by default), give every free place of ``place_kind`` to patients the
record shows waiting (Encounter status in ``waiting_statuses``, not already in a place of that
kind), in ``order``: ``oldest`` (longest waiting first), ``newest`` (last come first — built to
make things worse), or ``by_id``. Names come from ``attachOptions``.
"""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class


class PlaceOrder(LeverScript):
    name = "place-order"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.place_kind = str(self.options["place_kind"])
        self.waiting = set(self.options["waiting_statuses"])
        self.order = str(self.options.get("order", "oldest"))

    def _since(self, encounter: dict[str, Any]) -> str:
        return str((encounter.get("period") or {}).get("start", ""))

    def round(self, at: float) -> None:
        free = self.free_places(self.place_kind)
        if not free:
            return
        waiting = [
            e
            for e in self.read("Encounter")
            if e.get("status") in self.waiting
            and not any(
                self.place_kind in str(x.get("location", {}).get("reference", ""))
                for x in e.get("location", [])
            )
        ]
        if self.order == "newest":
            waiting.sort(key=lambda e: (self._since(e), str(e.get("id"))), reverse=True)
        elif self.order == "oldest":
            waiting.sort(key=lambda e: (self._since(e), str(e.get("id"))))
        else:
            waiting.sort(key=lambda e: str(e.get("id")))
        # One try per patient a round: a placement that does nothing is still a write.
        for encounter, place in zip(waiting, [p["id"] for p in free], strict=False):
            self.place(encounter, place)


attach = attach_class(PlaceOrder)
