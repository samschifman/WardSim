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
        self.judged: dict[str, bool] = {}

    def judge(self, waiting: list[dict[str, Any]]) -> None:
        """Whether each result had a reading beyond its critical limit: on the report the
        acknowledgement names, or on another report of the same order."""
        record = self.host.record
        new = [t for t in waiting if str(t["id"]) not in self.judged]
        if not new or record is None:
            return
        by_order: dict[str, list[dict[str, Any]]] = {}
        order_of: dict[str, str] = {}
        for report in self.read_named("DiagnosticReport", "report-"):
            for order in report.get("basedOn", []):
                by_order.setdefault(ref_id(order), []).append(report)
                order_of[str(report["id"])] = ref_id(order)
        for task in new:
            order = order_of.get(ref_id(task.get("focus")), "")
            readings = [
                record.get("Observation", ref_id(r)) or {}
                for report in by_order.get(order, [])
                for r in report.get("result", [])
            ]
            self.judged[str(task["id"])] = any(
                c.get("code") in CRITICAL
                for reading in readings
                for i in reading.get("interpretation", [])
                for c in i.get("coding", [])
            )

    def round(self, at: float) -> None:
        rule = str(self.options["rule"])
        now = self.host.sim_datetime(at)
        waiting = [
            t
            for t in self.read_named("Task", str(self.options["acknowledgement_ids"]))
            if t.get("status") == "requested"
            and (now - datetime.fromisoformat(str(t["authoredOn"]))).total_seconds()
            >= float(self.options["after_minutes"]) * 60
        ]
        if rule == "critical":
            self.judge(waiting)
            waiting = [t for t in waiting if self.judged[str(t["id"])]]
        again = self.options.get("again_minutes")
        for task in sorted(waiting, key=lambda t: (str(t.get("authoredOn")), str(t["id"]))):
            tid = str(task["id"])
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
