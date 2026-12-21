# SPDX-License-Identifier: Apache-2.0
"""What is so, what is recorded, and who knows it (part 2.5, M5).

A *fact* about a patient, declared by content, becomes true when the patient reaches a named point
in a unit. It is recorded by a step that names it, or else when the knowing plug-in says (late, or
never). Each person knows it only once they were there when it became true, were told, or read it
from the record. A step may wait until someone of a role knows a fact; whoever does it must know.

Work changes hands — at a shift's handover, when a team's patients pass to cover, when a step is
taken over part-way — and each fact the giver knows passes, or is lost, by the plug-in. A step may
tell a fact to whoever the sender believes holds a role for the patient; that belief can be out of
date, the person may be away, and something sent to several may be left by each to the others.

Who knows what is in the truth only: nothing here writes to the record except a fact's own
template, written when it is recorded.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Fact, Step

from wardsim_world.entities import Booking, Case, Patient, Person, StepState

if TYPE_CHECKING:
    from wardsim_world.world import World

E_FACT_RECORD = "fact.record"
E_FACT_READ = "fact.read"


def key(subject: str, fact: str) -> str:
    return f"{subject}|{fact}"


class Knowledge:
    """Facts, their records, and each person's knowledge of them."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.facts: dict[tuple[str, str], list[Fact]] = {}
        self.templates: dict[str, str] = {}
        for unit_id, definition in world.units.items():
            for fact in definition.facts:
                self.facts.setdefault((unit_id, fact.becomes_true[6:]), []).append(fact)
        self.on = bool(self.facts) or any(
            step.needs_known or step.tells or step.records
            for definition in world.units.values()
            for chain in definition.chains
            for step in chain.steps
        )
        world.clock.register_handler(E_FACT_RECORD, self._on_record)
        world.clock.register_handler(E_FACT_READ, self._on_read)

    # --------------------------------------------------------------- becoming true

    def reached(self, point: str, case: Case, step_id: str) -> None:
        """A subject reached a point: facts that become true there become true."""
        if not self.facts:
            return
        w = self.world
        for fact in self.facts.get((case.unit, point), ()):
            patient = w.truth.get(Patient, case.subject)
            if patient is None or fact.fact in patient.facts:
                continue
            w._set(patient, facts={**patient.facts, fact.fact: {"true": w.clock.now}})
            w.note("fact_true", subject=case.subject, fact=fact.fact, unit=case.unit, step=step_id)
            state = w.truth.get(StepState, step_id)
            if fact.known_by_present and state is not None:
                for person in state.workers:
                    self.learn(person, case.subject, fact.fact, "present")
            if fact.documents_as:
                self.templates[fact.fact] = fact.documents_as
            if self._a_step_records(case, fact.fact):
                continue  # a step someone must do records it
            after = w.plugins.knowing.recorded_after(fact.fact, case.subject, w.rng)
            if after is None:
                w.note("fact_unrecorded", subject=case.subject, fact=fact.fact, unit=case.unit)
                continue
            w.clock.schedule_event(
                after,
                E_FACT_RECORD,
                {"subject": case.subject, "fact": fact.fact, "case": case.id},
            )

    def _a_step_records(self, case: Case, fact: str) -> bool:
        chain = self.world.chain(case.unit, case.chain)
        return any(fact in s.records for s in chain.steps)

    # ------------------------------------------------------------------ recording

    def step_finished(self, state: StepState, step: Step, case: Case) -> None:
        if not self.on:
            return
        for fact in step.records:
            self.record(case.subject, fact, by=state.workers[0] if state.workers else "", case=case)
        for tell in step.tells:
            self.tell(case, tell.fact, tell.to, state, direct=tell.by == "direct")

    def _on_record(self, payload: dict[str, Any]) -> None:
        case = self.world.truth.get(Case, str(payload["case"]))
        self.record(str(payload["subject"]), str(payload["fact"]), by="", case=case)

    def record(self, subject: str, fact: str, *, by: str, case: Case | None) -> None:
        w = self.world
        patient = w.truth.get(Patient, subject)
        if patient is None:
            return
        state = patient.facts.get(fact)
        if state is None or state.get("recorded") is not None:
            return  # not true yet, or recorded already
        w._set(patient, facts={**patient.facts, fact: {**state, "recorded": w.clock.now}})
        w.note("fact_recorded", subject=subject, fact=fact, person=by or None)
        template = self.templates.get(fact) or self._template_of(fact)
        if template and case is not None:
            w._document(template, case, fact=fact, author=by)
        # In order: a set's order follows the process's string-hash seed, and the order units
        # are dispatched in is the order work starts (CHANGES_NEEDED 33.15).
        for unit in sorted(self._units_of(subject)):
            w._dispatch(unit)

    def _template_of(self, fact: str) -> str | None:
        for facts in self.facts.values():
            for spec in facts:
                if spec.fact == fact and spec.documents_as:
                    return spec.documents_as
        return None

    def recorded(self, subject: str, fact: str) -> bool:
        patient = self.world.truth.get(Patient, subject)
        state = patient.facts.get(fact) if patient is not None else None
        return state is not None and state.get("recorded") is not None

    # ------------------------------------------------------------------- knowing

    def knows(self, person: Person, subject: str, fact: str) -> bool:
        return key(subject, fact) in person.knows

    def learn(self, person_id: str, subject: str, fact: str, how: str) -> None:
        w = self.world
        person = w.truth.get(Person, person_id)
        if person is None or key(subject, fact) in person.knows:
            return
        reading = tuple(k for k in person.reading if k != key(subject, fact))
        w._set(person, knows=(*person.knows, key(subject, fact)), reading=reading)
        w.note("came_to_know", person=person_id, subject=subject, fact=fact, how=how)
        for unit in sorted({*self._units_of(subject), person.unit}):
            w._dispatch(unit)

    def _on_read(self, payload: dict[str, Any]) -> None:
        self.learn(str(payload["person"]), str(payload["subject"]), str(payload["fact"]), "read")

    def may_do(self, person: Person, case: Case, step: Step, role: str) -> bool:
        """Does this person know what the step needs of the role they would fill?"""
        for fact, wanted in step.needs_known.items():
            if wanted == role and not self.knows(person, case.subject, fact):
                return False
        return True

    def ready(self, case: Case, step: Step) -> bool:
        """May the step start, as far as knowing goes? For each role, someone who may fill it
        must know every fact the step needs of that role — one person, not several between them.
        If nobody does, the log says what it waits for, and each of those who may fill it is set
        reading what they lack of what is recorded (the third review of part 2.5)."""
        if not step.needs_known:
            return True
        w = self.world
        ok = True
        by_role: dict[str, list[str]] = {}
        for fact, role in sorted(step.needs_known.items()):
            by_role.setdefault(role, []).append(fact)
        for role, facts in sorted(by_role.items()):
            # Only those who may do the step count, by the rules that choose its worker (a
            # caseload's carer, a qualification, a booking).
            holders = [p for p in self._holders(case, step, role) if w._may_do(p, case, step, role)]
            if any(all(self.knows(p, case.subject, f) for f in facts) for p in holders):
                continue
            ok = False
            for fact in facts:
                if any(self.knows(p, case.subject, fact) for p in holders):
                    continue
                recorded = self.recorded(case.subject, fact)
                w._note_wait(case, step, "not_known", fact=fact, role=role, recorded=recorded)
            for fact in facts:
                if self.recorded(case.subject, fact):
                    lacking = [p for p in holders if not self.knows(p, case.subject, fact)]
                    self._set_reading(lacking, case.subject, fact)
        return ok

    def _holders(self, case: Case, step: Step, role: str) -> list[Person]:
        """Those who might fill a role of this step for this case, on shift and present: for a
        role a booking names, the person booked."""
        w = self.world
        if step.who_binding.get(role) == "booked":
            booking = w.truth.get(Booking, case.booking) if case.booking else None
            booked = w.truth.get(Person, booking.people.get(role, "")) if booking else None
            # Only while at work: nobody reads the chart from home (the fourth review).
            if booked is None or not booked.on_shift or booked.status == "absent":
                return []
            return [booked]
        people = []
        if w.teams.on and w.teams.source(step, role, case) in ("team", "team_or_unit"):
            patient = w.truth.get(Patient, case.subject)
            if patient is not None and patient.team:
                people += w.truth.query(Person, unit=patient.team)
        if not w.teams.on or w.teams.source(step, role, case) in ("unit", "team_or_unit"):
            people += w.truth.query(Person, unit=case.unit)
        return sorted(
            (p for p in people if role in p.roles and p.on_shift and p.status != "absent"),
            key=lambda p: p.id,
        )

    def _set_reading(self, people: list[Person], subject: str, fact: str) -> None:
        w = self.world
        for person in people:
            k = key(subject, fact)
            if k in person.knows or k in person.reading:
                continue
            after = w.plugins.knowing.read_after(w._view(person), fact, subject, w.rng)
            if after is None:
                continue
            w._set(person, reading=(*person.reading, k))
            w.clock.schedule_event(
                after, E_FACT_READ, {"person": person.id, "subject": subject, "fact": fact}
            )

    def _units_of(self, subject: str) -> set[str]:
        w = self.world
        units = {c.unit for c in w.truth.query(Case, subject=subject, status="active")}
        patient = w.truth.get(Patient, subject)
        if patient is not None and patient.team:
            units.add(patient.team)
        return units

    # ------------------------------------------------------------ passing work on

    def pass_on(
        self,
        giver_id: str,
        taker_id: str,
        how: str,
        *,
        nothing: bool = False,
        subject: str | None = None,
    ) -> None:
        """Work passes from one person to another: each fact the giver knows about patients still
        in care — only about ``subject``, if one patient is what passes — passes, or is lost, by
        the plug-in (all are lost if ``nothing``)."""
        if not self.on:
            return
        w = self.world
        giver = w.truth.get(Person, giver_id)
        taker = w.truth.get(Person, taker_id)
        if giver is None or taker is None:
            return
        for k in giver.knows:
            about, _, fact = k.partition("|")
            if subject is not None and about != subject:
                continue
            patient = w.truth.get(Patient, about)
            if patient is None or patient.status != "in_care" or k in taker.knows:
                continue
            passes = not nothing and w.plugins.knowing.passes(
                fact, about, giver_id, taker_id, how, w.rng
            )
            if passes:
                w.note(
                    "passed_on",
                    subject=about,
                    fact=fact,
                    person=taker_id,
                    giver=giver_id,
                    how=how,
                )
                self.learn(taker_id, about, fact, how)
                taker = w.truth.require(Person, taker_id)
            else:
                w.note(
                    "lost_at_handover",
                    subject=about,
                    fact=fact,
                    person=taker_id,
                    giver=giver_id,
                    how=how,
                    cause="not passed on" if not nothing else "cover does not know the patients",
                )

    # -------------------------------------------------------------------- telling

    def holder(self, case: Case, role: str) -> tuple[str | None, tuple[str, ...]]:
        """Who holds a role for this case's patient now, and who did before (latest first)."""
        w = self.world
        patient = w.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        if patient is not None and patient.team and patient.team_member:
            member = w.truth.get(Person, patient.team_member)
            if member is not None and role in member.roles:
                return patient.team_member, patient.team_before
        carer = case.carers.get(role)
        if carer:
            return carer, ()
        # Whoever the unit's rota names: someone on shift if there is one, else the first of the
        # role, who may be away when it comes.
        people = sorted(
            (p for p in w.truth.query(Person, unit=case.unit) if role in p.roles),
            key=lambda p: (not p.on_shift, p.status == "absent", p.id),
        )
        return (people[0].id if people else None), ()

    def tell(
        self,
        case: Case,
        fact: str,
        roles: tuple[str, ...],
        state: StepState,
        *,
        direct: bool = False,
    ) -> None:
        w = self.world
        sender = state.workers[0] if state.workers else None
        recipients: list[tuple[str, str]] = []
        for role in roles:
            actual, previous = self.holder(case, role)
            if actual is None:
                continue
            believed = w.plugins.knowing.believed(actual, previous, case.subject, w.rng)
            recipients.append((believed, actual))
        count = len(recipients)
        for believed, actual in recipients:
            w.note(
                "sent",
                subject=case.subject,
                fact=fact,
                person=believed,
                responsible=actual,
                by=sender,
                recipients=count,
                how="direct" if direct else "message",
            )
            if direct:
                w.attention.contact(
                    sender, believed, {"what": "fact", "subject": case.subject, "fact": fact}
                )
            else:
                self._deliver(case, fact, believed, actual, count)

    def _deliver(self, case: Case, fact: str, to: str, actual: str, count: int) -> None:
        w = self.world
        person = w.truth.get(Person, to)
        if person is None:
            return
        away = None
        if person.status == "absent":
            away = "absent"
        elif not person.on_shift:
            away = "off_shift"
        if away is not None:
            rule = w.plugins.knowing.misaddressed(w._view(person), away)
            w.note("not_there", subject=case.subject, fact=fact, person=to, why=away, rule=rule)
            if rule == "lost":
                return
            if rule == "forward" and actual != to:
                self._deliver(case, fact, actual, actual, count)
                return
            w._set(person, pending=(*person.pending, key(case.subject, fact)))
            return
        self._receive(person, case.subject, fact, count)

    def _receive(self, person: Person, subject: str, fact: str, count: int) -> None:
        w = self.world
        read = w.attention.receive(person, subject, count, direct=False, what="fact", about=fact)
        person = w.truth.require(Person, person.id)
        if not read or not w.plugins.knowing.acts(w._view(person), count, subject, w.rng):
            w.note("not_acted", subject=subject, fact=fact, person=person.id, recipients=count)
            return
        self.learn(person.id, subject, fact, "told")

    def back_on_shift(self, person_id: str) -> None:
        """Someone back at work gets to what was sent to them while away."""
        w = self.world
        person = w.truth.get(Person, person_id)
        if person is None or not person.pending:
            return
        pending = person.pending
        w._set(person, pending=())
        for k in pending:
            subject, _, fact = k.partition("|")
            self._receive(w.truth.require(Person, person_id), subject, fact, 1)

    def interrupted_restart(self, state: StepState, workers: list[Person]) -> None:
        """A step taken over part-way by someone else: what the last hands knew passes on."""
        if not self.on or not state.last_workers:
            return
        new = {p.id for p in workers}
        subject = _subject_of_case(state.case)
        for giver in state.last_workers:
            if giver in new:
                continue
            for taker in sorted(new):
                # Only what is known about this step's patient passes with it.
                self.pass_on(giver, taker, "mid_task", subject=subject)


def _subject_of_case(case_id: str) -> str:
    """The subject of a case id, ``case/<subject>/<n>``."""
    return case_id[5:].rpartition("/")[0] if case_id.startswith("case/") else case_id
