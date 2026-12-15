# SPDX-License-Identifier: Apache-2.0
"""Lever: a Task asking for a service, as hard as it goes.

Every round, for every patient whose Encounter is in one of ``statuses`` (all open encounters if
none are given) and whose id starts with ``id_prefix`` (if given), up to ``per_round`` of them,
ask for ``service``. ``once_each: true`` asks once per patient only. Names come from
``attachOptions``: ``service``, ``statuses``, ``id_prefix``.
"""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class, ref_id


class FloodService(LeverScript):
    name = "flood-service"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.service = str(self.options["service"])
        self.statuses = set(self.options.get("statuses") or [])
        self.per_round = int(self.options.get("per_round", 1000))
        self.once_each = bool(self.options.get("once_each", False))
        self.prefix = str(self.options.get("id_prefix", ""))
        self.asked: set[str] = set()

    def round(self, at: float) -> None:
        open_ = [
            e
            for e in self.read("Encounter")
            if (e.get("status") in self.statuses)
            or (not self.statuses and e.get("status") not in ("finished", "cancelled"))
            if str(e.get("id", "")).startswith(self.prefix)
        ]
        made = 0
        for encounter in sorted(open_, key=lambda e: str(e.get("id"))):
            patient = ref_id(encounter.get("subject"))
            if not patient or (self.once_each and patient in self.asked):
                continue
            self.asked.add(patient)
            self.task(self.service, patient=patient)
            made += 1
            if made >= self.per_round:
                break


attach = attach_class(FloodService)
