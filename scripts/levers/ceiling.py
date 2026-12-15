# SPDX-License-Identifier: Apache-2.0
"""The ceiling: a test instrument that reads the truth and acts only through agent writes.

**Not an agent, and not fair to one**: it reads what no agent can (the simulator's truth — who
will worsen and when, who will be admitted, which places are free and who waits for them) and
then does the best thing it can see, but only through the writes an agent has: a Task asking for
a service and a place on an Encounter. If it cannot move a measure, nothing attached can, by those
writes. Its bundles say what it is (``attached: [script]``, ``attachOptions.script: ceiling.py``)
and its tally file says ``test instrument``.

What it does each round, each part switched on by ``attachOptions`` (all on by default):

* ``respond`` — the patient whose course will worsen is asked a ``respond_service`` (a Task) up to
  ``respond_lead_minutes`` before the worsening begins, once: it holds their course.
* ``early_beds`` — a patient whose remaining journey holds a service in ``bed_services`` (a map of
  stay service to the placement service that finds its bed), who has not yet asked for that
  stay and is not in another of those stays, has the placement asked for at once. A reserved bed
  counts against the ward's nurse caseload, so a bed held early is admission capacity held idle.
* ``placements`` — every free place that a waiting step can take is given, most urgent first.

Every name comes from ``attachOptions``.
"""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, attach_class
from wardsim_record.ids import fhir_id
from wardsim_world.entities import Patient

from wardsim_world import Case, Place, Request, StepState


class Ceiling(LeverScript):
    name = "ceiling"

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        o = self.options
        self.respond = o.get("respond_service")
        self.lead = float(o.get("respond_lead_minutes", 60)) * 60.0
        self.bed_services: dict[str, str] = dict(o.get("bed_services") or {})
        self.placements = bool(o.get("placements", True))
        self.asked: set[tuple[str, str]] = set()

    @property
    def world(self) -> Any:
        return self.host.world

    def round(self, at: float) -> None:
        w = self.world
        now = w.clock.now
        patients = [p for p in w.truth.query(Patient) if p.status == "in_care"]
        for patient in sorted(patients, key=lambda p: p.id):
            course = patient.course or {}
            if (
                self.respond
                and course.get("worsens")
                and "since" not in course
                and course.get("onset_at", float("inf")) - now <= self.lead
                and (patient.id, "respond") not in self.asked
            ):
                self.asked.add((patient.id, "respond"))
                self.task(str(self.respond), patient=fhir_id(patient.id))
            for stay, placement in self.bed_services.items():
                if stay not in patient.remaining or (patient.id, placement) in self.asked:
                    continue
                asked = {r.service for r in w.truth.query(Request, subject=patient.id)}
                staying = {u for u, _ in w._units_offering(stay)}
                # Only before the stay itself is asked for, and never for a patient already in a
                # unit that gives it: the bed manager would hold them a second bed (ceiling-v1).
                if (
                    patient.reserved
                    or placement in asked
                    or stay in asked
                    or patient.unit in staying
                    # In another of these stays (critical care before the ward): ceiling-v2.
                    or (bool(patient.remaining) and patient.remaining[0] in self.bed_services)
                ):
                    continue
                self.asked.add((patient.id, placement))
                self.task(placement, patient=fhir_id(patient.id))
        if self.placements:
            self._place()

    def _place(self) -> None:
        w = self.world
        record = self.host.record
        if record is None:
            return
        waiting = []
        for state in [
            *w.truth.query(StepState, status="ready"),
            *w.truth.query(StepState, status="queued"),
        ]:
            wanted = w._step_def(state).where
            case = w.truth.get(Case, state.case)
            if wanted is None or case is None or case.subject_kind != "patient":
                continue
            waiting.append((-w._urgency_of(case), state.ready_since or 0.0, state.id, case, wanted))
        waiting.sort(key=lambda x: (x[0], x[1], x[2]))
        taken: set[str] = set()
        encounters: dict[str, dict[str, Any]] = {}
        for e in record.all("Encounter"):
            if e.get("status") not in ("finished", "cancelled"):
                encounters[str((e.get("subject") or {}).get("reference", ""))] = e
        for _, _, _, case, wanted in waiting:
            free = [
                pl
                for pl in sorted(w.truth.query(Place, unit=case.unit), key=lambda p: p.id)
                if pl.place_kind == wanted.kind
                and pl.status == "free"
                and pl.id not in taken
                and (wanted.state is None or pl.state == wanted.state)
            ]
            encounter = encounters.get(f"Patient/{fhir_id(case.subject)}")
            if not free or encounter is None:
                continue
            if self.place(encounter, fhir_id(free[0].id)):
                taken.add(free[0].id)


attach = attach_class(Ceiling)
