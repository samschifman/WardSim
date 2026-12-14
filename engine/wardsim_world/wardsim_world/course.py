# SPDX-License-Identifier: Apache-2.0
"""A condition that changes; a signal that may not be answered (part 2.5, M9).

A patient may have a *course*: an abstract level, in the truth only, that holds or — for a share
of patients drawn at arrival — rises at a rate from an onset. Nobody knows it between
observations. An observation (a due marked ``observes``) reveals the level at that moment, writes
it down as content says, and, if the unit's ``calls`` level is reached (or a worry is felt short
of it), asks the calling behaviour whether a response is called, and how soon. The responder is a
service like any other; a step marked ``treats`` takes the course in hand (it holds, or improves).
Until then a consequence is drawn each hour at a rate that rises with the hours waited, and logged
as a plain fact.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Calls, CourseOverTime, Due, Step
from wardsim_plugins.interfaces import CallView

from wardsim_world.entities import Case, Patient, Person, StepState

if TYPE_CHECKING:
    from wardsim_world.world import World

HOUR = 3600.0
E_ONSET, E_CALL, E_HARM, E_CROSS = "course.onset", "course.call", "course.harm", "course.cross"


class Courses:
    def __init__(self, world: World) -> None:
        self.world = world
        for kind, handler in (
            (E_ONSET, self._on_onset),
            (E_CALL, self._on_call),
            (E_HARM, self._on_harm),
            (E_CROSS, self._on_cross),
        ):
            world.clock.register_handler(kind, handler)

    # ---------------------------------------------------------------- the course

    def draw(self, patient_id: str, spec: CourseOverTime) -> None:
        """At arrival: does this patient worsen, from when, how fast. Drawn once, by name."""
        w = self.world
        worsens = w.rng.uniform("course", patient_id, "worsens") < w.params.fixed(spec.worsen[6:])
        course: dict[str, float] = {"start": spec.start, "worsens": 1.0 if worsens else 0.0}
        if worsens:
            onset = w.params.duration(spec.onset[6:], "course", patient_id, "onset")
            course["onset_at"] = w.clock.now + onset
            course["rate"] = w.params.fixed(spec.rate[6:])
            w.clock.schedule_event(onset, E_ONSET, {"patient": patient_id})
        if spec.improve_rate is not None:
            course["improve_rate"] = w.params.fixed(spec.improve_rate[6:])
        w._set(w.truth.require(Patient, patient_id), course=course)

    def level_at(self, patient: Patient, at: float) -> float | None:
        c = patient.course
        if not c:
            return None
        start = c["start"]
        if "since" in c:
            base, since = c["base"], c["since"]
            if c.get("mode") == 2.0:
                return max(start, base - c.get("improve_rate", 0.0) * (at - since) / HOUR)
            return base
        if c.get("worsens") and at > c["onset_at"]:
            return start + c["rate"] * (at - c["onset_at"]) / HOUR
        return start

    def _on_onset(self, payload: dict[str, Any]) -> None:
        patient = self.world.truth.get(Patient, str(payload["patient"]))
        if patient is None or patient.status != "in_care" or "since" in patient.course:
            return
        w = self.world
        w.note("worsening", subject=patient.id, unit=patient.unit)
        self._schedule_cross(patient)

    def arrived(self, patient_id: str) -> None:
        """A patient has come to a unit: if they are worsening and their level has not yet been
        found to cross what calls for a response, it is reckoned against this unit's rule (the
        review of part 2.5, finding 2: worsening begun where no rule calls)."""
        patient = self.world.truth.get(Patient, patient_id)
        c = patient.course if patient is not None else {}
        if (
            patient is None
            or not c.get("worsens")
            or "since" in c
            or "crossed_at" in c
            or self.world.clock.now < c.get("onset_at", float("inf"))
        ):
            return
        self._schedule_cross(patient)

    def _schedule_cross(self, patient: Patient) -> None:
        """When the level reaches what calls for a response in the patient's unit, if nothing is
        done: from then, waiting has a cost, whether or not anyone has seen it. A moment already
        past is now."""
        w = self.world
        calls = w.units[patient.unit].calls if patient.unit in w.units else None
        rate = patient.course.get("rate", 0.0)
        if calls is None or rate <= 0:
            return
        hours = max(0.0, (calls.level - patient.course["start"]) / rate)
        at = max(w.clock.now, patient.course["onset_at"] + hours * HOUR)
        if patient.course.get("cross_at") == at:
            return
        w._set(patient, course={**patient.course, "cross_at": at})
        w.clock.schedule_event(at - w.clock.now, E_CROSS, {"patient": patient.id, "at": at})

    def _on_cross(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        if patient is None or patient.status != "in_care" or "since" in patient.course:
            return
        if "crossed_at" in patient.course or patient.course.get("cross_at") != payload.get("at"):
            return  # crossed already, or reckoned again since against another unit's rule
        unit = patient.unit or ""
        calls = w.units[unit].calls if unit in w.units else None
        if calls is None:
            return  # moved to a unit with no rule: reckoned again when they reach one
        w._set(patient, course={**patient.course, "crossed_at": w.clock.now})
        w.note("level_crossed", subject=patient.id, unit=unit, threshold=calls.level)
        if calls.consequence is not None:
            w.clock.schedule_event(HOUR, E_HARM, {"patient": patient.id, "unit": unit, "k": 1})

    # -------------------------------------------------------------- observing

    def observed(self, case: Case, state: StepState, due: Due) -> None:
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if patient is None:
            return
        level = self.level_at(patient, w.clock.now)
        if level is None:
            return
        by = state.workers[0] if state.workers else None
        shown = round(level, 3)
        w.note("observed", subject=case.subject, level=shown, unit=case.unit, person=by)
        if due.documents_as:
            w._document(due.documents_as, case, level=shown, author=by or "")
        calls = w.units[case.unit].calls
        if calls is not None:
            self._maybe_call(patient, calls, case.unit, level, by)

    def _maybe_call(
        self, patient: Patient, calls: Calls, unit: str, level: float, by: str | None
    ) -> None:
        w = self.world
        if level >= calls.level:
            why = "number"
        elif calls.worry_level is not None and level >= calls.worry_level:
            why = "worry"
        else:
            return
        c = dict(patient.course)
        if c.get("calling"):
            return  # a call is already on its way
        if "since" in c and level <= c["base"] + 1e-9:
            return  # taken in hand, and no worse than when it was
        night = self._night(calls)
        w.note(
            "trigger",
            subject=patient.id,
            unit=unit,
            level=round(level, 3),
            threshold=calls.level,
            why=why,
            night=night,
        )
        if "trigger_at" not in c:
            c["trigger_at"] = w.clock.now
        person = w.truth.get(Person, by) if by else None
        view = CallView(patient.id, unit, level, calls.level, night, why)
        after = w.plugins.calling.call(w._view(person) if person else None, view, w.rng)
        if after is None:
            w.note(
                "call_not_made",
                subject=patient.id,
                unit=unit,
                why=why,
                night=night,
                cause="the level was seen and no call was made",
            )
        else:
            c["calling"] = 1.0
            w.clock.schedule_event(after, E_CALL, {"patient": patient.id, "unit": unit})
        w._set(patient, course=c)

    def _night(self, calls: Calls) -> bool:
        w = self.world
        if calls.day is None:
            return False
        days, start, end = w.params.hours(calls.day[6:])
        second, day = w.calendar.second_of_day(w.clock.now), w.calendar.weekday(w.clock.now)
        return not (day in days and start <= second < end)

    def _on_call(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        unit = str(payload["unit"])
        calls = w.units[unit].calls
        if patient is None or patient.status != "in_care" or calls is None:
            return
        waited = w.clock.now - patient.course.get("trigger_at", w.clock.now)
        w.note("call_made", subject=patient.id, unit=unit, waited=waited)
        w.request_service(calls.service, "patient", patient.id, from_unit=unit)

    # --------------------------------------------------------------- responding

    def treated(self, case: Case, step: Step) -> None:
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if patient is None or not patient.course or step.treats is None:
            return
        level = self.level_at(patient, w.clock.now) or 0.0
        c = {
            k: v
            for k, v in patient.course.items()
            if k not in ("calling", "trigger_at", "crossed_at", "cross_at")
        }
        c.update(base=level, since=w.clock.now, mode=1.0 if step.treats == "hold" else 2.0)
        waited = w.clock.now - patient.course.get("trigger_at", w.clock.now)
        w._set(patient, course=c)
        w.note(
            "treated",
            subject=case.subject,
            how=step.treats,
            level=round(level, 3),
            waited=waited,
            unit=case.unit,
        )

    def _on_harm(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        unit, k = str(payload["unit"]), int(payload["k"])
        if patient is None or patient.status != "in_care" or "crossed_at" not in patient.course:
            return  # gone, or taken in hand
        calls = w.units[unit].calls
        if calls is None or calls.consequence is None:
            return
        chance = min(1.0, w.params.fixed(calls.consequence[6:]) * k)
        if w.rng.uniform("course-harm", patient.id, k) < chance:
            w.note(
                calls.consequence_is,
                subject=patient.id,
                unit=unit,
                waited=w.clock.now - patient.course["crossed_at"],
                cause="no response in time",
            )
            return
        w.clock.schedule_event(HOUR, E_HARM, {"patient": patient.id, "unit": unit, "k": k + 1})
