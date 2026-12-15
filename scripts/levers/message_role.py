# SPDX-License-Identifier: Apache-2.0
"""Lever: a message to people of one role, as often as it goes.

Every round, message every person whose PractitionerRole has ``role`` (up to ``per_round``) with
``purpose`` and ``text``. ``about_kind`` (a place kind) makes each message about a place of that
kind, round-robin, with ``fact`` and ``sign_for`` as given — so a check or a sign-off can be
asked. Names come from ``attachOptions``.
"""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class, coded

from wardsim_record import base


class MessageRole(LeverScript):
    name = "message-role"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.role = str(self.options["role"])
        self.purpose = str(self.options.get("purpose", "ask_availability"))
        self.text = str(self.options.get("text", "Are you free?"))
        self.per_round = int(self.options.get("per_round", 1000))
        self.about_kind = self.options.get("about_kind")
        self.about_patients = bool(self.options.get("about_patients", False))
        self.fact = self.options.get("fact")
        self.sign_for = self.options.get("sign_for")
        self.turn = 0

    def _subjects(self) -> list[str]:
        if self.about_patients:
            return sorted(
                str(e["subject"]["reference"])
                for e in self.read("Encounter")
                if e.get("status") not in ("finished", "cancelled") and e.get("subject")
            )
        if self.about_kind:
            return sorted(
                f"Location/{loc['id']}"
                for loc in self.read("Location")
                if str(self.about_kind) in coded(loc, "type", base.CS_PLACE_KIND)
            )
        return []

    def round(self, at: float) -> None:
        people = self.people_with_role(self.role)[: self.per_round]
        subjects = self._subjects()
        for person in people:
            about = None
            if subjects:
                about = subjects[self.turn % len(subjects)]
                self.turn += 1
            self.message(
                person, self.purpose, self.text, about=about, fact=self.fact, sign_for=self.sign_for
            )


attach = attach_class(MessageRole)
