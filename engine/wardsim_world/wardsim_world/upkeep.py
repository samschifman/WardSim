# SPDX-License-Identifier: Apache-2.0
"""Dues that lapse; things in force until ended; things not where recorded; things that travel
(part 2.5, M8).

* **Dues** — recurring work a patient carries in a unit (``UnitDefinition.dues``). Each time one
  falls due it is a small case of its own, worked like any step, its visibility its urgency. One
  not begun in time may be dropped by the upkeep plug-in, the least visible first; a dropped due
  raises nothing for staff, and the log says ``due_lapsed`` with the load at the time. Help a
  patient asks for and does not get in time is done alone (``acted_alone``). Either may draw a
  consequence content names.
* **In force until ended** — a step may mark held things as no longer needed (``need_ends``);
  they stay held until a later step releases them, and the log gives the gap, and links any patient
  left waiting for one.
* **Not where recorded** — a device's move may not be written down; finding one takes time, more
  when the record of where it is is wrong.
* **Things that travel** — a patient's things follow them to another unit at once, late, or only
  when a step asks for them.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Chain, Due, Step
from wardsim_plugins.interfaces import DueView

from wardsim_world.entities import QUEUED, READY, Case, Equipment, Patient, Person, StepState

if TYPE_CHECKING:
    from wardsim_world.world import World

E_DUE = "work.due"
E_DUE_CHECK = "work.due_check"
E_THING = "patient.thing_arrives"
PREFIX = "due:"
#: Behaviour parameters: time to find a mobile device, extra when the record of where it is is
#: wrong, and how long a patient's thing takes to follow them late or when asked for.
P_FIND, P_FIND_WRONG, P_THING = (
    "equipment-find-time",
    "equipment-find-time-wrong",
    "thing-follow-delay",
)


def w_chain_comes(world: World, case: Case) -> bool:
    """Whether the patient comes to this case's chain (part 5): dues begin with a stay, not
    with a look at a patient who is already here."""
    return bool(world.chain(case.unit, case.chain).patient_comes)


class Upkeep:
    def __init__(self, world: World) -> None:
        self.world = world
        self.dues: dict[tuple[str, str], Due] = {}
        for unit_id, definition in world.units.items():
            for due in definition.dues:
                self.dues[(unit_id, due.due)] = due
                world._chains[(unit_id, PREFIX + due.due)] = Chain.model_validate(
                    {
                        "chain": PREFIX + due.due,
                        "patient_comes": False,
                        "steps": [
                            {
                                "step": due.due,
                                "who": [due.who],
                                "how_long": due.how_long,
                                "ordering": "urgency_first",
                                **({"point": due.point} if due.point else {}),
                            }
                        ],
                    }
                )
        for kind, handler in (
            (E_DUE, self._on_due),
            (E_DUE_CHECK, self._on_check),
            (E_THING, self._on_thing),
        ):
            world.clock.register_handler(kind, handler)

    # ----------------------------------------------------------------------- dues

    def is_due(self, case: Case) -> bool:
        return case.chain.startswith(PREFIX)

    def visibility(self, case: Case) -> float | None:
        due = self.dues.get((case.unit, case.chain[len(PREFIX) :])) if self.is_due(case) else None
        return due.visibility if due is not None else None

    def begin(self, case: Case) -> None:
        """A patient's work in a unit has begun: their dues there start falling due."""
        if not self.dues or case.subject_kind != "patient" or self.is_due(case):
            return
        if not w_chain_comes(self.world, case):
            return  # a look at them, or a review: their stay's dues are already falling due
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if patient is None:
            return
        for (unit, name), due in sorted(self.dues.items()):
            if unit != case.unit or not self._applies(due, patient):
                continue
            first = due.first or due.every
            if due.rate is not None:
                wait = self._raise_gap(due, case.id, 0)
            else:
                assert first is not None
                wait = w._ref_seconds(first, case, self._step(unit, name), "due-first")
            payload: dict[str, Any] = {"case": case.id, "due": name, "n": 1}
            if due.every_by_score:
                payload["at"] = self._mark_next(patient, unit, name, case.id, w.clock.now + wait)
            w.clock.schedule_event(wait, E_DUE, payload)

    def _applies(self, due: Due, patient: Patient) -> bool:
        acuity = self.world._acuity_need(patient)
        for need, values in due.only_if.items():
            value = patient.acuity if need == acuity else patient.needs.get(need)
            if value not in values:
                return False
        return True

    def _step(self, unit: str, name: str) -> Step:
        return self.world.chain(unit, PREFIX + name).steps[0]

    def _raise_gap(self, due: Due, case_id: str, n: int) -> float:
        w = self.world
        assert due.rate is not None
        per_hour = w.params.fixed(due.rate[6:])
        if per_hour <= 0:
            return math.inf
        draw = w.rng.uniform("due-raised", case_id, due.due, n)
        return -math.log(1.0 - draw) / per_hour * 3600.0

    def _on_due(self, payload: dict[str, Any]) -> None:
        w = self.world
        case = w.truth.get(Case, str(payload["case"]))
        if case is None or case.status != "active":
            return  # they have left the unit: nothing more falls due here
        name, n = str(payload["due"]), int(payload["n"])
        due = self.dues[(case.unit, name)]
        step = self._step(case.unit, name)
        patient = w.truth.get(Patient, case.subject)
        if due.every_by_score:
            # Sooner as the last score rises (part 5): an event overtaken by a sooner one is void.
            if patient is None or self._next_of(patient, case.unit, name).get("at") != payload.get(
                "at"
            ):
                return
            gap = self._score_gap(due, patient, case, step)
            at = self._mark_next(patient, case.unit, name, case.id, w.clock.now + gap)
            w.clock.schedule_event(gap, E_DUE, {"case": case.id, "due": name, "n": n + 1, "at": at})
            patient = w.truth.get(Patient, case.subject)
        else:
            if due.rate is not None:
                gap = self._raise_gap(due, case.id, n)
            else:
                assert due.every is not None
                gap = w._ref_seconds(due.every, case, step, "due-every")
            if math.isfinite(gap):
                w.clock.schedule_event(gap, E_DUE, {"case": case.id, "due": name, "n": n + 1})
        if patient is None or patient.unit != case.unit:
            return  # away from the unit for now (in transit, or being seen elsewhere)
        # Only an observation may be missed outright: that is what the share was found for
        # (part 5). A request for help, say, keeps its own wait, lapse and fall.
        if due.observes and self._missed(due, case):
            return
        due_case = w.start_case(case.unit, PREFIX + name, "patient", case.subject)
        w.note("due", subject=case.subject, due=name, unit=case.unit, case=due_case)
        limit = due.lapses_after or due.every
        wait = w._ref_seconds(limit, case, step, "due-lapse") if limit else gap
        if math.isfinite(wait):
            w.clock.schedule_event(wait, E_DUE_CHECK, {"case": due_case, "due": name})

    def _missed(self, due: Due, case: Case) -> bool:
        """Not done at all as it falls due (part 5): the upkeep behaviour's to say, by day or
        night. Logged; a missed due exposes the patient as a lapse does."""
        w = self.world
        calls = w.units[case.unit].calls
        night = w.courses._night(calls) if calls is not None else False
        view = DueView(
            due.due,
            case.subject,
            case.unit,
            due.visibility,
            0.0,
            0.0,
            due.visibility,
            night=night,
            moment=int(round(w.clock.now)),
        )
        if not w.plugins.upkeep.missed(view, w.rng):
            return False
        w.note(
            "due_missed",
            subject=case.subject,
            due=due.due,
            unit=case.unit,
            night=night,
            cause="not done as it fell due",
        )
        if due.exposes_on_lapse is not None:
            w.states.exposed(case.subject, due.exposes_on_lapse, "adds", None, 1.0)
        return True

    # ------------------------------------------------- sooner as the score rises (part 5)

    def _next_of(self, patient: Patient, unit: str, name: str) -> dict[str, Any]:
        return dict((patient.clinical.get("next") or {}).get(f"{unit}/{name}") or {})

    def _mark_next(self, patient: Patient, unit: str, name: str, case: str, at: float) -> float:
        w = self.world
        current = w.truth.get(Patient, patient.id) or patient
        nexts = dict(current.clinical.get("next") or {})
        nexts[f"{unit}/{name}"] = {"at": at, "case": case}
        w.states._store(current, next=nexts)
        return at

    def _score_gap(self, due: Due, patient: Patient, case: Case, step: Step) -> float:
        """The interval the last score asks for: the band with the highest ``at_least`` reached
        by the total, or by one part's points where the band names ``part_at_least``; before any
        score, or below every band, ``every``."""
        w = self.world
        last = patient.clinical.get("last") or {}
        chosen = due.every
        if "score" in last:
            total, top = float(last["score"]), float(last.get("top", 0.0))
            best = None
            for band in due.every_by_score:
                hit = total >= band.at_least or (
                    band.part_at_least is not None and top >= band.part_at_least
                )
                if hit and (best is None or band.at_least > best.at_least):
                    best = band
            if best is not None:
                chosen = best.every
        assert chosen is not None
        return w._ref_seconds(chosen, case, step, "due-every")

    def score_measured(self, patient: Patient, unit: str, scored: Any) -> None:
        """A score was taken: each due here that comes sooner as the score rises is brought
        forward if it now falls due before it was going to."""
        w = self.world
        for (due_unit, name), due in sorted(self.dues.items()):
            if due_unit != unit or not due.every_by_score:
                continue
            current = w.truth.require(Patient, patient.id)
            mine = self._next_of(current, unit, name)
            case = w.truth.get(Case, str(mine.get("case", "")))
            if case is None or case.status != "active":
                continue
            gap = self._score_gap(due, current, case, self._step(unit, name))
            at = w.clock.now + gap
            if at >= float(mine.get("at", math.inf)) - 1e-9:
                continue
            at = self._mark_next(current, unit, name, case.id, at)
            w.clock.schedule_event(gap, E_DUE, {"case": case.id, "due": name, "n": 0, "at": at})

    def _on_check(self, payload: dict[str, Any]) -> None:
        w = self.world
        case = w.truth.get(Case, str(payload["case"]))
        if case is None or case.status != "active":
            return
        state = w.steps_of(case.id)[0]
        if state.started is not None:
            return
        due = self.dues[(case.unit, str(payload["due"]))]
        waited = w.clock.now - case.started
        load, least = self._load(case.unit, due)
        if due.rate is not None:
            self._drop(case, state, due, "acted_alone", waited, load)
            return
        view = DueView(due.due, case.subject, case.unit, due.visibility, waited, load, least)
        if w.plugins.upkeep.lapses(view):
            self._drop(case, state, due, "due_lapsed", waited, load)
        else:
            limit = due.lapses_after or due.every
            assert limit is not None
            again = w._ref_seconds(limit, case, self._step(case.unit, due.due), "due-lapse")
            w.clock.schedule_event(again, E_DUE_CHECK, payload)

    def _load(self, unit: str, due: Due) -> tuple[float, float]:
        w = self.world
        waiting = [
            s for s in w._waiting_steps(unit) if due.who in w._step_def(s).who and s.started is None
        ]
        people = [
            p
            for p in w.truth.query(Person, unit=unit)
            if due.who in p.roles and p.on_shift and p.status != "absent"
        ]
        least = due.visibility
        for state in waiting:
            seen = self.visibility(w.truth.require(Case, state.case))
            if seen is not None:
                least = min(least, seen)
        return len(waiting) / max(1, len(people)), least

    def _drop(
        self, case: Case, state: StepState, due: Due, event: str, waited: float, load: float
    ) -> None:
        w = self.world
        w.note(
            event,
            subject=case.subject,
            due=due.due,
            unit=case.unit,
            waited=waited,
            load=round(load, 3),
            visibility=due.visibility,
            cause="not done in time" if event == "due_lapsed" else "no help came in time",
        )
        if state.deadline_event is not None:
            w.clock.cancel(state.deadline_event)
        w._set(state, status="cancelled")
        w._end_case(case.id, "lapsed")
        if due.exposes_on_lapse is not None:
            w.states.exposed(case.subject, due.exposes_on_lapse, "adds", None, 1.0)
        if due.consequence is not None:
            share = w.params.fixed(due.consequence[6:])
            if w.rng.uniform("due-consequence", case.id) < share:
                w.note(
                    due.consequence_is,
                    subject=case.subject,
                    unit=case.unit,
                    cause=f"{due.due}: {'lapsed' if event == 'due_lapsed' else 'acted alone'}",
                )

    # ------------------------------------------------------- in force until ended

    def need_ended(self, state: StepState, step: Step, case: Case) -> None:
        w = self.world
        for item in step.need_ends:
            head, _, kind = item.partition(":")
            for entity_id in sorted({*case.held, *state.equipment, state.place or ""}):
                entity: Any = w.truth.get(Equipment, entity_id) if head == "equipment" else None
                if head == "place":
                    from wardsim_world.entities import Place

                    entity = w.truth.get(Place, entity_id)
                name = getattr(entity, "equipment_kind", None) or getattr(
                    entity, "place_kind", None
                )
                if entity is None or name != kind or entity.need_ended is not None:
                    continue
                w._set(entity, need_ended=w.clock.now)
                w.note("need_ended", subject=case.subject, thing=entity_id, unit=case.unit)
                self._link_waiters(entity_id, head, kind, case)

    def _link_waiters(self, entity_id: str, head: str, kind: str, holder: Case) -> None:
        """Whoever is waiting for a thing of this kind now waits on one held past its need: the
        log links the two."""
        w = self.world
        for state in w._waiting_steps(holder.unit):
            step = w._step_def(state)
            wanted = [r.kind for r in step.with_what] if head == "equipment" else []
            if head == "place" and step.where is not None:
                wanted.append(step.where.kind)
            if kind not in wanted or state.case == holder.id:
                continue
            waiter = w.truth.require(Case, state.case)
            w._note_wait(waiter, step, "held_past_need", thing=entity_id, held_for=holder.subject)

    def released(self, entity: Any) -> None:
        """A held thing is let go: if its need had ended, the gap is logged."""
        if getattr(entity, "need_ended", None) is None:
            return
        w = self.world
        w.note(
            "held_past_need",
            thing=entity.id,
            unit=entity.unit,
            seconds=w.clock.now - entity.need_ended,
        )
        w._set(w.truth.require(type(entity), entity.id), need_ended=None)

    def past_need(self, unit: str, kind: str) -> list[str]:
        """Things of a kind in a unit held past their need: for a wait's log entry."""
        return sorted(
            e.id
            for e in self.world.truth.all(Equipment)
            if e.equipment_kind == kind
            and (e.unit == unit or e.lent_to == unit)
            and e.need_ended is not None
        )

    # ---------------------------------------------------------- not where recorded

    def moved(self, item: Equipment, to: str | None) -> dict[str, Any]:
        """Fields to set when a device moves: whether the record keeps up is the plug-in's."""
        w = self.world
        if to == item.location or not w.params.has(P_FIND):
            return {}
        if w.plugins.upkeep.location_recorded(f"{item.id}@{int(w.clock.now)}", w.rng):
            return {"recorded_at": None}
        return {"recorded_at": item.recorded_at or item.location}

    def find_time(self, equipment: list[Equipment], state: StepState) -> float:
        """Time to find the mobile devices a step takes: more when the record is wrong."""
        w = self.world
        if not w.params.has(P_FIND):
            return 0.0
        seconds = 0.0
        for item in equipment:
            spec = w.kits.get((item.unit, item.equipment_kind))
            if spec is None or spec.mobility != "mobile":
                continue
            found = w.params.duration(P_FIND, "find", item.id, state.id)
            wrong = item.recorded_at is not None
            if wrong and w.params.has(P_FIND_WRONG):
                found += w.params.duration(P_FIND_WRONG, "find-wrong", item.id, state.id)
            w.note("device_sought", equipment=item.id, seconds=found, record_wrong=wrong)
            seconds += found
        return seconds

    # ------------------------------------------------------- things that travel

    def gives(self, step: Step, case: Case) -> None:
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if patient is None or not step.gives:
            return
        things = {**patient.things, **dict.fromkeys(step.gives, case.unit)}
        w._set(patient, things=things)

    def arrived(self, patient_id: str, unit: str) -> None:
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or not patient.things:
            return
        things = dict(patient.things)
        for thing, where in sorted(patient.things.items()):
            if where in (unit, "late", "fetching"):
                continue
            how = w.plugins.upkeep.follows(thing, patient_id, w.rng)
            if how == "now":
                things[thing] = unit
                continue
            w.note("thing_left_behind", subject=patient_id, thing=thing, unit=where, how=how)
            things[thing] = where if how == "asked" else "late"
            if how == "late":
                self._send(patient_id, thing)
        w._set(patient, things=things)

    def _send(self, patient_id: str, thing: str) -> None:
        w = self.world
        seconds = w.params.duration(P_THING, thing, patient_id) if w.params.has(P_THING) else 0.0
        w.clock.schedule_event(seconds, E_THING, {"patient": patient_id, "thing": thing})

    def _on_thing(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        if patient is None or patient.unit is None:
            return
        thing = str(payload["thing"])
        w._set(patient, things={**patient.things, thing: patient.unit})
        w.note("thing_arrived", subject=patient.id, thing=thing, unit=patient.unit)
        w._dispatch(patient.unit)

    def things_here(self, step: Step, case: Case) -> bool:
        if not step.needs_things:
            return True
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if patient is None:
            return True
        missing = [t for t in step.needs_things if patient.things.get(t) != case.unit]
        for thing in missing:
            where = patient.things.get(thing)
            if where not in (None, "late", "fetching", case.unit):
                w._set(patient, things={**patient.things, thing: "fetching"})
                patient = w.truth.require(Patient, patient.id)
                w.note("thing_asked_for", subject=patient.id, thing=thing, unit=case.unit)
                self._send(patient.id, thing)
        if missing:
            w._note_wait(case, step, "things", things=missing)
        return not missing


__all__ = ["E_DUE", "QUEUED", "READY", "Upkeep"]
