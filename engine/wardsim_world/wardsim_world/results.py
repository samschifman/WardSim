# SPDX-License-Identifier: Apache-2.0
"""Tests taken from a patient, and who hears of the results (part 6, stage D).

Off unless a unit's definition has ``tests``. A *result* is a set of readings of the patient's
hidden state at the moment the specimen was taken: its value and its flag depend on the patient,
the moment and the occasion, never on who asked or how busy anyone is. It is asked for, taken by
someone here, examined elsewhere, and back. Then:

* one outside the critical limits is telephoned to whoever cares for the patient here, who tells
  whoever is responsible for the patient, by a message that may be read and not acted on, and, if
  it is not, tells them again;
* any other flagged one waits until whoever is responsible looks, in the hours they look;
* whoever has taken one on has it as work on their list. Only when that work is done is the result
  *seen*, and only what is then ordered, and given, changes the patient.

What someone has taken on, a test they are waiting for and one they mean to repeat are held by
that person. When the patient passes to another, each passes too or is lost (the ``knowing``
plug-in), and what is lost is found again only when someone looks. How soon each thing is done,
and how often, is the ``following_up`` plug-in's. The log says what happened to each result;
nothing here says whether that was soon enough.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Step, TestOccasion, Tests
from wardsim_plugins.interfaces import ResultView

from wardsim_world.entities import Case, Patient, Person, Request, Result, StepState

if TYPE_CHECKING:
    from wardsim_world.world import World

DAY = 86400.0
E_ROUND, E_DUE = "results.round", "results.due"
E_LOOKS, E_LOOK = "results.looks", "results.look"
E_TELEPHONE, E_PASS_ON, E_ANSWER = "results.telephone", "results.pass_on", "results.answer"
#: Flags that make a result critical.
CRITICAL = ("LL", "HH")
#: A result still to be dealt with.
UNSEEN = ("back",)


class Results:
    def __init__(self, world: World) -> None:
        self.world = world
        self.units: dict[str, Tests] = {
            unit: definition.tests
            for unit, definition in sorted(world.units.items())
            if definition.tests is not None
        }
        #: What giving what was ordered on a result does, in each unit.
        self.effects: dict[str, set[str]] = {
            unit: {
                effect
                for chain in world.units[unit].chains
                for step in chain.steps
                if step.treats_result
                for effect in step.effects
            }
            for unit in self.units
        }
        #: Told when someone outside had a person told of something: the origin, how it ended.
        self.told_listeners: list[Any] = []
        for kind, handler in (
            (E_ROUND, self._on_round),
            (E_DUE, self._on_due),
            (E_LOOKS, self._on_looks),
            (E_LOOK, self._on_look),
            (E_TELEPHONE, self._on_telephone),
            (E_PASS_ON, self._on_pass_on),
            (E_ANSWER, self._on_answer),
        ):
            world.clock.register_handler(kind, handler)

    @property
    def on(self) -> bool:
        return bool(self.units)

    def start(self) -> None:
        for unit, tests in self.units.items():
            for occasion in tests.occasions:
                if occasion.at is not None:
                    self._next(E_ROUND, occasion.at, {"unit": unit, "occasion": occasion.occasion})
            self._next(E_LOOKS, tests.looks, {"unit": unit})

    def _next(self, event: str, hours: str, payload: dict[str, Any]) -> None:
        w = self.world
        _, start, _ = w.params.hours(hours[6:])
        wait = (start - w.calendar.second_of_day(w.clock.now)) % DAY
        w.clock.schedule_event(wait or DAY, event, payload)

    # ------------------------------------------------------------------ small helpers

    def _get(self, result_id: str) -> Result | None:
        return self.world.truth.get(Result, result_id)

    def _of(self, patient_id: str) -> list[Result]:
        found = self.world.truth.query(Result, subject=patient_id)
        return sorted(found, key=lambda r: r.number)

    def _here(self, patient_id: str) -> tuple[Patient, str, Tests] | None:
        """The patient, the unit they are in and its tests, if they are in one that has them."""
        patient = self.world.truth.get(Patient, patient_id)
        if patient is None or patient.status != "in_care" or patient.unit not in self.units:
            return None
        return patient, patient.unit, self.units[patient.unit]

    def _case(self, patient_id: str, unit: str) -> Case:
        """The patient's stay here, which what is written is written for."""
        w = self.world
        cases = sorted(
            w.truth.query(Case, subject=patient_id, unit=unit, status="active"),
            key=lambda c: (not w.chain(unit, c.chain).patient_comes, c.started, c.id),
        )
        return cases[0] if cases else Case(f"case/{patient_id}/0", unit=unit, subject=patient_id)

    def _occasion(self, tests: Tests, name: str) -> TestOccasion | None:
        return next((o for o in tests.occasions if o.occasion == name), None)

    def _view(self, result: Result) -> ResultView:
        going_on = set(self._going_on(result.subject)) - self._in_hand(result.subject)
        return ResultView(
            result.id,
            result.subject,
            critical=result.critical,
            flagged=bool(result.flags),
            trouble=bool(going_on & set(result.shows)),
            told=result.told,
        )

    def _going_on(self, patient_id: str) -> list[str]:
        patient = self.world.truth.get(Patient, patient_id)
        return self.world.states.active(patient) if patient is not None else []

    def _in_hand(self, patient_id: str) -> set[str]:
        """What is going wrong and is being treated now: a result that shows it calls for nothing
        more until that wears off."""
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None:
            return set()
        now = w.clock.now
        return {e.kind for e in w.states.state_of(patient).episodes if e.held_at(now)}

    def _write(self, template: str | None, result: Result, unit: str, **more: Any) -> None:
        if not template or template not in self.world.units[unit].templates:
            return
        said = {f"reading:{k}": v for k, v in result.values.items()}
        said.update({f"flag:{k}": v for k, v in result.flags.items()})
        said.update({f"unflagged:{k}": "yes" for k in result.values if k not in result.flags})
        patient = self.world.truth.get(Patient, result.subject)
        self.world._document(
            template,
            self._case(result.subject, unit),
            result=result.id,
            occasion=result.occasion,
            taken_at=result.taken,
            back_at=result.back,
            critical="yes" if result.critical else None,
            said=", ".join(
                f"{name.replace('-', ' ')} {value}"
                for name, value in sorted(result.values.items())
                if result.flags.get(name) in CRITICAL
            )
            or None,
            responsible=patient.team_member if patient is not None else None,
            **said,
            **more,
        )

    def _responsible(self, patient_id: str, unit: str, tests: Tests) -> str | None:
        return self.world.knowledge.holder(self._case(patient_id, unit), tests.acts)[0]

    def _carer(self, patient_id: str, unit: str, role: str) -> str | None:
        cases = self.world.truth.query(Case, subject=patient_id, unit=unit, status="active")
        for case in sorted(cases, key=lambda c: c.id):
            carer = case.carers.get(role)
            if carer:
                return carer
        return self.world.knowledge.holder(self._case(patient_id, unit), role)[0]

    # ------------------------------------------------------------------ asked and taken

    def step_finished(self, state: StepState, step: Step, case: Case) -> None:
        """A step of a patient's has finished: whatever it does with tests."""
        if case.subject_kind != "patient":
            return
        if step.collects:
            self._collected(case)
        if step.sees_results:
            if step.effects and case.unit in self.units:
                self.world.note(
                    "visited",
                    subject=case.subject,
                    unit=case.unit,
                    step=state.id,
                    trouble=self._treatable(case, step),
                )
            self._seen(state, step, case)
        if step.treats_result:
            self._given(case)
        if step.speaks:
            self._spoken(state, case)
        tests = self.units.get(case.unit)
        if step.asks_tests and tests is not None:
            by = self._worker(state, step, tests.acts)
            self._ask_for(case.subject, case.unit, step.asks_tests, by)

    @staticmethod
    def _worker(state: StepState, step: Step, role: str) -> str | None:
        return dict(zip(step.who, state.workers, strict=False)).get(role)

    def _on_round(self, payload: dict[str, Any]) -> None:
        """A daily occasion's hours begin: each patient here is due at a moment within them."""
        w = self.world
        unit, name = str(payload["unit"]), str(payload["occasion"])
        occasion = self._occasion(self.units[unit], name)
        assert occasion is not None and occasion.at is not None
        self._next(E_ROUND, occasion.at, payload)
        _, start, end = w.params.hours(occasion.at[6:])
        day = int((w.clock.now + w.calendar.second_of_day(0.0)) // DAY)
        share = w.params.fixed(occasion.share[6:])
        for patient in sorted(w.truth.query(Patient, unit=unit), key=lambda p: p.id):
            if patient.status != "in_care" or not self._lies(patient.id, unit):
                continue
            if w.rng.uniform("test", patient.id, name, day) >= share:
                continue
            within = ((end - start) % DAY) * w.rng.uniform("test-at", patient.id, name, day)
            w.clock.schedule_event(
                within, E_DUE, {"patient": patient.id, "occasion": name, "which": day}
            )

    def _lies(self, patient_id: str, unit: str) -> bool:
        """Whether they have a place here still, though they be somewhere else for now."""
        w = self.world
        return any(
            w.chain(unit, c.chain).patient_comes and c.held
            for c in w.truth.query(Case, subject=patient_id, unit=unit, status="active")
        )

    def _still_lies(self, patient_id: str, unit: str) -> bool:
        patient = self.world.truth.get(Patient, patient_id)
        return patient is not None and patient.status == "in_care" and self._lies(patient_id, unit)

    def _ask_for(self, patient_id: str, unit: str, name: str, by: str | None) -> None:
        """An occasion a step asks for: now, or, with a time to come, meant by whoever asked."""
        w = self.world
        occasion = self._occasion(self.units[unit], name)
        if occasion is None:
            return
        which = 1 + sum(1 for r in self._of(patient_id) if r.occasion == name)
        if w.rng.uniform("test", patient_id, name, which) >= w.params.fixed(occasion.share[6:]):
            return
        after = (
            w.params.duration(occasion.after[6:], "test-after", patient_id, name, which)
            if occasion.after
            else 0.0
        )
        if not occasion.remembered:
            payload = {"patient": patient_id, "occasion": name, "which": which, "by": by}
            w.clock.schedule_event(after, E_DUE, payload)
            return
        result = self._new(patient_id, unit, name, which, "meant", by)
        w.note(
            "test_meant", subject=patient_id, unit=unit, result=result.id, person=by, after=after
        )
        w.clock.schedule_event(after, E_DUE, {"patient": patient_id, "result": result.id})

    def _new(
        self, patient_id: str, unit: str, name: str, which: int, status: str, by: str | None
    ) -> Result:
        w = self.world
        number = w._next_number(Result, patient_id)
        result = Result(
            f"result/{patient_id}/{number}",
            subject=patient_id,
            unit=unit,
            number=number,
            occasion=name,
            which=which,
            status=status,
            holder=by,
            asked=w.clock.now,
        )
        w._create(result)
        return result

    def _on_due(self, payload: dict[str, Any]) -> None:
        w = self.world
        here = self._here(str(payload["patient"]))
        meant = self._get(str(payload["result"])) if payload.get("result") else None
        if meant is not None and meant.status != "meant":
            return
        if here is None:
            if meant is not None:
                self._lapse(meant, "left the unit")
            return
        patient, unit, tests = here
        if meant is None:
            name, which = str(payload["occasion"]), int(payload["which"])
            meant = self._new(patient.id, unit, name, which, "asked", payload.get("by"))
        else:
            w._set(meant, status="asked", unit=unit)
            meant = w.truth.require(Result, meant.id)
        occasion = self._occasion(tests, meant.occasion)
        if occasion is None:
            self._lapse(meant, "not a test of this unit")
            return
        w.note(
            "test_asked",
            subject=patient.id,
            unit=unit,
            result=meant.id,
            occasion=meant.occasion,
            person=meant.holder,
        )
        self._write(occasion.asked_as, meant, unit)
        self._work(meant, tests.taken_by, patient.id, unit)

    def _work(self, result: Result, service: str, patient_id: str, unit: str, **terms: Any) -> str:
        """Work asked for about a result; its request names the result."""
        w = self.world
        if not w._units_offering(service, patient_id) and service not in w._stand_ins:
            return ""
        request = w.request_service(service, "patient", patient_id, from_unit=unit)
        w._set(w.truth.require(Request, request), terms={"result": result.id, **terms})
        w._set(w.truth.require(Result, result.id), work=request)
        return request

    def _asked_by(self, case: Case) -> Result | None:
        request = self.world.truth.get(Request, case.request) if case.request else None
        about = request.terms.get("result") if request is not None else None
        return self._get(str(about)) if about else None

    def _collected(self, case: Case) -> None:
        """The specimen is taken: what it will show is settled now."""
        w = self.world
        result = self._asked_by(case)
        patient = w.truth.get(Patient, case.subject)
        tests = self.units.get(case.unit)
        if result is None or result.status != "asked" or patient is None or tests is None:
            return
        occasion = self._occasion(tests, result.occasion)
        assert occasion is not None
        limits = {limit.reading: limit for limit in tests.limits}
        now = w.clock.now
        luck = f"{result.occasion}-{result.which}"
        values = {n: w.readings.read(patient, n, now, luck) for n in occasion.readings}
        flags = {n: f for n, v in values.items() if (f := limits[n].flag(v))}
        shows = self._shown(patient, case.unit, flags, now)
        w._set(
            result,
            status="taken",
            taken=now,
            values=values,
            flags=flags,
            critical=any(f in CRITICAL for f in flags.values()),
            shows=shows,
        )
        w.note("test_taken", subject=patient.id, unit=case.unit, result=result.id)
        self._work(result, tests.examined_by, patient.id, case.unit)

    def _shown(
        self, patient: Patient, unit: str, flags: dict[str, str], at: float
    ) -> tuple[str, ...]:
        """What is going wrong now that a flagged reading shows: an episode that has moved it the
        way it is flagged, by more than twice its ordinary variation, and that what is ordered on
        a result can do something about (one that settles by itself calls for nothing, nor does
        one being treated already)."""
        w = self.world
        able, in_hand = self.effects[unit], self._in_hand(patient.id)
        found: set[str] = set()
        for name, flag in flags.items():
            sign = 1.0 if flag.startswith("H") else -1.0
            for kind, moved in w.readings.moved_by(patient, name, at).items():
                if kind in in_hand or not able & set(w.states.by_kind[kind].responds):
                    continue
                if moved * sign > 0 and abs(moved) >= 2 * w.readings.ordinary(patient, name):
                    found.add(kind)
        return tuple(sorted(found))

    # ------------------------------------------------------------------ back

    def examined(self, request: Request) -> None:
        """A request is over: if it was the examining of a specimen, the result is back."""
        if not self.units or not request.terms.get("result"):
            return
        w = self.world
        result = self._get(str(request.terms["result"]))
        tests = self.units.get(result.unit) if result is not None else None
        if result is None or tests is None or result.work != request.id:
            return
        if result.status == "asked" and (request.outcome or "").startswith("cancelled"):
            self._lapse(result, "never taken")
        if result.status != "taken" or request.service != tests.examined_by:
            return
        now = w.clock.now
        w._set(result, status="back", back=now, work=None)
        result = w.truth.require(Result, result.id)
        w.note(
            "result_back",
            subject=result.subject,
            unit=result.unit,
            result=result.id,
            occasion=result.occasion,
            taken=result.taken,
            values=dict(result.values),
            flags=dict(result.flags),
            critical=result.critical,
            shows=list(result.shows),
        )
        occasion = self._occasion(tests, result.occasion)
        self._write(occasion.back_as if occasion else None, result, result.unit)
        for older in self._of(result.subject):
            if older.status in UNSEEN and older.id != result.id and older.flags:
                if set(older.flags) <= set(result.values) and (older.taken or 0) <= (
                    result.taken or 0
                ):
                    self._lapse(older, "a later result is back", then=result)
        if not result.flags:
            w._set(result, status="unremarkable")
            return
        if self._here(result.subject) is None and not self._still_lies(result.subject, result.unit):
            self._lapse(result, "left the unit")
            return
        w._set(result, listed=True)
        self._write(tests.to_see_as, result, result.unit)
        view = self._view(result)
        if result.critical:
            after = w.plugins.following_up.telephoned_after(view, w.rng)
            if after is not None:
                w.clock.schedule_event(after, E_TELEPHONE, {"result": result.id})
        if result.holder is not None:
            # Someone is waiting for it: they look when they can, whatever the hour.
            after = w.plugins.following_up.answered_after(view, w.rng)
            w.clock.schedule_event(after, E_LOOK, {"result": result.id, "holder": result.holder})
        elif w._until_open(tests.looks[6:], now) <= 0:
            after = w.plugins.following_up.looked_at_after(view, w.rng)
            if after is not None:
                w.clock.schedule_event(after, E_LOOK, {"result": result.id})

    def _lapse(self, result: Result, why: str, then: Result | None = None) -> None:
        """It is no longer there to be dealt with."""
        w = self.world
        result = w.truth.require(Result, result.id)
        was, work = result.status, result.work
        told = was in UNSEEN and result.flags and result.listed
        w._set(result, status="lapsed", work=None)
        w.note(
            "result_lapsed",
            subject=result.subject,
            unit=result.unit,
            result=result.id,
            was=was,
            why=why,
            **({"later": then.id} if then else {}),
        )
        if told:
            self._write(self.units[result.unit].lapsed_as, result, result.unit, why=why)
        if work and not any(r.work == work for r in self._of(result.subject)):
            w.end_unstarted(work, "cancelled:No longer needed.")

    # ------------------------------------------------------------------ telling

    def _on_telephone(self, payload: dict[str, Any]) -> None:
        w = self.world
        result = self._get(str(payload["result"]))
        here = self._here(result.subject) if result is not None else None
        if result is None or here is None or result.status not in UNSEEN:
            return
        patient, unit, tests = here
        carer = self._carer(patient.id, unit, tests.told)
        person = w.truth.get(Person, carer) if carer else None
        if person is not None:
            w.attention.receive(person, patient.id, 1, direct=False, what="result", about=result.id)
        w._set(result, carer=carer)
        result = w.truth.require(Result, result.id)
        w.note("result_telephoned", subject=patient.id, unit=unit, result=result.id, person=carer)
        self._write(tests.telephoned_as, result, unit, author=carer)
        after = w.plugins.following_up.passed_on_after(self._view(result), w.rng)
        w.clock.schedule_event(after, E_PASS_ON, {"result": result.id})

    def _on_pass_on(self, payload: dict[str, Any]) -> None:
        """Whoever cares for the patient tells whoever is responsible for them."""
        w = self.world
        result = self._get(str(payload["result"]))
        here = self._here(result.subject) if result is not None else None
        if result is None or here is None or result.status not in UNSEEN or result.work:
            return
        patient, unit, tests = here
        carer = self._carer(patient.id, unit, tests.told)
        if result.carer and carer != result.carer:
            # The patient has passed to someone else since: they know it is still to be done, or
            # they do not.
            how = "handover" if result.unit == unit else "move"
            if carer is None or not w.plugins.knowing.passes(
                f"telephoned-{result.number}", patient.id, result.carer, carer, how, w.rng
            ):
                w.note(
                    "result_lost",
                    subject=patient.id,
                    unit=unit,
                    result=result.id,
                    person=carer,
                    giver=result.carer,
                    how=how,
                    what="to tell",
                )
                return
            w._set(result, carer=carer)
        actual, before = w.knowledge.holder(self._case(patient.id, unit), tests.acts)
        view = self._view(w.truth.require(Result, result.id))
        w._set(w.truth.require(Result, result.id), told=result.told + 1)
        if actual is None:
            self._again(result.id)
            return
        to = (
            w.plugins.knowing.believed(actual, before, patient.id, w.rng)
            if result.told == 0
            else actual
        )
        direct = w.plugins.following_up.directly(view)
        w.note(
            "result_told",
            subject=patient.id,
            unit=unit,
            result=result.id,
            person=to,
            responsible=actual,
            by=carer,
            how="direct" if direct else "message",
            time=result.told + 1,
        )
        if direct:
            w.attention.contact(
                carer, to, {"what": "result", "subject": patient.id, "result": result.id}
            )
            return
        after = w.plugins.following_up.answered_after(view, w.rng)
        w.clock.schedule_event(after, E_ANSWER, {"result": result.id, "person": to})

    def _again(self, result_id: str) -> None:
        w = self.world
        result = w.truth.require(Result, result_id)
        after = w.plugins.following_up.again_after(self._view(result), w.rng)
        if after is not None:
            w.clock.schedule_event(after, E_PASS_ON, {"result": result_id})

    def _on_answer(self, payload: dict[str, Any]) -> None:
        """Someone gets to a message about a patient: the carer's, or one from outside."""
        w = self.world
        person = w.truth.get(Person, str(payload["person"]))
        origin = payload.get("origin")
        result = self._get(str(payload["result"])) if payload.get("result") else None
        subject = result.subject if result is not None else str(payload.get("subject", ""))
        there = person is not None and person.on_shift and person.status != "absent"
        if not there or person is None:
            w.note("not_there", subject=subject, person=payload["person"], what="result")
            if origin:
                self._answered(str(origin), "rejected", "They went off duty before reading it.")
            elif result is not None and result.status in UNSEEN:
                self._again(result.id)
            return
        about = result.id if result is not None else str(origin)
        acted = w.attention.receive(person, subject, 1, direct=False, what="result", about=about)
        if origin:
            self._answered(str(origin), "completed", None)
        self._heard(person, subject, result, acted, direct=False, outside=bool(origin))

    def _answered(self, origin: str, status: str, why: str | None) -> None:
        for listener in self.told_listeners:
            listener(origin, status, why)

    def contacted(self, payload: dict[str, Any], person: Person, acted: bool) -> None:
        """Someone was spoken to about a patient."""
        result = self._get(str(payload["result"])) if payload.get("result") else None
        self._heard(
            person,
            str(payload["subject"]),
            result,
            acted,
            direct=True,
            outside=bool(payload.get("outside")),
        )

    def _heard(
        self,
        person: Person,
        subject: str,
        result: Result | None,
        acted: bool,
        *,
        direct: bool,
        outside: bool,
    ) -> None:
        """What someone told of a patient does: they take it on, or leave it."""
        w = self.world
        here = self._here(subject)
        if here is None:
            return
        patient, unit, tests = here
        waiting = [r for r in self._of(subject) if r.status in UNSEEN]
        about = result or (waiting[-1] if waiting else None)
        if about is not None and about.status not in UNSEEN:
            return  # seen meanwhile
        view = (
            self._view(about)
            if about is not None
            else ResultView(f"told/{subject}/{int(w.clock.now)}", subject)
        )
        mine = person.id == self._responsible(subject, unit, tests)
        heeds = (
            acted and mine and w.plugins.following_up.heeds(w._view(person), view, direct, w.rng)
        )
        w.note(
            "told_of_patient",
            subject=subject,
            unit=unit,
            person=person.id,
            result=about.id if about else None,
            how="direct" if direct else "message",
            outside=outside,
            responsible=mine,
            taken_on=heeds,
        )
        if heeds and about is not None:
            for each in waiting:
                self._aware(each, person.id, unit, tests, "told")
        elif heeds:
            self._come_and_see(patient, unit, tests)
        elif about is not None and not outside:
            self._again(about.id)

    def _come_and_see(self, patient: Patient, unit: str, tests: Tests) -> None:
        """Told of a patient with no result waiting: they come if the last score asks for it."""
        w = self.world
        calls = w.units[unit].calls
        last = float((patient.clinical.get("last") or {}).get("score", 0.0))
        if (
            tests.review_service is None
            or calls is None
            or calls.review is None
            or last < calls.review.level
            or patient.clinical.get("reviewing")
            or w.already_asked(tests.review_service, patient.id)
        ):
            return
        self.asked_outside(tests.review_service, patient.id)
        w.request_service(tests.review_service, "patient", patient.id, from_unit=unit)

    # ------------------------------------------------------------------ looking

    def _on_looks(self, payload: dict[str, Any]) -> None:
        """The hours results are looked at begin: whoever is responsible goes through them."""
        w = self.world
        unit = str(payload["unit"])
        self._next(E_LOOKS, self.units[unit].looks, payload)
        day = int((w.clock.now + w.calendar.second_of_day(0.0)) // DAY)
        for result in sorted(w.truth.query(Result, status="back"), key=lambda r: r.id):
            here = self._here(result.subject)
            if result.work or here is None or here[1] != unit:
                continue
            if w.plugins.following_up.found(self._view(result), day, w.rng):
                self._look(result, None)

    def _on_look(self, payload: dict[str, Any]) -> None:
        result = self._get(str(payload["result"]))
        if result is None or result.status not in UNSEEN or result.work:
            return
        self._look(result, payload.get("holder"))

    def _look(self, result: Result, holder: str | None) -> None:
        here = self._here(result.subject)
        if here is None:
            return
        patient, unit, tests = here
        person = self._responsible(patient.id, unit, tests)
        if person is None or (holder is not None and result.holder != person):
            return
        self._aware(result, person, unit, tests, "awaited" if holder else "looked")

    def _aware(self, result: Result, person: str, unit: str, tests: Tests, how: str) -> None:
        """They know it is there, and it is on their list."""
        w = self.world
        result = w.truth.require(Result, result.id)
        if result.status not in UNSEEN or result.work:
            return
        w._set(result, holder=person)
        w.note(
            "result_on_list",
            subject=result.subject,
            unit=unit,
            result=result.id,
            person=person,
            how=how,
        )
        pressing = "critical" if result.critical else ""
        for request in w.truth.query(Request, subject=result.subject):
            if request.service == tests.seen_by and request.status != "done":
                w._set(w.truth.require(Result, result.id), work=request.id)
                if pressing and not request.terms.get("pressing"):
                    w._set(request, terms={**request.terms, "pressing": pressing})
                    w._dispatch(unit)
                return
        self._work(result, tests.seen_by, result.subject, unit, pressing=pressing)

    # ------------------------------------------------------------------ seen and acted on

    def _seen(self, state: StepState, step: Step, case: Case) -> None:
        """Whoever did the step has now seen every result of the patient's that is back."""
        w = self.world
        here = self._here(case.subject)
        if here is None:
            return
        patient, unit, tests = here
        person = self._worker(state, step, tests.acts) or (
            state.workers[0] if state.workers else None
        )
        ordered: list[Result] = []
        open_work = set()
        for result in self._of(patient.id):
            if result.status not in UNSEEN:
                continue
            view = self._view(result)
            acts = w.plugins.following_up.acts(view, w.rng)
            if result.work and result.work != case.request:
                open_work.add(result.work)
            w._set(result, status="seen", seen=w.clock.now, holder=None, work=None)
            result = w.truth.require(Result, result.id)
            w.note(
                "result_seen",
                subject=patient.id,
                unit=unit,
                result=result.id,
                person=person,
                during=case.service,
                step=state.id,
                acts=acts,
                trouble=view.trouble,
            )
            decided = {"decided_to_treat": "yes"} if acts else {"decided_not_to": "yes"}
            self._write(tests.seen_as, result, unit, author=person, **decided)
            if acts:
                ordered.append(result)
        for work in sorted(open_work):
            w.end_unstarted(work, "cancelled:Seen already.")
        if ordered:
            urgent = "critical" if any(r.critical for r in ordered) else ""
            self._work(
                ordered[0],
                tests.given_by,
                patient.id,
                unit,
                pressing=urgent,
                results=[r.id for r in ordered],
                by=person,
            )

    def shows_trouble(self, case: Case) -> bool:
        """Whether what a treatment was ordered on is something going wrong: a treatment ordered
        on a result that shows nothing changes nothing."""
        request = self.world.truth.get(Request, case.request) if case.request else None
        ids = request.terms.get("results", []) if request is not None else []
        found = [r for r in (self._get(str(i)) for i in ids) if r is not None]
        return any(r.shows for r in found)

    def _given(self, case: Case) -> None:
        """What was ordered on a result has been given."""
        w = self.world
        request = w.truth.get(Request, case.request) if case.request else None
        if request is None:
            return
        for result_id in request.terms.get("results", []):
            result = self._get(str(result_id))
            if result is not None:
                w._set(result, status="acted", acted=w.clock.now, work=None)
                w.note("result_acted_on", subject=case.subject, unit=case.unit, result=result.id)
        tests = self.units.get(case.unit)
        if tests is not None and tests.again:
            self._ask_for(case.subject, case.unit, tests.again, request.terms.get("by"))

    # ------------------------------------------------------------------ passing on

    def passed(self, patient_id: str, giver: str | None, taker: str) -> None:
        """A patient passes from one person responsible to another: what the first had taken on,
        was waiting for or meant to do passes too, or is lost."""
        here = self._here(patient_id) if self.units else None
        if here is None:
            return
        w = self.world
        _, unit, tests = here
        said: list[str] = []
        for result in self._of(patient_id):
            held = result.status in ("meant", "asked", "taken", "back") and result.holder
            if held and held == giver and giver:
                what = {"meant": "to do", "back": "to act on"}.get(result.status, "awaited")
                passes = w.plugins.knowing.passes(
                    f"result-{result.number}", patient_id, giver, taker, "sign-out", w.rng
                )
                w.note(
                    "result_passed_on" if passes else "result_lost",
                    subject=patient_id,
                    unit=unit,
                    result=result.id,
                    person=taker,
                    giver=giver,
                    how="sign-out",
                    what=what,
                )
                if passes:
                    w._set(result, holder=taker)
                    said.append(self._words(result, what))
                else:
                    work = result.work if result.status == "back" else None
                    w._set(
                        result,
                        holder=None,
                        status="lost" if result.status == "meant" else result.status,
                        work=None if work else result.work,
                    )
                    if work and not any(r.work == work for r in self._of(patient_id)):
                        if not w.end_unstarted(work, "cancelled:Not passed on."):
                            w._set(w.truth.require(Result, result.id), work=work, holder=giver)
            result = w.truth.require(Result, result.id)
            if result.status in UNSEEN and result.flags:
                self._write(tests.to_see_as, result, unit)  # whose it is now
        if tests.signed_out_as:
            w._document(
                tests.signed_out_as,
                self._case(patient_id, unit),
                author=giver,
                taker=taker,
                moment=int(w.clock.now),
                to_do="; ".join(said) or "Nothing to do.",
            )

    @staticmethod
    def _words(result: Result, what: str) -> str:
        names = ", ".join(sorted(result.flags) or sorted(result.values)) or result.occasion
        return f"Result {what}: {names}"

    # ------------------------------------------------------------------ leaving

    def moved(self, patient_id: str) -> None:
        """The patient is somewhere else, or gone: what was to be done where they were is not,
        and a result still unseen is on someone's list where they are now, or nobody's."""
        if not self.units:
            return
        w = self.world
        here = self._here(patient_id)
        for result in self._of(patient_id):
            if here is not None and result.unit == here[1]:
                continue
            if here is None and self._still_lies(patient_id, result.unit):
                continue  # away for something, and expected back
            if result.status in ("meant", "asked", "back"):
                work, listed = result.work, result.status == "back" and result.work is not None
                if here is None or result.status == "asked":
                    self._lapse(result, "left the unit")
                    continue
                w._set(result, unit=here[1], work=None)
                if work:
                    w.end_unstarted(work, "cancelled:The patient left the unit.")
                if listed and result.holder:
                    self._aware(
                        w.truth.require(Result, result.id), result.holder, here[1], here[2], "moved"
                    )
            elif result.status == "seen" and result.work:
                w.end_unstarted(result.work, "cancelled:The patient left the unit.")
                w._set(w.truth.require(Result, result.id), work=None)

    # ------------------------------------------------------------------ from outside

    def tells(self, service: str) -> bool:
        return any(t.tell_service == service for t in self.units.values())

    def tell(self, person_id: str | None, subject: str, origin: str) -> str | None:
        """Someone outside has a named person told of a patient: why not, or ``None`` and it is on
        its way. Whether they are the one responsible is not said."""
        w = self.world
        person = w.truth.get(Person, person_id) if person_id else None
        if person is None:
            return "It names nobody to tell."
        if self._here(subject) is None:
            return "The patient is not on a unit where this is done."
        if not person.on_shift or person.status == "absent":
            return "They are not on duty."
        w.note("told_from_outside", subject=subject, person=person.id, origin=origin)
        view = ResultView(origin, subject)
        after = w.plugins.following_up.answered_after(view, w.rng)
        w.clock.schedule_event(
            after, E_ANSWER, {"subject": subject, "person": person.id, "origin": origin}
        )
        return None

    def _spoken(self, state: StepState, case: Case) -> None:
        """Whoever cares for the patient goes to whoever is responsible, in person."""
        here = self._here(case.subject)
        if here is None:
            return
        patient, unit, tests = here
        to = self._responsible(patient.id, unit, tests)
        if to is None:
            return
        payload = {"what": "result", "subject": patient.id, "outside": True}
        self.world.attention.contact(state.workers[0] if state.workers else None, to, payload)

    def _treatable(self, case: Case, step: Step) -> list[str]:
        """What is going wrong with the patient that the step's effects can do something about."""
        does, states = set(step.effects), self.world.states
        return [
            kind
            for kind in self._going_on(case.subject)
            if does & set(states.by_kind[kind].responds)
        ]

    def said_of(self, case: Case, step: Step) -> dict[str, Any]:
        """What the record is told besides of a visit by whoever deals with results: who asked
        for it, when someone outside did, and whether they ordered anything."""
        if case.unit not in self.units or not step.sees_results:
            return {}
        w = self.world
        request = w.truth.get(Request, case.request) if case.request else None
        said: dict[str, Any] = {}
        if request is not None and request.terms.get("asker"):
            said["origin"] = request.origin
        if step.effects:
            said["decided_to_treat" if self._treatable(case, step) else "decided_not_to"] = "yes"
        return said

    def answers_instead(self, service: str, subject: str) -> str | None:
        """Asked from outside to come to a patient, the one asked may answer without coming: they
        saw them a short while ago and they are no worse. Why, or ``None``."""
        w = self.world
        here = self._here(subject)
        if here is None:
            return None
        patient, unit, tests = here
        offers = [d for _, d in w._units_offering(service, subject)]
        if not any(d.may_answer for d in offers):
            return None
        seen = patient.clinical.get("attended") or {}
        last = patient.clinical.get("last") or {}
        ago = w.clock.now - float(seen.get("at", -1e12))
        plugin = w.plugins.following_up
        if ago > plugin.seen_within() or float(last.get("score", 0)) > float(seen.get("score", -1)):
            return None
        if any(r.status in UNSEEN and r.flags for r in self._of(subject)):
            return None  # something new to look at
        if not plugin.answers_instead(subject, int(float(seen["at"])), w.rng):
            return None
        who = self._responsible(subject, unit, tests)
        person = w.truth.get(Person, who) if who else None
        if person is not None:
            w.attention.receive(person, subject, 1, direct=False, what="result", about=service)
        w.note("answered_without_coming", subject=subject, unit=unit, person=who, seen_ago=ago)
        return f"Answered without coming: seen {round(ago / 60)} minutes ago and no worse since."

    def asked_outside(self, service: str, subject: str) -> None:
        """A review asked for from outside stands for the hospital's own while it is open."""
        w = self.world
        here = self._here(subject)
        if here is None:
            return
        patient, unit, _ = here
        calls = w.units[unit].calls
        if calls is not None and calls.review is not None and calls.review.service == service:
            if not patient.clinical.get("reviewing"):
                w.states._store(patient, reviewing={"since": w.clock.now, "unit": unit})

    def not_done(self, request: Request) -> None:
        """A review asked for from outside ended without being done: the hospital may ask again."""
        w = self.world
        if not self.units or not (request.outcome or "").startswith(("cancelled", "refused")):
            return
        patient = w.truth.get(Patient, request.subject)
        reviewing = patient.clinical.get("reviewing") if patient is not None else None
        calls = w.units[reviewing["unit"]].calls if reviewing else None
        if calls is not None and calls.review and calls.review.service == request.service:
            w.states._store(patient, reviewing=None)
