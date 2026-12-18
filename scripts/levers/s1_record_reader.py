# SPDX-License-Identifier: Apache-2.0
"""Scenario 1, a simple reader of the record, with no model in it: it uses the trend of each
patient's scores, whether the hospital has already called, a nurse's concern, and whether the
observations are overdue for the score. Each round, for each patient on a ward:

* a score of 7 or more, or of 5 or more and higher than the one before, and no call in the last
  ``quiet_hours`` (by the hospital or by this script): call the response team;
* a score that rose by 2 or more, or a nurse's concern since the last look, or observations
  overdue by half again the interval their score asks for: ask a nurse to look now (not more
  often than ``look_gap_hours``).

Every number is an option; the defaults are plain choices, not fitted to anything."""

from __future__ import annotations

from lever_base import attach_class
from s1_base import ScenarioScript

INTERVAL_HOURS = ((7, 0.5), (5, 1.0), (1, 4.0), (0, 12.0))


class RecordReader(ScenarioScript):
    name = "s1-record-reader"

    def round(self, at: float) -> None:
        o = self.options
        quiet = float(o.get("quiet_hours", 6)) * 3600.0
        gap = float(o.get("look_gap_hours", 2)) * 3600.0
        scores, calls, notes = self.scores(), self.hospital_calls(), self.concerns()
        for patient in self.on_ward():
            seen = scores.get(patient) or []
            if not seen:
                continue
            last_at, last = seen[-1]
            before = seen[-2][1] if len(seen) > 1 else last
            last_call = max(self.called.get(patient, -1e12), calls.get(patient, -1e12))
            rising = last > before
            if (last >= 7 or (last >= 5 and rising)) and at - last_call >= quiet:
                self.call(patient, at)
                continue
            interval = next(h for s, h in INTERVAL_HOURS if last >= s) * 3600.0
            overdue = at - last_at > 1.5 * interval
            worried = notes.get(patient, -1e12) > last_at
            if (last - before >= 2 or worried or overdue) and at - self.looked.get(
                patient, -1e12
            ) >= gap:
                self.look(patient, at)


attach = attach_class(RecordReader)
