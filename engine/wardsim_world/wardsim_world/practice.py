# SPDX-License-Identifier: Apache-2.0
"""The hospital's own practice on what it measures (part 5, H93).

After each measurement: the unit's calling rule is read against the score — the total at or above
``calls.level``, or one part at or above ``calls.part_level`` — and, short of it, a member of
staff may be concerned. Whether a call is made, and how soon, is the calling behaviour's, as in
part 2.5. A call made asks for the responding service, and is written to the record as content
says when it is made; the responder's attendance is a step like any other, whose effects act on
the patient's state. The next observation comes sooner as the score rises (``every_by_score``).

Every decision here is logged as a plain fact: what was measured, what the rule said, whether a
call was made, when, and why not. Whether that was soon enough is not the simulator's to say.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_content.offsets import parse_time_of_day
from wardsim_content.schema import Concern
from wardsim_plugins.interfaces import CallView

from wardsim_world.entities import Case, Patient, Person
from wardsim_world.readings import Scored

if TYPE_CHECKING:
    from wardsim_world.world import World

DAY = 86400.0
E_CALL = "practice.call"
E_REVIEW = "practice.review"


class Practice:
    def __init__(self, world: World) -> None:
        self.world = world
        world.clock.register_handler(E_CALL, self._on_call)
        world.clock.register_handler(E_REVIEW, self._on_review)

    def measured(
        self, patient: Patient, case: Case, by: str | None, scored: Scored | None, why: str
    ) -> None:
        w = self.world
        unit = w.units.get(case.unit)
        calls = unit.calls if unit is not None else None
        if scored is not None:
            w.upkeep.score_measured(patient, case.unit, scored)
        if calls is None or calls.score is None or scored is None:
            return
        reached = scored.total >= calls.level or (
            calls.part_level is not None and scored.top_part >= calls.part_level
        )
        if not reached and calls.review is not None:
            self._review(patient, case, by, scored)
        concerned = False
        if not reached and calls.concern is not None:
            if calls.concern.per == "shift":
                concerned = self._concerned_this_shift(patient, case, by, scored)
            else:
                concerned = self._concerned(patient, case, by, scored)
        if reached:
            reason = "number"
        elif concerned:
            reason = "worry"
        elif calls.worry_level is not None and scored.total >= calls.worry_level:
            reason = "worry"
        else:
            return
        clinical = patient.clinical
        if clinical.get("calling"):
            return  # a call is already on its way, or the team is with them
        if self._seen_and_no_worse(clinical, scored):
            return  # seen by the team, no worse than when they came, and what they did holds
        night = w.courses._night(calls)
        w.note(
            "trigger",
            subject=patient.id,
            unit=case.unit,
            score=scored.total,
            top_part=scored.top_part,
            threshold=calls.level,
            why=reason,
            night=night,
            measured=why,
        )
        person = w.truth.get(Person, by) if by else None
        view = CallView(patient.id, case.unit, scored.total, calls.level, night, reason)
        after = w.plugins.calling.call(w._view(person) if person else None, view, w.rng)
        if after is None:
            w.note(
                "call_not_made",
                subject=patient.id,
                unit=case.unit,
                why=reason,
                night=night,
                score=scored.total,
                cause="the score was seen and no call was made",
            )
            return
        w.states._store(patient, calling={"since": w.clock.now, "unit": case.unit, "why": reason})
        w.clock.schedule_event(
            after, E_CALL, {"patient": patient.id, "unit": case.unit, "case": case.id}
        )

    def _review(self, patient: Patient, case: Case, by: str | None, scored: Scored) -> None:
        """Short of a call, the lower rung: a review by the patient's own team (part 5)."""
        w = self.world
        calls = w.units[case.unit].calls
        assert calls is not None and calls.review is not None
        review = calls.review
        if not (
            scored.total >= review.level
            or (review.part_level is not None and scored.top_part >= review.part_level)
        ):
            return
        self._ask_review(patient, case, by, scored, "review")

    def _ask_review(
        self, patient: Patient, case: Case, by: str | None, scored: Scored, why: str
    ) -> None:
        w = self.world
        calls = w.units[case.unit].calls
        assert calls is not None and calls.review is not None
        review = calls.review
        clinical = patient.clinical
        if clinical.get("reviewing") or clinical.get("calling"):
            return
        if self._seen_and_no_worse(clinical, scored):
            return
        night = w.courses._night(calls)
        person = w.truth.get(Person, by) if by else None
        view = CallView(patient.id, case.unit, scored.total, review.level, night, "review")
        after = w.plugins.calling.call(w._view(person) if person else None, view, w.rng)
        w.note(
            "review_asked" if after is not None else "review_not_asked",
            subject=patient.id,
            unit=case.unit,
            score=scored.total,
            night=night,
            **({} if why == "review" else {"why": why}),
        )
        if after is None:
            return
        w.states._store(patient, reviewing={"since": w.clock.now, "unit": case.unit})
        w.clock.schedule_event(
            after, E_REVIEW, {"patient": patient.id, "unit": case.unit, "case": case.id}
        )

    def _on_review(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        unit = str(payload["unit"])
        calls = w.units[unit].calls if unit in w.units else None
        if patient is None or patient.status != "in_care" or calls is None or not calls.review:
            return
        if patient.unit != unit:
            # Gone from the ward before the team was asked (to theatre, say): not asked.
            w.states._store(patient, reviewing=None)
            w.note("review_not_made", subject=patient.id, unit=unit, cause="left the unit")
            return
        case = w.truth.get(Case, str(payload.get("case", "")))
        if calls.review.documents_as and case is not None:
            w._document(calls.review.documents_as, case, service=calls.review.service)
        w.note("review_made", subject=patient.id, unit=unit)
        closes = self._closes(calls.review.closes_as, unit, case)
        w.request_service(
            calls.review.service, "patient", patient.id, from_unit=unit, closes=closes
        )

    def _concerned(self, patient: Patient, case: Case, by: str | None, scored: Scored) -> bool:
        """Short of the rule, a member of staff may be concerned (part 5, H93): more often when
        a hidden dimension stands at or past the concern's level, now and then when none does.
        One draw for this patient and this moment; a concern is written as content's note."""
        w = self.world
        calls = w.units[case.unit].calls
        assert calls is not None and calls.concern is not None
        concern = calls.concern
        worse = any(v >= concern.level for v in w.states.values(patient).values())
        share = w.params.fixed((concern.share if worse else concern.otherwise)[6:])
        moment = int(round(w.clock.now))
        if w.rng.uniform("concern", patient.id, moment) >= share:
            return False
        phrase = self._phrase(concern.phrases, patient.id, moment)
        w.note("concern", subject=patient.id, unit=case.unit, person=by, score=scored.total)
        if concern.documents_as:
            w._document(concern.documents_as, case, author=by or "", phrase=phrase)
        return True

    def _concerned_this_shift(
        self, patient: Patient, case: Case, by: str | None, scored: Scored
    ) -> bool:
        """One judgement for the patient and the shift (part 6, H106), found out at a look:
        looking again in the shift draws nothing again. The draw is one number, held against the
        share for the patient as they are now, so a patient who gets worse in the shift may
        become a concern and one who does not will not. True once a shift."""
        w = self.world
        calls = w.units[case.unit].calls
        assert calls is not None and calls.concern is not None
        concern = calls.concern
        began, ends = self._shift_of(by)
        shift = int(round(began))
        if patient.clinical.get("concern") == shift:
            return False  # felt already, and acted on or not
        worse = any(v >= concern.level for v in w.states.values(patient).values())
        share = w.params.fixed((concern.share if worse else concern.otherwise)[6:])
        if w.rng.uniform("concern-shift", patient.id, shift) >= share:
            return False
        if concern.begins_in_shift is not None:
            later = w.params.fixed(concern.begins_in_shift[6:])
            if w.rng.uniform("concern-later", patient.id, shift) < later:
                at = began + (ends - began) * w.rng.uniform("concern-moment", patient.id, shift)
                if w.clock.now < at:
                    return False  # not yet: a later look in the shift finds it
        w.states._store(patient, concern=shift)
        w.note("concern", subject=patient.id, unit=case.unit, person=by, score=scored.total)
        written = concern.written is None or (
            w.rng.uniform("concern-written", patient.id, shift)
            < w.params.fixed(concern.written[6:])
        )
        if concern.documents_as and written:
            phrase = (
                self._about(patient, concern, shift)
                if concern.about
                else self._phrase(concern.phrases, patient.id, shift)
            )
            w._document(concern.documents_as, case, author=by or "", phrase=phrase)
        if concern.asks_review is not None and calls.review is not None:
            asks = w.params.fixed(concern.asks_review[6:])
            if w.rng.uniform("concern-asks", patient.id, shift) < asks:
                self._ask_review(patient, case, by, scored, "concern")
        return True

    def _shift_of(self, person_id: str | None) -> tuple[float, float]:
        """When the shift of whoever looked began and ends. With nobody, or no such shift, the
        simulated day stands for it."""
        w = self.world
        person = w.truth.get(Person, person_id) if person_id else None
        now = w.clock.now
        midnight = now - w.calendar.second_of_day(now)
        spec = w.hospital.shifts.get(person.shift) if person is not None and person.shift else None
        if spec is None:
            return midnight, midnight + DAY
        start, end = parse_time_of_day(spec.start) % DAY, parse_time_of_day(spec.end) % DAY
        began = midnight + start
        if began > now:
            began -= DAY
        return began, began + ((end - start) % DAY or DAY)

    def _about(self, patient: Patient, concern: Concern, shift: int) -> str:
        """The words of a concern, by what it is about: any kind may be named, and
        the kind that fits what is wrong is named more often."""
        w = self.world
        have = set(w.states.background(patient))
        values = w.states.values(patient)
        kinds = [s for s in concern.about if s.needs_background in (None, *have)]
        if not kinds:
            return self._phrase(concern.phrases, patient.id, shift)
        weights = [
            s.weight
            * (
                s.when_it_stands
                if s.dimension is not None and values.get(s.dimension, 0.0) >= concern.level
                else 1.0
            )
            for s in kinds
        ]
        which = w.rng.choice(
            [str(i) for i in range(len(kinds))], weights, "concern-about", patient.id, shift
        )
        return self._phrase(kinds[int(which)].phrases, patient.id, shift)

    def _phrase(self, phrases: tuple[str, ...], subject: str, moment: int) -> str:
        if not phrases:
            return ""
        weights = [1.0] * len(phrases)
        return str(self.world.rng.choice(list(phrases), weights, "concern-phrase", subject, moment))

    def _on_call(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        unit = str(payload["unit"])
        calls = w.units[unit].calls if unit in w.units else None
        if patient is None or patient.status != "in_care" or calls is None:
            return
        calling = patient.clinical.get("calling") or {}
        waited = w.clock.now - float(calling.get("since", w.clock.now))
        w.note("call_made", subject=patient.id, unit=unit, waited=waited, why=calling.get("why"))
        case = w.truth.get(Case, str(payload.get("case", "")))
        if calls.documents_as and case is not None:
            w._document(calls.documents_as, case, why=calling.get("why"), service=calls.service)
        closes = self._closes(calls.closes_as, unit, case)
        w.request_service(calls.service, "patient", patient.id, from_unit=unit, closes=closes)

    @staticmethod
    def _closes(template: str | None, unit: str, case: Case | None) -> dict[str, str] | None:
        if template is None or case is None:
            return None
        return {"template": template, "unit": unit, "case": case.id}

    def _seen_and_no_worse(self, clinical: dict[str, Any], scored: Scored) -> bool:
        """Whether a score is to be let be because the patient was attended at it or worse. It
        does not lapse when a hold runs out: content's hold is a bridge to the move a consequence
        asks for (decision 424); calling again then would hold the episode afresh each time and
        keep the patient from that move (decision 432)."""
        attended = clinical.get("attended")
        return attended is not None and scored.total <= float(attended.get("score", -1.0))

    def attended(self, patient_id: str, service: str | None) -> None:
        """A step with effects finished for the patient: a call on its way is answered only when
        the service called for is the one that came, a review only by the review's service; the
        score they were last measured at is kept as the one they were attended at."""
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None:
            return
        clinical = patient.clinical
        answered: dict[str, Any] = {}
        calling = clinical.get("calling")
        if calling:
            calls = w.units[calling["unit"]].calls if calling.get("unit") in w.units else None
            if calls is not None and calls.service == service:
                answered["calling"] = None
        reviewing = clinical.get("reviewing")
        if reviewing:
            unit = w.units.get(reviewing.get("unit"))
            calls = unit.calls if unit is not None else None
            if calls is not None and calls.review is not None and calls.review.service == service:
                answered["reviewing"] = None
        last = clinical.get("last") or {}
        seen = {"at": w.clock.now, "score": float(last.get("score", 0.0))}
        w.states._store(patient, attended=seen, **answered)
