# SPDX-License-Identifier: Apache-2.0
"""Finding someone a place, keeping it, and moving them to it (part 6, stage C).

A *search* is an open request whose work has a step that ``reserves`` a place for its subject.
Everything here is off until content asks for it, but the choice between places that would do,
which is the ``place_choice`` plug-in's and by default the rule there was before.

* **What a request may say.** A step with ``placing`` acts on the subject's open search as the
  request that asked for it says: look at this unit, or this place; keep that place, not free yet,
  until a time; put them ahead of the rest. It is refused, with the reason, when it cannot be done.
* **How that ends.** The place is found for them; or its time is up; or the place passes to someone
  who was not in it when it was asked for, or is closed, and any other that would do is looked for.
* **How a place kept for someone ends.** They come to it; or content's ``kept_for`` has passed, and
  another is looked for; or they leave.
* **Going by way of a search.** A demand ``placed_by`` a service is answered for a patient who has
  a place there; until one is found they stay where they are.
* **Moving.** A step that ``moves`` its patient takes their stay to the place kept for them in
  another unit of the same service. What those who looked after them knew passes on, or is lost.

Nothing here names a kind of unit, place or service, and nothing says whether a choice was good.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Demand, Moves, Reservation, Step
from wardsim_plugins.interfaces import PlaceChoiceView, PlaceOption

from wardsim_world.entities import (
    CANCELLED,
    DONE,
    IN_PROGRESS,
    QUEUED,
    READY,
    Case,
    Closure,
    Patient,
    Person,
    Place,
    Request,
    StepState,
)

if TYPE_CHECKING:
    from wardsim_world.world import World

E_KEPT_ENDS = "placing.kept_ends"
E_GIVES_UP = "placing.gives_up"
E_MOVE_ENDS = "placing.move_ends"
RESERVED = "reserved:"
#: What a request's terms say of the place its search is to keep to.
NAMED = ("until", "by", "place", "unit")
AWAITING = "awaiting_placement"


class Placing:
    def __init__(self, world: World) -> None:
        self.world = world
        steps = [s for u in world.units.values() for c in u.chains for s in c.steps if s.reserves]
        demands = [d for u in world.units.values() for d in u.demand]
        #: Whether content asks for anything here: if not, nothing here is ever looked at.
        self.on = (
            any(d.placed_by or d.gives_up for d in demands)
            or any(s.reserves and (s.reserves.one_each or s.reserves.kept_for) for s in steps)
            or any(
                s.placing or s.moves
                for u in world.units.values()
                for c in u.chains
                for s in c.steps
            )
        )
        world.clock.register_handler(E_KEPT_ENDS, self._on_kept_ends)
        world.clock.register_handler(E_GIVES_UP, self._on_gives_up)
        world.clock.register_handler(E_MOVE_ENDS, self._on_move_ends)

    # ---------------------------------------------------------------- the search

    def searches(self, services: tuple[str, ...] | None = None) -> list[tuple[Request, Case]]:
        """Every open search, oldest first, with its case."""
        w = self.world
        found = []
        for case in w.truth.query(Case, status="active"):
            if case.request is None or (services is not None and case.service not in services):
                continue
            if self._search_step(case) is None:
                continue
            request = w.truth.get(Request, case.request)
            if request is not None and request.status != "done":
                found.append((request, case))
        return sorted(found, key=lambda pair: (pair[0].opened, pair[0].id))

    def _search_step(self, case: Case) -> Step | None:
        return next((s for s in self.world.chain(case.unit, case.chain).steps if s.reserves), None)

    def search_begun(self, case: Case) -> None:
        """Written down, where content says: who a place is wanted for, and who asked."""
        step = self._search_step(case)
        request = self.world.truth.get(Request, case.request) if case.request else None
        if step is None or step.reserves is None or request is None:
            return
        if (moves := self._moves_of(case)) is not None:
            self._move_begun(case, request, moves)
        if not step.reserves.asked_as:
            return
        self.world._document(
            step.reserves.asked_as,
            case,
            from_unit=request.from_unit,
            service=request.service,
        )

    def _moves_of(self, case: Case) -> Moves | None:
        steps = self.world.chain(case.unit, case.chain).steps
        return next((s.moves for s in steps if s.moves is not None), None)

    def leaves(self, case: Case) -> str | None:
        """The unit a search is to find a place away from: where one to be moved lies now."""
        if not self.on or self._moves_of(case) is None:
            return None
        patient = self.world.truth.get(Patient, case.subject)
        return patient.unit if patient is not None else None

    def _move_begun(self, case: Case, request: Request, moves: Moves) -> None:
        """The unit or place the request for a move names is kept to until the move is over; and
        it is called off once the time it may take, or was wanted by, has passed."""
        w = self.world
        until = request.until
        if moves.longest is not None:
            longest = w.clock.now + w.params.fixed_seconds(moves.longest[6:])
            until = longest if until is None else min(until, longest)
        if request.location:
            place = w.truth.get(Place, request.location)
            where = {"place": place.id} if place is not None else {"unit": request.location}
            self._name(request, {"until": until, "by": request.id, **where})
        if until is not None:
            wait = max(0.0, until - w.clock.now)
            w.clock.schedule_event(wait, E_MOVE_ENDS, {"case": case.id})

    def _on_move_ends(self, payload: dict[str, Any]) -> None:
        """No place was found in the time a move was given: it is refused, and says so."""
        w = self.world
        case = w.truth.get(Case, str(payload["case"]))
        step = self._search_step(case) if case is not None and case.status == "active" else None
        if case is None or step is None:
            return
        state = w.truth.get(StepState, f"{case.id}/{step.step}")
        if state is not None and state.status in (READY, QUEUED):
            self._call_off(case, step, "refused:No such place came free in the time given.")

    def _search_of(
        self, subject: str, services: tuple[str, ...]
    ) -> tuple[Request, Case, Step, StepState] | None:
        w = self.world
        for case in sorted(
            w.truth.query(Case, subject=subject, status="active"), key=lambda c: c.id
        ):
            if case.service not in services or case.request is None:
                continue
            step = self._search_step(case)
            state = w.truth.get(StepState, f"{case.id}/{step.step}") if step else None
            request = w.truth.get(Request, case.request)
            if step is not None and state is not None and request is not None:
                return request, case, step, state
        return None

    def spoken_for(self, other_than: str) -> set[str]:
        """Places named in someone else's open search: theirs first, until the time given."""
        if not self.on:
            return set()
        now = self.world.clock.now
        return {
            str(r.terms["place"])
            for r in self.world.truth.all(Request)
            if r.terms.get("place")
            and r.status != "done"
            and r.subject != other_than
            and (r.terms["until"] is None or float(r.terms["until"]) > now)
        }

    def terms_of(self, case: Case) -> dict[str, Any]:
        """What was asked of this search and still holds; what is past is ended here, and said."""
        if not self.on or case.request is None:
            return {}
        w = self.world
        request = w.truth.get(Request, case.request)
        if request is None or "until" not in request.terms:
            return {}  # nothing was named; there may be who asked, or how pressing it is
        if request.terms["until"] is None or float(request.terms["until"]) > w.clock.now:
            return request.terms
        if self._moves_of(case) is not None:
            return request.terms  # a move is called off, not made to anywhere else
        ended = {k: v for k, v in request.terms.items() if k in NAMED}
        self._name(request, {})
        w.note("search_terms_ended", subject=case.subject, request=request.id, wanted=ended)
        self._no_longer_held(ended, "cancelled", "Its time was up.")
        return {}

    # ------------------------------------------------ a named place that passes to another

    def lying_as_asked(self, answering: Sequence[tuple[str, Demand]], location: str | None) -> Any:
        """For an ask about a search that names a place: who has it now, ``""`` for nobody. The
        look at it may come hours later, and is told by this what has changed."""
        if not self.on or location is None:
            return None
        w = self.world
        place = w.truth.get(Place, location)
        if place is None or not any(
            s.placing for unit, demand in answering for s in w.chain(unit, demand.chain).steps
        ):
            return None
        return self._has(place) or ""

    def _has(self, place: Place) -> str | None:
        """The patient a place is kept for or in use by. Whoever cleans it is not one."""
        owner = place.owner or ""
        if owner.startswith(RESERVED):
            return owner.removeprefix(RESERVED)
        case = self.world.truth.get(Case, owner) if owner else None
        return case.subject if case is not None and case.subject_kind == "patient" else None

    def _passed_on(self, place: Place, asked: Request) -> str | None:
        """Why a place can no longer come to whoever it was asked for, or ``None``."""
        if self.world.truth.get(Closure, f"closure/{place.unit}") is not None:
            return "That place is closed to new patients."
        has = self._has(place)
        if asked.lying is not None and has not in (None, asked.lying, asked.subject):
            return "That place has been given to another patient since it was asked for."
        return None

    def passes(self, unit: str) -> None:
        """A place of this unit has been taken, or the unit closed: a search that was to have a
        place there, and now cannot, goes back at once to any that would do."""
        if not self.on:
            return
        w = self.world
        for request in w.truth.all(Request):
            place = w.truth.get(Place, str(request.terms.get("place") or ""))
            if place is None or place.unit != unit or request.status == "done":
                continue
            asked = w.truth.get(Request, str(request.terms["by"]))
            if asked is None or asked.id == request.id:
                continue  # a move is called off when its time is up, not made to anywhere else
            why = self._passed_on(place, asked)
            if why is None:
                continue
            ended = {k: v for k, v in request.terms.items() if k in NAMED}
            self._name(request, {})
            w.note(
                "search_terms_ended",
                subject=request.subject,
                request=request.id,
                wanted=ended,
                why=why,
            )
            self._no_longer_held(ended, "cancelled", why)
            if request.answered_by in w.units:
                w._look_at(str(request.answered_by), w.clock.now)

    def _no_longer_held(self, terms: dict[str, Any], outcome: str, why: str | None = None) -> None:
        """What was written when a place was held for a search, where content has it written, is
        over: ``fulfilled``, or ``cancelled`` with why."""
        w = self.world
        asked = w.truth.get(Request, str(terms.get("by") or ""))
        if asked is None or asked.case is None or asked.chain is None:
            return
        unit = str(asked.answered_by)
        for step in w.chain(unit, asked.chain).steps:
            if step.placing is not None and step.placing.ended_as:
                about = Case(asked.case, unit=unit, subject=asked.subject)
                w._document(step.placing.ended_as, about, outcome=outcome, why=why)

    def _name(self, request: Request, named: dict[str, Any]) -> None:
        """The place or unit a search is to keep to, in place of any named before. What else was
        said with the request stays."""
        kept = {k: v for k, v in request.terms.items() if k not in NAMED}
        self.world._set(request, terms={**kept, **named})

    def by_terms(
        self, case: Case, step: Step, wanted: Reservation, terms: dict[str, Any]
    ) -> Place | None:
        """The place asked for, or one in the unit asked for, if it can be taken now."""
        w = self.world
        if terms.get("place"):
            place = w.truth.get(Place, str(terms["place"]))
            places = [place] if place is not None else []
        else:
            places = [
                p
                for p in w.truth.query(Place, unit=str(terms["unit"]), status="free")
                if p.place_kind == wanted.kind
            ]
        elsewhere = self.spoken_for(case.subject)
        for place in sorted(places, key=lambda p: p.id):
            if place.id in elsewhere or self._why_not(case, place, wanted) is not None:
                continue
            home = {u for u, _ in w._units_offering(wanted.service, case.subject)}
            if w.teams.on and place.unit not in home:
                w.teams.outside_choice[case.id] = "asked for on a unit outside its service"
            return place
        w._note_wait(case, step, "place_asked_for_not_ready", wanted=dict(terms))
        if terms["until"] is not None and float(terms["until"]) > w.clock.now:
            w._look_at(case.unit, float(terms["until"]))
        return None

    def _why_not(self, case: Case, place: Place, wanted: Reservation) -> str | None:
        """Why a place cannot be taken for this subject now, in plain words; ``None`` if it can."""
        w = self.world
        if place.status != "free":
            return "is in use or kept for someone"
        if wanted.state is not None and place.state != wanted.state:
            return f"is not {wanted.state}"
        if not w._room_for(case, place.unit, place.place_kind):
            return "has nobody with room for one more patient"
        return None

    def choose(self, case: Case, wanted: Reservation, places: list[Place]) -> Place:
        """One of the places that would do: the plug-in's to say."""
        w = self.world
        sizes: dict[str, tuple[int, int]] = {}
        for unit in {p.unit for p in places}:
            kind = [p for p in w.truth.query(Place, unit=unit) if p.place_kind == wanted.kind]
            sizes[unit] = (sum(p.status == "held" for p in kind), len(kind))
        view = PlaceChoiceView(
            case.subject,
            wanted.service,
            wanted.kind,
            tuple(PlaceOption(p.id, p.unit, *sizes[p.unit]) for p in places),
        )
        chosen = w.plugins.place_choice.choose(view)
        return next(p for p in places if p.id == chosen)

    # -------------------------------------------------------- what may be asked of it

    def act(self, case: Case, step: Step) -> None:
        """A step that acts on its subject's open search has finished: done, or refused."""
        spec = step.placing
        w = self.world
        request = w.truth.get(Request, case.request) if case.request else None
        if spec is None or request is None:
            return
        refusal = self._act(case, step, request)
        what = {"act": spec.act, "subject": case.subject, "request": request.id}
        if refusal is not None:
            w._set(w.truth.require(Request, request.id), outcome=f"refused:{refusal}")
            w.note("placing_refused", why=refusal, **what)
            return
        w.note("placing_done", location=request.location, **what)

    def _act(self, case: Case, step: Step, asked: Request) -> str | None:
        """Do what was asked; or why not."""
        spec = step.placing
        assert spec is not None
        w = self.world
        found = self._search_of(case.subject, spec.services)
        if found is None:
            return "No request for a place is open for this patient."
        search, search_case, search_step, state = found
        if state.status not in (READY, QUEUED):
            return "A place is already being arranged for this patient."
        if spec.act == "first":
            if search_case.hastened is not None:
                return "They have been put first already."
            w._set(search_case, hastened=w.clock.now)
            w._dispatch(search_case.unit)
            return None
        wanted = search_step.reserves
        assert wanted is not None and spec.longest is not None
        place = w.truth.get(Place, asked.location) if asked.location else None
        unit = place.unit if place is not None else asked.location
        if unit is None or unit not in w.units:
            return "It does not say which unit or place."
        if unit not in {u for u, _ in w._units_offering(wanted.service)} or (
            place is not None and place.place_kind != wanted.kind
        ):
            return "That is not a place for a stay of this kind."
        until = w.clock.now + w.params.fixed_seconds(spec.longest[6:])
        if asked.until is not None:
            until = min(until, asked.until)
        if until <= w.clock.now:
            return "The time it was wanted until has passed."
        if place is not None and place.id in self.spoken_for(case.subject):
            return "That place is being kept for another patient."
        if spec.act == "names" and place is not None:
            why = self._why_not(search_case, place, wanted)
            if why is not None:
                return f"That place {why}."
        if spec.act == "keeps":
            if place is None:
                return "Keeping a place needs the place."
            if (place.owner or "").startswith(RESERVED):
                return "That place is kept for another patient."
            if (why := self._passed_on(place, asked)) is not None:
                return why
        terms = {"until": until, "by": asked.id}
        terms |= {"place": place.id} if place is not None else {"unit": unit}
        if search.terms:
            self._no_longer_held(search.terms, "cancelled", "Something else was asked for since.")
        self._name(search, terms)
        if spec.documents_as and place is not None:
            w._document(spec.documents_as, case, place=place.id, kept_until=until)
        w._look_at(search_case.unit, until)
        w._dispatch(search_case.unit)
        return None

    # -------------------------------------------------------------- a place of theirs

    def has_place(self, subject: str, kind: str | None = None) -> bool:
        """Whether a patient has a place to be in or go to: one kept for them, or one an open stay
        of theirs holds."""
        w = self.world
        patient = w.truth.get(Patient, subject)
        if patient is None:
            return False
        ids = [patient.reserved] if patient.reserved else []
        for case in w.truth.query(Case, subject=subject, status="active"):
            if w.chain(case.unit, case.chain).patient_comes:
                ids += case.held
        return any(
            (place := w.truth.get(Place, i)) is not None
            and (place.place_kind == kind if kind is not None else place.unit != patient.unit)
            for i in ids
        )

    def refuses(self, service: str, subject: str, location: str | None = None) -> str | None:
        """Why a search is not begun for a patient, if content says one place each; or a move is
        not, for one who lies nowhere they could be moved from, or to where none could be."""
        if not self.on:
            return None
        w = self.world
        for unit, demand in w._units_offering(service, subject):
            chain = w.chain(unit, demand.chain)
            if any(s.moves for s in chain.steps):
                return self._no_move(service, subject, location, chain.steps)
            step = next((s for s in w.chain(unit, demand.chain).steps if s.reserves), None)
            wanted = step.reserves if step is not None else None
            if wanted is None or not wanted.one_each:
                continue
            if self._open(service, subject):
                return "A request for a place is open for this patient already."
            if self.has_place(subject, wanted.kind):
                return "This patient has a place already."
        return None

    def asked_from(self, service: str, subject: str) -> str | None:
        """Where a patient lies about whose place somebody outside asks: they wait there like any
        other, and are not taken for one still to arrive."""
        if not self.on:
            return None
        w = self.world
        patient = w.truth.get(Patient, subject)
        for unit, demand in w._units_offering(service, subject):
            if any(s.reserves or s.placing for s in w.chain(unit, demand.chain).steps):
                return patient.unit if patient is not None else None
        return None

    def _open(self, service: str, subject: str) -> bool:
        """Whether a request for this is open: before its work has begun, too."""
        found = self.world.truth.query(Request, subject=subject)
        return any(r.service == service and r.status != "done" for r in found)

    def _no_move(
        self, service: str, subject: str, location: str | None, steps: Sequence[Step]
    ) -> str | None:
        w = self.world
        wanted = next(s.reserves for s in steps if s.reserves)
        patient = w.truth.get(Patient, subject)
        stay = self._stay_of(patient, wanted.service) if patient is not None else None
        held = {p.place_kind for h in (stay.held if stay else ()) if (p := w.truth.get(Place, h))}
        if patient is None or stay is None or wanted.kind not in held:
            return "This patient has no place here to be moved from."
        if patient.reserved or self._open(service, subject):
            return "A place is already being arranged for this patient."
        if location is None:
            return None
        place = w.truth.get(Place, location)
        unit = place.unit if place is not None else location
        if unit not in {u for u, _ in w._units_offering(wanted.service)} or (
            place is not None and place.place_kind != wanted.kind
        ):
            return "That is not a place for a stay of this kind."
        if unit == stay.unit:
            return "They are there already."
        return None

    def kept(self, case: Case, step: Step, place: Place) -> None:
        """A place has been kept for someone: written down, and its end set, where content says."""
        search = self.world.truth.get(Request, case.request) if case.request else None
        if search is not None and search.terms.get("place") == place.id:
            self._no_longer_held(search.terms, "fulfilled")
        wanted = step.reserves
        if wanted is None or not (wanted.kept_for or wanted.documents_as or wanted.closes_as):
            return
        w = self.world
        now = w.clock.now
        until = now + w.params.fixed_seconds(wanted.kept_for[6:]) if wanted.kept_for else None
        w._set(w.truth.require(Patient, case.subject), reserved_since=now, reserved_by=case.id)
        if until is not None:
            w.clock.schedule_event(
                until - now, E_KEPT_ENDS, {"patient": case.subject, "case": case.id}
            )
        if wanted.documents_as:
            w._document(wanted.documents_as, case, place=place.id, kept_until=until)

    def kept_over(self, patient: Patient, place: Place | None, how: str) -> None:
        """A place is no longer kept for someone: ``taken`` up, ``ended`` or ``given_back``."""
        if patient.reserved_by is None:
            return
        w = self.world
        by, since = patient.reserved_by, patient.reserved_since
        w._set(w.truth.require(Patient, patient.id), reserved_since=None, reserved_by=None)
        w.note(
            "place_kept",
            subject=patient.id,
            place=place.id if place else None,
            unit=place.unit if place else None,
            how=how,
            seconds=w.clock.now - (since if since is not None else w.clock.now),
            case=by,
        )
        # The search is over, and may be retired: written from its unit and its number.
        for unit in sorted(w.units):
            for chain in w.units[unit].chains:
                for step in chain.steps:
                    wanted = step.reserves
                    if wanted is None or not wanted.closes_as or place is None:
                        continue
                    if wanted.kind != place.place_kind:
                        continue
                    outcome = "fulfilled" if how == "taken" else "cancelled"
                    about = Case(by, unit=unit, subject=patient.id)
                    w._document(wanted.closes_as, about, place=place.id, outcome=outcome)
                    return

    def _on_kept_ends(self, payload: dict[str, Any]) -> None:
        """Kept as long as content lets it be, and they have not come: let go, and looked for
        again, for whoever asked. Someone on their way to it is not turned back."""
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        if patient is None or patient.reserved is None or patient.reserved_by != payload["case"]:
            return
        place = w.truth.require(Place, patient.reserved)
        if patient.transit_to is not None or patient.unit == place.unit:
            return
        case = w.truth.get(Case, str(payload["case"]))
        w._set(patient, reserved=None)
        self.kept_over(w.truth.require(Patient, patient.id), place, "ended")
        w._free(place.id)
        w.note("reservation_ended", place=place.id, subject=patient.id, unit=place.unit)
        w._dispatch(place.unit)
        if case is not None and case.service is not None:
            was = w.truth.get(Request, case.request) if case.request else None
            w.request_service(
                case.service,
                "patient",
                patient.id,
                from_unit=was.from_unit if was is not None else patient.unit,
                closes=dict(was.closes) if was is not None else None,
            )

    # ----------------------------------------------------- setting off once placed

    def waits(self, request: Request, demand: Demand) -> bool:
        """A service that is gone to once a place is found: ask for one, unless they have it."""
        if demand.placed_by is None or request.subject_kind != "patient":
            return False
        w = self.world
        request = w.truth.require(Request, request.id)  # as it is now: which unit answered
        patient = w.truth.get(Patient, request.subject)
        if patient is None:
            return False
        if patient.reserved:
            kept = w.truth.get(Place, patient.reserved)
            if kept is not None and kept.unit == request.answered_by:
                return False
        w._set(request, status=AWAITING)
        w.note(
            "waiting_for",
            why="placement",
            subject=patient.id,
            request=request.id,
            unit=request.from_unit,
        )
        if self._search_of(patient.id, (demand.placed_by,)) is None:
            w.request_service(demand.placed_by, "patient", patient.id, from_unit=request.from_unit)
        return True

    def answered(self, request: Request) -> None:
        """A search is over: whoever waited for it sets off for the place found."""
        if not self.on:
            return
        w = self.world
        waiting = [
            r for r in w.truth.query(Request, subject=request.subject) if r.status == AWAITING
        ]
        patient = w.truth.get(Patient, request.subject) if waiting else None
        if patient is None or patient.reserved is None:
            return
        place = w.truth.require(Place, patient.reserved)
        for asked in sorted(waiting, key=lambda r: (r.opened, r.id)):
            for unit, demand in w._units_offering(asked.service, patient.id):
                if unit != place.unit or demand.placed_by != request.service:
                    continue
                w._set(asked, status="answered", answered_by=unit, chain=demand.chain)
                w._go_to(asked.id, demand)
                return

    def gone(self, patient_id: str) -> None:
        """A patient has left the hospital: nobody goes on looking for a place for them."""
        if not self.on:
            return
        w = self.world
        why = "cancelled:The patient left the hospital before a place was found."
        for request in w.truth.query(Request, subject=patient_id):
            if request.status == AWAITING:
                w._set(request, status="done", closed=w.clock.now, outcome=why)
                w._request_done(request.id)
        for case in w.truth.query(Case, subject=patient_id, status="active"):
            step = self._search_step(case)
            if step is None or case.request is None:
                continue
            state = w.truth.get(StepState, f"{case.id}/{step.step}")
            if state is None or state.status == IN_PROGRESS:
                continue
            self._call_off(case, step, why)

    def withdrawn(self, case: Case, why: str) -> None:
        """Whoever asked for a search no longer wants it: the record of it ends too."""
        step = self._search_step(case) if self.on else None
        if step is not None and step.reserves is not None and step.reserves.ended_as:
            self.world._document(step.reserves.ended_as, case, why=why.partition(":")[2])
        search = self.world.truth.get(Request, case.request) if step and case.request else None
        if search is not None:
            self._no_longer_held(search.terms, "cancelled", why.partition(":")[2])

    def _call_off(self, case: Case, step: Step, why: str) -> None:
        """A search is over with nothing found: what is not done of it will not be."""
        w = self.world
        for each in w.steps_of(case.id):
            if each.status not in (DONE, CANCELLED):
                w._set(each, status=CANCELLED)
        if step.reserves is not None and step.reserves.ended_as:
            w._document(step.reserves.ended_as, case, why=why.partition(":")[2])
        search = w.truth.get(Request, case.request) if case.request else None
        if search is not None and search.terms:
            self._no_longer_held(search.terms, "cancelled", why.partition(":")[2])
        if case.request is not None:
            w._set(w.truth.require(Request, case.request), outcome=why)
        w._end_case(case.id, None)

    # ------------------------------------------------------------ moving, and giving up

    def _stay_of(self, patient: Patient, service: str | None = None) -> Case | None:
        """The patient's open stay: the case they came for, that goes on while they are looked
        at, or seen elsewhere."""
        w = self.world
        kept = w.truth.get(Place, patient.reserved) if patient.reserved else None
        for case in sorted(
            w.truth.query(Case, subject=patient.id, status="active"), key=lambda c: c.id
        ):
            if case.service is None or not w.chain(case.unit, case.chain).patient_comes:
                continue
            if service is not None and case.service != service:
                continue
            if kept is not None and not any(
                d.service == case.service and d.chain == case.chain
                for d in w.units[kept.unit].demand
            ):
                continue
            return case
        return None

    def part_of(self, case: Case) -> str | None:
        """The move a case is, for what it asks for along the way."""
        steps = self.world.chain(case.unit, case.chain).steps if self.on else ()
        return case.id if any(s.moves for s in steps) else None

    def move(self, patient_id: str, moves: Moves, by: Case | None = None) -> bool:
        """The patient now lies in the place kept for them, and their stay goes on there. False if
        there is nothing to move or nowhere kept."""
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.status != "in_care" or patient.reserved is None:
            return False
        place = w.truth.require(Place, patient.reserved)
        stay = self._stay_of(patient)
        if stay is None or stay.unit == place.unit and place.id in stay.held:
            return False
        old, new = stay.unit, place.unit
        for state in w.steps_of(stay.id):
            if state.status == IN_PROGRESS and state.workers:
                w.interrupt(state.id)  # taken up again by whoever looks after them there
        stay = w.truth.require(Case, stay.id)
        carers = dict(stay.carers)
        left = self._let_go(stay, place.place_kind, moves, by.id if by is not None else None)
        self._rehome(patient, stay, old, new)
        patient = w.truth.require(Patient, patient_id)
        home = {u for u, _ in w._units_offering(stay.service or "", None)} and w._takes(
            next(d for d in w.units[new].demand if d.service == stay.service), patient
        )
        w._set(patient, unit=new, outside=None if home else new)
        w._take_reservation(
            w.truth.require(Case, stay.id), place, w.truth.require(Patient, patient_id)
        )
        w.note(
            "moved",
            subject=patient_id,
            from_unit=old,
            to_unit=new,
            from_place=left,
            place=place.id,
            case=stay.id,
            by=by.id if by is not None else None,
        )
        self._hand_over(patient_id, carers, stay.id)
        w.note("arrived_in_unit", subject=patient_id, unit=new)
        w._end_asked_left_behind(patient_id)
        w.states.arrived_in_unit(patient_id)
        w.upkeep.arrived(patient_id, new)
        w.courses.arrived(patient_id)
        w.teams.arrived(patient_id)
        if moves.documents_as:
            w._document(
                moves.documents_as, w.truth.require(Case, stay.id), place=place.id, left=left
            )
        if moves.asks_for_patient:
            w.request_service(
                moves.asks_for_patient,
                "patient",
                patient_id,
                from_unit=new,
                part_of=by.id if by is not None else None,
            )
        for unit in sorted({old, new}):
            w._dispatch(unit)
        return True

    def _let_go(self, stay: Case, kind: str, moves: Moves, by: str | None = None) -> str | None:
        """The place of a kind a stay holds is let go, in the state it is left in."""
        w = self.world
        left = None
        for held in stay.held:
            place = w.truth.get(Place, held)
            if place is None or place.place_kind != kind:
                continue
            left = place.id
            current = w.truth.require(Case, stay.id)
            w._set(current, held=tuple(h for h in current.held if h != left))
            if moves.leaves is not None:
                w._set(place, state=moves.leaves)
            w._free(left)
            if moves.asks_for_place:
                w.request_service(
                    moves.asks_for_place,
                    "place",
                    left,
                    from_unit=place.unit,
                    place=left,
                    part_of=by,
                )
        return left

    def _rehome(self, patient: Patient, stay: Case, old: str, new: str) -> None:
        """The stay, and what has fallen due in it and is not begun, are the new unit's."""
        w = self.world
        if old == new:
            return
        for case in w.truth.query(Case, subject=patient.id, status="active"):
            if case.unit != old:
                continue
            if case.id != stay.id and not w.upkeep.is_due(case):
                continue
            states = w.steps_of(case.id)
            if case.id != stay.id and any(s.status == IN_PROGRESS for s in states):
                continue
            for state in states:
                w._set(state, unit=new)
            w._set(case, unit=new, carers={})
        nexts = dict(patient.clinical.get("next") or {})
        moved = {
            (f"{new}/{k[len(old) + 1 :]}" if k.startswith(f"{old}/") else k): v
            for k, v in nexts.items()
        }
        if moved != nexts:
            w.states._store(w.truth.require(Patient, patient.id), next=moved)

    def _hand_over(self, patient_id: str, before: dict[str, str], stay_id: str) -> None:
        """Whoever looked after them passes on what they know of them to whoever does now."""
        w = self.world
        stay = w.truth.require(Case, stay_id)
        for role, giver in sorted(before.items()):
            taker = stay.carers.get(role)
            if taker is None:
                taker = next(
                    (
                        p.id
                        for p in sorted(w.truth.query(Person, unit=stay.unit), key=lambda p: p.id)
                        if role in p.roles and p.on_shift and p.status != "absent"
                    ),
                    None,
                )
            if taker is not None and taker != giver:
                w.knowledge.pass_on(giver, taker, "move", subject=patient_id)

    def seen_elsewhere(self, case: Case, demand: Demand | None) -> None:
        """A patient has come to a unit they go back from: when their own place is given up."""
        if demand is None or demand.gives_up is None:
            return
        w = self.world
        wait = w.params.duration(demand.gives_up.after[6:], "gives-up", case.subject, case.id)
        w.clock.schedule_event(wait, E_GIVES_UP, {"case": case.id})

    def _on_gives_up(self, payload: dict[str, Any]) -> None:
        w = self.world
        case = w.truth.get(Case, str(payload["case"]))
        demand = w._demand_of(case) if case is not None and case.status == "active" else None
        request = w.truth.get(Request, case.request) if case and case.request else None
        if case is None or demand is None or demand.gives_up is None or request is None:
            return
        for stay in w.truth.query(Case, subject=case.subject, status="active"):
            if stay.unit != request.from_unit or not w.chain(stay.unit, stay.chain).patient_comes:
                continue
            kinds = {p.place_kind for h in stay.held if (p := w.truth.get(Place, h)) is not None}
            for kind in sorted(kinds):
                left = self._let_go(stay, kind, demand.gives_up.move)
                w.note("place_given_up", subject=case.subject, place=left, unit=stay.unit)
            w._dispatch(stay.unit)
        w.results.moved(case.subject)  # they are not coming straight back
