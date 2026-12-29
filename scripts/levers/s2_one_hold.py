# SPDX-License-Identifier: Apache-2.0
"""Scenario 2, a blunt rule (part 6, H114): find what stands between a patient and going home as
the record shows it — an order or a task still open — and ask the ward once to ring round about
it. For the first ``most`` patients found (0: every one). ``holds`` maps a resource type to the id
prefixes content gives what a ward's ringing can hurry. Proves the mechanism: not an agent, and
not a claim that the rule is a good one."""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class, ref_id

OPEN = {"active", "requested", "in-progress"}


class OneHold(LeverScript):
    name = "s2-one-hold"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.asked: set[str] = set()
        self.patients: set[str] = set()

    def round(self, at: float) -> None:
        most = int(self.options.get("most", 1))
        for kind, prefixes in sorted(dict(self.options["holds"]).items()):
            for r in sorted(self.read(kind), key=lambda r: str(r.get("id"))):
                rid = str(r.get("id", ""))
                if r.get("status") not in OPEN or not rid.startswith(tuple(prefixes)):
                    continue
                who = ref_id(r.get("for") or r.get("subject"))
                if rid in self.asked or (most and len(self.patients | {who}) > most):
                    continue
                self.asked.add(rid)
                self.patients.add(who)
                self.task(str(self.options["chase_service"]), patient=who)


attach = attach_class(OneHold)
