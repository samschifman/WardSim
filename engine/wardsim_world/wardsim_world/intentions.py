# SPDX-License-Identifier: Apache-2.0
"""Loops that may never close; things needed to finish; documents (part 2.5, M6).

An *intention* is something meant to happen later. A step may leave one when it finishes; the
answer to a service asked for may come back as one; a need marked as able to wait becomes one when
its step goes ahead without it. Content says what it becomes:

* a **task** — a request for a service, which that service works and so closes;
* a **message** — sent to whoever the sender believes holds a role for the patient (M5's rule),
  which may reach someone away, the wrong person, or nobody, and may be read and left;
* a **line** — written in the record only, closed if someone doing a step for the patient reads
  it and acts.

None has a due time, and nothing marks one lapsing: the log says ``intended``, and ``closed`` with
who and how, or nothing more. A *document* is started, completed, and sent — received or not.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_content.schema import DocumentAct, Need, Step
from wardsim_content.schema import Intention as IntentionSpec

from wardsim_world.entities import Case, Document, Intention, Person, Request, StepState

if TYPE_CHECKING:
    from wardsim_world.world import World


class Intentions:
    """Open loops and documents."""

    def __init__(self, world: World) -> None:
        self.world = world

    # --------------------------------------------------------------- making them

    def make(
        self, spec: IntentionSpec, case: Case, *, by: str | None = None, what: str | None = None
    ) -> str:
        """Open an intention about a case's subject, as content's ``spec`` says."""
        w = self.world
        subject = case.subject
        number = len(w.truth.query(Intention, subject=subject)) + 1
        while w.truth.get(Intention, f"intention/{subject}/{number}") is not None:
            number += 1
        intention_id = f"intention/{subject}/{number}"
        w._create(
            Intention(
                intention_id,
                subject=subject,
                what=what or spec.intention,
                becomes=spec.becomes,
                role=spec.role,
                unit=case.unit,
                opened=w.clock.now,
                closes_as=spec.closes_as,
            )
        )
        w.note(
            "intended",
            subject=subject,
            intention=intention_id,
            what=what or spec.intention,
            becomes=spec.becomes,
            by=by,
            unit=case.unit,
        )
        if spec.documents_as:
            w._document(spec.documents_as, case, intention=intention_id, author=by or "")
        if spec.becomes == "task" and spec.service:
            request = w.request_service(
                spec.service, case.subject_kind, subject, from_unit=case.unit
            )
            w._set(w.truth.require(Intention, intention_id), request=request, owner=spec.service)
        elif spec.becomes == "message" and spec.role:
            self._send(intention_id, case, spec.role, direct=spec.by == "direct", by=by)
        return intention_id

    def _send(
        self,
        intention_id: str,
        case: Case,
        role: str,
        *,
        direct: bool = False,
        by: str | None = None,
    ) -> None:
        w = self.world
        actual, previous = w.knowledge.holder(case, role)
        intention = w.truth.require(Intention, intention_id)
        if actual is None:
            w.note("not_there", intention=intention_id, subject=case.subject, why="nobody", rule="")
            return
        believed = w.plugins.knowing.believed(actual, previous, case.subject, w.rng)
        w._set(intention, addressed=believed)
        w.note(
            "sent",
            intention=intention_id,
            subject=case.subject,
            person=believed,
            responsible=actual,
            recipients=1,
            how="direct" if direct else "message",
        )
        if direct:
            w.attention.contact(
                by,
                believed,
                {"what": "intention", "intention": intention_id, "subject": case.subject},
            )
            return
        self._deliver(intention_id, believed, actual)

    def _deliver(self, intention_id: str, to: str, actual: str) -> None:
        w = self.world
        person = w.truth.get(Person, to)
        intention = w.truth.require(Intention, intention_id)
        if person is None:
            return
        away = "absent" if person.status == "absent" else None if person.on_shift else "off_shift"
        if away is not None:
            rule = w.plugins.knowing.misaddressed(w._view(person), away)
            w.note(
                "not_there",
                intention=intention_id,
                subject=intention.subject,
                person=to,
                why=away,
                rule=rule,
            )
            if rule == "forward" and actual != to:
                w._set(intention, addressed=actual)
                self._deliver(intention_id, actual, actual)
            elif rule == "wait":
                w._set(intention, owner=to)  # in their inbox until they are back
            return
        self._come_across(person, intention, "told")

    def back_on_shift(self, person_id: str) -> None:
        w = self.world
        person = w.truth.get(Person, person_id)
        if person is None:
            return
        for intention in w.truth.query(Intention, owner=person_id, status="open"):
            if intention.becomes == "message":
                self._come_across(person, intention, "told")

    def contacted(self, intention_id: str, person: Person, acted: bool) -> None:
        """A direct contact about an intention has ended (M11)."""
        w = self.world
        intention = w.truth.get(Intention, intention_id)
        if intention is None or intention.status != "open":
            return
        if acted:
            self.close(intention_id, person.id, "direct")
        else:
            w.note(
                "not_acted",
                intention=intention_id,
                subject=intention.subject,
                person=person.id,
                how="direct",
            )

    def _come_across(self, person: Person, intention: Intention, how: str) -> None:
        w = self.world
        if how == "told" and not w.attention.receive(
            person, intention.subject, 1, direct=False, what="intention", about=intention.id
        ):
            w.note(
                "not_acted",
                intention=intention.id,
                subject=intention.subject,
                person=person.id,
                how=how,
            )
            return
        person = w.truth.require(Person, person.id)
        if w.plugins.closing.closes(w._view(person), intention.id, intention.becomes, how, w.rng):
            self.close(intention.id, person.id, how)
        else:
            w.note(
                "not_acted",
                intention=intention.id,
                subject=intention.subject,
                person=person.id,
                how=how,
            )

    def close(self, intention_id: str, by: str, how: str) -> None:
        w = self.world
        intention = w.truth.get(Intention, intention_id)
        if intention is None or intention.status != "open":
            return
        w._set(intention, status="closed", closed=w.clock.now, closed_by=by, how=how, owner=None)
        w.note(
            "closed",
            intention=intention_id,
            subject=intention.subject,
            person=by,
            how=how,
            waited=w.clock.now - intention.opened,
        )
        if intention.closes_as:
            case = self._a_case(intention.subject)
            if case is not None:
                w._document(intention.closes_as, case, intention=intention_id, author=by)

    def _a_case(self, subject: str) -> Case | None:
        cases = sorted(
            self.world.truth.query(Case, subject=subject), key=lambda c: (c.started, c.id)
        )
        return cases[-1] if cases else None

    # ----------------------------------------------------------- hooks from world

    def step_finished(self, state: StepState, step: Step, case: Case) -> None:
        by = state.workers[0] if state.workers else None
        for spec in step.intends:
            self.make(spec, case, by=by)
        if step.document is not None:
            self._document_act(step.document, case, by)

    def step_started(self, state: StepState, step: Step, case: Case) -> None:
        """A step goes ahead: needs that could wait and are not met become intentions, and those
        doing it read the open lines about the patient and may act on them."""
        for need in step.needs:
            if need.later and need.then is not None and not self._met(case, need):
                self.make(need.then, case, by=state.owner, what=need.then.intention)
        if case.subject_kind != "patient":
            return
        w = self.world
        for person_id in state.workers:
            person = w.truth.get(Person, person_id)
            if person is None:
                continue
            for intention in w.truth.query(Intention, subject=case.subject, status="open"):
                if intention.becomes == "line" and (
                    intention.role is None or intention.role in person.roles
                ):
                    self._come_across(person, intention, "read")

    def request_done(self, request: Request) -> None:
        """A request answered: a task it worked is closed, and a result it brings back becomes an
        intention to look at it, sent to whoever the asker believes is responsible."""
        w = self.world
        for intention in w.truth.query(Intention, subject=request.subject, status="open"):
            if intention.becomes == "task" and intention.request == request.id:
                self.close(intention.id, request.answered_by or "", "task")
        if not request.result:
            return
        spec = IntentionSpec.model_validate(request.result)
        asking = next(
            (
                c
                for c in w.truth.query(Case, subject=request.subject, status="active")
                if c.unit == request.from_unit
            ),
            None,
        )
        if asking is None:
            # The asker's case is over: the result comes back to a patient no longer there, and is
            # at most a line in the record.
            asking = self._a_case(request.subject)
            if asking is None:
                return
            spec = spec.model_copy(update={"becomes": "line"})
        self.make(spec, asking, what=f"{spec.intention}:{request.service}")

    # --------------------------------------------------------------- needs

    def needs_met(self, case: Case, step: Step) -> bool:
        w = self.world
        unmet = [n for n in step.needs if not n.later and not self._met(case, n)]
        if unmet:
            w._note_wait(
                case,
                step,
                "needs",
                services=[n.service for n in unmet if n.service],
                documents=[n.document for n in unmet if n.document],
            )
        return not unmet

    def _met(self, case: Case, need: Need) -> bool:
        w = self.world
        if need.service is not None:
            return w._placement_answered(case, need.service)
        document = w.truth.get(Document, f"document/{case.subject}/{need.document}")
        return document is not None and document.status in ("complete", "received")

    # ------------------------------------------------------------- documents

    def _document_act(self, act: DocumentAct, case: Case, by: str | None) -> None:
        w = self.world
        document_id = f"document/{case.subject}/{act.document}"
        document = w.truth.get(Document, document_id)
        if act.does == "start":
            if document is None:
                w._create(
                    Document(
                        document_id,
                        subject=case.subject,
                        name=act.document,
                        author=by,
                        changed=w.clock.now,
                    )
                )
            status = "started"
        elif act.does == "complete":
            if document is None:
                w._create(
                    Document(
                        document_id,
                        subject=case.subject,
                        name=act.document,
                        status="complete",
                        author=by,
                        changed=w.clock.now,
                    )
                )
            else:
                w._set(document, status="complete", changed=w.clock.now)
            status = "complete"
        else:
            if document is None or document.status not in ("complete", "sent", "received"):
                w.note("document_not_ready", subject=case.subject, document=act.document, person=by)
                return
            arrived = w.plugins.closing.received(act.document, case.subject, w.rng)
            status = "received" if arrived else "lost"
            w._set(document, status=status, changed=w.clock.now)
        w.note("document", subject=case.subject, document=act.document, status=status, person=by)
        if act.documents_as:
            w._document(act.documents_as, case, document=act.document, status=status, author=by)
        if case.unit:
            w._dispatch(case.unit)


def result_of(asked: Any) -> dict[str, Any]:
    """The plain data a request keeps of what its answer becomes."""
    result = getattr(asked, "result", None)
    return result.model_dump(exclude_none=True) if result is not None else {}
