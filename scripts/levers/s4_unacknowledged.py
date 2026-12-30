# SPDX-License-Identifier: Apache-2.0
"""Scenario 4, three fixed rules (part 6, H139), told apart by ``rule``:

* ``critical`` — page the doctor a critical result waits for once it has waited half an hour;
* ``flagged`` — page the doctor any flagged result waits for, every hour until it is acknowledged;
* ``review`` — ask for a review of the patient once a flagged result has waited an hour.

Each reads only the open acknowledgements (``Task``, id ``acknowledgement_ids…``), when the result
was back, whose it is and, for the first, its interpretation. ``after_minutes`` is the wait and
``again_minutes`` the time to the next page (none: once). Not agents, and nothing here was tuned."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from lever_base import LeverScript, attach_class, ref_id

CRITICAL = {"LL", "HH"}


class Unacknowledged(LeverScript):
    name = "s4-unacknowledged"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.asked: dict[str, float] = {}

    def critical(self) -> set[str]:
        """The orders behind any result with a reading beyond its critical limit."""
        return {
            ref_id(o["basedOn"][0])
            for o in self.read("Observation")
            if o.get("basedOn")
            and any(
                c.get("code") in CRITICAL
                for i in o.get("interpretation", [])
                for c in i.get("coding", [])
            )
        }

    def round(self, at: float) -> None:
        rule = str(self.options["rule"])
        now = self.host.sim_datetime(at)
        waiting = [
            t
            for t in self.read("Task")
            if t.get("status") == "requested"
            and str(t["id"]).startswith(str(self.options["acknowledgement_ids"]))
        ]
        if not waiting:
            return
        orders: dict[str, bool] = {}
        if rule == "critical":
            urgent = self.critical()
            reports = {str(r["id"]): r for r in self.read("DiagnosticReport")}
            for task in waiting:
                report = reports.get(ref_id(task.get("focus")), {})
                orders[str(task["id"])] = any(
                    ref_id(b) in urgent for b in report.get("basedOn", [])
                )
        again = self.options.get("again_minutes")
        for task in sorted(waiting, key=lambda t: (str(t.get("authoredOn")), str(t["id"]))):
            tid = str(task["id"])
            if rule == "critical" and not orders[tid]:
                continue
            waited = now - datetime.fromisoformat(str(task["authoredOn"]))
            if waited.total_seconds() < float(self.options["after_minutes"]) * 60:
                continue
            last = self.asked.get(tid)
            if last is not None and (again is None or at - last < float(again) * 60):
                continue
            self.asked[tid] = at
            patient = ref_id(task.get("for"))
            service = str(self.options["service"])
            if rule == "review":
                effects = self.task(service, patient=patient, priority="urgent")
            elif doctor := ref_id(task.get("owner")):
                effects = self.task(service, patient=patient, owner=doctor)
            else:
                effects = ["nobody named"]
            for effect in effects:
                self.tally[effect.split(" (")[0].split(":")[0].split(" is ")[0][:20]] += 1


attach = attach_class(Unacknowledged)
