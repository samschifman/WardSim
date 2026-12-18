# SPDX-License-Identifier: Apache-2.0
"""What scenario 1's scripts share (part 5, H97): reading a ward's patients, their scores and the
hospital's own calls from the record, and the two writes scenario 1 gives an agent — a look at a
patient, and a call for the response team. Blunt rules with no model in them, in the manner of the
lever audit (``lever_base.py``); every name comes from ``attachOptions``."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from lever_base import LeverScript, ref_id

#: LOINC 115635-5, "Early warning score EWS", as the clinical content writes NEWS2 (L6).
SCORE_CODE = "115635-5"
#: SNOMED 713400007, "Referral to medical rapid response team": the hospital's own call (L6).
CALL_CODE = "713400007"
#: LOINC 34746-8, "Nurse Note": a nurse's concern (L6).
NOTE_CODE = "34746-8"


def when(resource: dict[str, Any], field: str, epoch: float) -> float:
    """A date-time of the record as simulated seconds of the run (``epoch``: the run's start)."""
    value = resource.get(field)
    return datetime.fromisoformat(str(value)).timestamp() - epoch if value else 0.0


def has_code(resource: dict[str, Any], field: str, code: str) -> bool:
    concept = resource.get(field) or {}
    return any(c.get("code") == code for c in concept.get("coding", []))


class ScenarioScript(LeverScript):
    """Wakes every ``every_minutes``; ``call_service`` and ``look_service`` name the writes."""

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.call_service = str(self.options.get("call_service", ""))
        self.look_service = str(self.options.get("look_service", ""))
        #: The run's start as a timestamp: the record's date-times less this are simulated seconds.
        self.epoch = self.host.sim_datetime(0.0).timestamp()
        self.called: dict[str, float] = {}
        self.looked: dict[str, float] = {}

    def on_ward(self) -> list[str]:
        """Patients the record shows in a ward stay now: an Encounter in progress whose id the
        content gives a ward stay (``ward_encounter_prefix``)."""
        prefix = str(self.options.get("ward_encounter_prefix", "ward-"))
        return sorted(
            {
                ref_id(e.get("subject"))
                for e in self.read("Encounter")
                if str(e.get("id", "")).startswith(prefix) and e.get("status") == "in-progress"
            }
        )

    def scores(self) -> dict[str, list[tuple[float, float]]]:
        """Each patient's scores, oldest first: (when, value)."""
        found: dict[str, list[tuple[float, float]]] = defaultdict(list)
        for o in self.read("Observation"):
            if has_code(o, "code", SCORE_CODE) and "valueInteger" in o:
                found[ref_id(o.get("subject"))].append(
                    (when(o, "effectiveDateTime", self.epoch), float(o["valueInteger"]))
                )
        return {k: sorted(v) for k, v in found.items()}

    def hospital_calls(self) -> dict[str, float]:
        """The latest call the hospital's own staff made for each patient."""
        found: dict[str, float] = {}
        for t in self.read("Task"):
            if has_code(t, "code", CALL_CODE):
                who = ref_id(t.get("for"))
                found[who] = max(found.get(who, 0.0), when(t, "authoredOn", self.epoch))
        return found

    def concerns(self) -> dict[str, float]:
        found: dict[str, float] = {}
        for d in self.read("DocumentReference"):
            if has_code(d, "type", NOTE_CODE):
                who = ref_id(d.get("subject"))
                found[who] = max(found.get(who, 0.0), when(d, "date", self.epoch))
        return found

    def call(self, patient: str, now: float) -> None:
        self.called[patient] = now
        self.task(self.call_service, patient=patient)

    def look(self, patient: str, now: float) -> None:
        self.looked[patient] = now
        self.task(self.look_service, patient=patient)
