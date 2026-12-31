# SPDX-License-Identifier: Apache-2.0
"""The world: general capabilities in which any hospital is described (ARCHITECTURE §6).

Work (steps, chains, cases), facility (places and equipment), people, patients, demand,
placement and booking, and disruptions. None of it knows what kind of unit it is serving: a unit
is whatever the loaded content says it is.

How the world is written (Choice 1, and what makes snapshots work):

* **All state is in the truth store**, and changes only through its one door.
* **Everything scheduled is data** — an event kind and a payload, run by a handler registered
  here — never a stored function.
* **Every random value is a named draw**, keyed by what it is for.

So a world built from the same packages and loaded from a snapshot carries on exactly where the
snapshot was taken.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from typing import Any

from wardsim_content.loader import Package
from wardsim_content.schema import (
    AsksFor,
    Chain,
    Demand,
    Measure,
    Parameter,
    Step,
    UnitDefinition,
    Vocabulary,
    VocabularyKind,
)
from wardsim_kernel.truth import create, remove, update
from wardsim_plugins.interfaces import (
    INTERFACES,
    Ask,
    CaseloadView,
    CoverCandidate,
    JourneyOption,
    LendCandidate,
    MessageView,
    MoveAnswer,
    MoveView,
    PersonView,
    RateCurve,
    ReadyStep,
    RecordReader,
    WaitContext,
)

from wardsim_kernel import EntryKind, Kernel, Visibility
from wardsim_plugins import PluginSet
from wardsim_world import measures as measuring
from wardsim_world.attention import Attention
from wardsim_world.course import Courses
from wardsim_world.entities import (
    CANCELLED,
    DONE,
    IN_PROGRESS,
    QUEUED,
    READY,
    WAITING,
    Booking,
    Case,
    Closure,
    DemandFactor,
    Equipment,
    Intention,
    Message,
    Patient,
    Person,
    Place,
    Request,
    Result,
    Staffing,
    StepState,
    Tally,
    register_all,
)
from wardsim_world.foretelling import Foretelling
from wardsim_world.intentions import Intentions, result_of
from wardsim_world.knowing import Knowledge
from wardsim_world.leaving import Leaving
from wardsim_world.parameters import UNIT_SECONDS, Parameters, quantile
from wardsim_world.placing import Placing
from wardsim_world.practice import Practice
from wardsim_world.readings import Readings
from wardsim_world.results import Results
from wardsim_world.state import States
from wardsim_world.teams import Teams
from wardsim_world.timing import Timing
from wardsim_world.upkeep import Upkeep

DAY = 86400.0
HOUR = 3600.0
STAND_IN = "stand-in"

E_FINISH = "work.finish"
E_DEADLINE = "work.deadline"
E_LOOK = "work.look"
E_ARRIVAL = "demand.arrival"
E_SHIFT = "people.shift"
E_STAND_IN_DONE = "demand.stand_in_done"
E_BEGIN_SERVICE = "demand.begin_service"
E_DISRUPTION = "disruption.apply"
E_BOOKING_DUE = "booking.due"
E_REPLY = "people.reply"
E_WAIT = "work.wait_check"
E_RETIRE = "work.retire"
E_STAFF_ARRIVE = "people.arrive"
E_STAFF_RETURN = "people.return"
E_HANDOVER = "people.handover"
E_HANDOVER_END = "people.handover_end"
E_BREAK = "people.break"
E_BREAK_END = "people.break_end"
E_FETCHED = "equipment.fetched"
E_RETURNED = "equipment.returned"
E_FAULT = "equipment.fault"
E_MAINTENANCE = "equipment.maintenance"
E_BACK = "equipment.back"
E_CLEANED = "equipment.cleaned"
E_PATIENT_ARRIVES = "demand.patient_arrives"
E_BOOKING_DAY = "booking.day"
E_REOPEN = "disruption.reopen"
E_RETIRE_MESSAGE = "world.retire_message"
E_BOOKED_ARRIVAL = "booking.arrival"
E_ESCORT_BACK = "people.escort_back"
YEAR = 365.25 * DAY
#: A hospital parameter: how long fetching a device from another unit takes (H34). Without it,
#: the travel table's time between the two units.
P_FETCH = "equipment-fetch-time"
#: Behaviour parameters that turn the frictions of a shift on (H33). Absent, they are off.
P_HANDOVER, P_BREAK_LENGTH, P_BREAKS, P_BREAK_TAKEN = (
    "handover-per-patient",
    "break-length",
    "breaks-per-shift",
    "break-taken-share",
)
#: The actor named on the log entries that retire finished things from memory.
RETIRE = "retire"
#: The urgency of work someone rang about (part 6): ahead of any acuity or visibility.
HASTENED = 1000.0
#: What a place held for a patient elsewhere is owned by until they come (H41).
RESERVED = "reserved:"


class WorldError(Exception):
    """Something the world cannot do with the content it was given."""


@dataclass(frozen=True)
class RunClock:
    """How simulated seconds map to the calendar: the weekday and time of day of second zero."""

    start_weekday: int = 0
    start_second_of_day: float = 0.0
    #: The calendar day of second zero, as a date ordinal; 0 if none was given (H39).
    start_ordinal: int = 0

    def weekday(self, sim: float) -> int:
        return (self.start_weekday + int((sim + self.start_second_of_day) // DAY)) % 7

    def second_of_day(self, sim: float) -> float:
        return (sim + self.start_second_of_day) % DAY


class World:
    """A hospital, running."""

    def __init__(
        self,
        kernel: Kernel,
        plugins: PluginSet,
        hospital: Package,
        population: Package,
        behaviour: Package,
        vocabularies: dict[VocabularyKind, Vocabulary],
        *,
        calendar: RunClock | None = None,
        parameters: dict[str, Parameter] | None = None,
        retire_finished: bool = True,
        answered_kept_seconds: float | None = None,
    ) -> None:
        if hospital.hospital is None or population.population is None:
            raise WorldError("a world needs a hospital package and a population package")
        self.kernel = kernel
        #: A set-up made for showing, not calibrated to a hospital (part 5, H95).
        self.demonstration = any(
            p.manifest.demonstration for p in (hospital, population, behaviour)
        )
        #: Whether what is finished leaves memory once it is in the log (H27). Always on in a
        #: run; off only in small test worlds that inspect finished things in the store.
        self.retire_finished = retire_finished
        #: How long an answered message stays in memory: a run setting (E11).
        if answered_kept_seconds is None:
            from wardsim_content.offsets import parse_duration
            from wardsim_content.schema import MemorySection

            answered_kept_seconds = parse_duration(MemorySection().answered_messages_kept)
        self.answered_kept_seconds = answered_kept_seconds
        self.clock = kernel.clock
        self.truth = kernel.truth
        self.rng = kernel.randomness
        self.plugins = plugins
        self.calendar = calendar or RunClock()
        self.hospital = hospital.hospital
        self.population = population.population
        self.units: dict[str, UnitDefinition] = {
            u.id: hospital.units[u.definition] for u in self.hospital.units
        }
        # The resolved set if one was given (after a run's overrides); otherwise the packages'.
        self.params = Parameters(
            parameters
            if parameters is not None
            else {**hospital.parameters, **population.parameters, **behaviour.parameters},
            self.rng,
        )
        # A plug-in that wants numbers reads them from the run's parameters, never from itself.
        for name in INTERFACES:
            configure = getattr(getattr(plugins, name), "configure", None)
            if configure is not None:
                configure(self.params)
        #: Looks already asked for, so a unit is not asked to look twice at the same moment.
        self._looks: set[tuple[str, float]] = set()
        self.vocabularies = vocabularies
        needs = vocabularies.get(VocabularyKind.NEEDS)
        #: For each need, its values in the order the vocabulary lists them (most urgent first).
        self.need_values = {e.code: e.values for e in needs.entries} if needs else {}
        #: Factors applied to demand sources by disruptions.
        self._chains: dict[tuple[str, str], Chain] = {
            (unit_id, chain.chain): chain
            for unit_id, definition in self.units.items()
            for chain in definition.chains
        }
        self._stand_ins = {s.service: s for s in self.hospital.stand_ins}
        #: Units some demand of which is set off for only when a place there is free (part 6).
        self._await_place = {
            unit_id
            for unit_id, definition in self.units.items()
            if any(d.waits_for_place for d in definition.demand)
        }
        self._dispatching: set[str] = set()
        self._dirty: set[str] = set()
        #: The record as staff can read it. Set by whatever keeps the record; ``None`` until then.
        self.record: RecordReader | None = None
        #: What the record says of a place or a piece of equipment — its state and whether it is
        #: in use — which may be behind the truth. Set by whatever keeps the record.
        self.record_says: Callable[[str], dict[str, str] | None] | None = None
        #: Steps already noted as passed over because the record was behind.
        self._misled: set[str] = set()
        #: Told when content says something is to be written down: ``(template, context)``.
        self.document_listeners: list[Callable[[str, dict[str, Any]], None]] = []
        #: Told when a request for a service has been answered in full.
        self.request_listeners: list[Callable[[Request], None]] = []
        #: Told when a message lands in someone's inbox: the message id.
        self.message_listeners: list[Callable[[str], None]] = []
        #: Told when a person has answered a message: the message id.
        self.reply_listeners: list[Callable[[str], None]] = []
        #: Told when a person has checked a thing and seen it as it is (H39): its id.
        self.check_listeners: list[Callable[[str], None]] = []
        #: Needs that some step finds out (H27): until it is done they cannot order a queue.
        self._found_by_a_step = {
            need
            for definition in self.units.values()
            for chain in definition.chains
            for step in chain.steps
            for need in step.finds
        }
        #: Each unit's definition, by unit id: what a kind's ``lend_to`` may name (H34).
        self.hospital_units = {u.id: u.definition for u in self.hospital.units}
        #: What each unit's content says of each kind of device it has (H34).
        self.kits = {
            (unit_id, kit.kind): kit
            for unit_id, definition in self.units.items()
            for kit in definition.equipment
        }
        #: Each unit's caseloads (H31), with their limits read once.
        self.caseloads = {
            unit_id: [
                (load, int(self.params.fixed(load.limit[6:]))) for load in definition.caseload
            ]
            for unit_id, definition in self.units.items()
            if definition.caseload
        }
        #: The causes a case's present spell of waiting has been noted for, so each is logged
        #: once a spell (E12): cleared when one of its steps starts.
        self._noted_waits: dict[str, set[str]] = {}
        #: Steps someone has already been seen to notice (H33), so it is logged once.
        self._noticed: set[str] = set()
        # What is noted is kept in a snapshot, so a run resumed from one does not log it again.
        kernel.register_part("world_notes", self._dump_notes, self._load_notes)
        #: Named points some wait is counted from (H27): only these are kept on the subject.
        self._anchor_points = {
            point
            for definition in self.units.values()
            for chain in definition.chains
            for step in chain.steps
            if step.time_limit is not None and (point := step.time_limit.anchor_point()) is not None
        }

        register_all(self.truth)
        # Every entry says what it involves, worked out where it is made (H37).
        kernel.recorder.involvement = self._involves
        for kind, handler in (
            (E_FINISH, self._on_finish),
            (E_DEADLINE, self._on_deadline),
            (E_LOOK, self._on_look),
            (E_ARRIVAL, self._on_arrival),
            (E_SHIFT, self._on_shift),
            (E_STAND_IN_DONE, self._on_stand_in_done),
            (E_BEGIN_SERVICE, self._on_begin_service),
            (E_DISRUPTION, self._on_disruption),
            (E_BOOKING_DUE, self._on_booking_due),
            (E_REPLY, self._on_reply),
            (E_WAIT, self._on_wait),
            (E_RETIRE, self._on_retire),
            (E_STAFF_ARRIVE, self._on_staff_arrive),
            (E_STAFF_RETURN, self._on_staff_return),
            (E_HANDOVER, self._on_handover),
            (E_HANDOVER_END, self._on_handover_end),
            (E_BREAK, self._on_break),
            (E_BREAK_END, self._on_break_end),
            (E_FETCHED, self._on_fetched),
            (E_RETURNED, self._on_returned),
            (E_FAULT, self._on_fault),
            (E_MAINTENANCE, self._on_maintenance),
            (E_BACK, self._on_back),
            (E_CLEANED, self._on_cleaned),
            (E_PATIENT_ARRIVES, self._on_patient_arrives),
            (E_BOOKING_DAY, self._on_booking_day),
            (E_REOPEN, self._on_reopen),
            (E_RETIRE_MESSAGE, self._on_retire_message),
            (E_BOOKED_ARRIVAL, self._on_booked_arrival),
            (E_ESCORT_BACK, self._on_escort_back),
        ):
            self.clock.register_handler(kind, handler)
        #: Teams responsible for patients apart from where they lie (part 2.5, M3).
        self.teams = Teams(self)
        #: Facts, their records, and who knows them (part 2.5, M5).
        self.knowledge = Knowledge(self)
        #: Loops that may never close, things needed to finish, documents (part 2.5, M6).
        self.intentions = Intentions(self)
        #: Timetables, windows, two together, conditions on a slot (part 2.5, M7).
        self.timing = Timing(self)
        #: Dues, things in force until ended, things not where recorded, things that travel (M8).
        self.upkeep = Upkeep(self)
        #: A condition that changes, and a signal that may not be answered (part 2.5, M9).
        self.courses = Courses(self)
        self.states = States(self)
        self.readings = Readings(self)
        self.practice = Practice(self)
        self.leaving = Leaving(self)
        #: Finding a place, keeping it and moving to it (part 6, stage C).
        self.placing = Placing(self)
        #: When someone is expected to leave, as it is written down (part 6, stage C).
        self.foretelling = Foretelling(self)
        #: Tests taken from patients, and who hears of the results (part 6, stage D).
        self.results = Results(self)
        #: What a message costs the one who gets it (part 2.5, M11).
        self.attention = Attention(self)

    # ====================================================================== set-up

    def build(self) -> None:
        """Create the hospital as it stands at the start of a run: places, equipment and people.

        Called once for a run that starts from nothing. A run that starts from a snapshot loads
        these from it instead.
        """
        for instance in self.hospital.units:
            definition = self.units[instance.id]
            states = {p.kind: (p.states[0] if p.states else "") for p in definition.places}
            for place_kind, count in sorted(instance.places.items()):
                for i in range(1, count + 1):
                    self._create(
                        Place(
                            f"{instance.id}/{place_kind}-{i}",
                            unit=instance.id,
                            place_kind=place_kind,
                            state=states.get(place_kind, ""),
                        )
                    )
            kit_states = {e.kind: (e.states[0] if e.states else "") for e in definition.equipment}
            for kit, count in sorted(instance.equipment.items()):
                spec = self.kits.get((instance.id, kit))
                for i in range(1, count + 1):
                    # A mobile device starts in its unit's store; a fixed one stands at its place.
                    where = (
                        f"{instance.id}/{spec.at}-{i}"
                        if spec and spec.at is not None
                        else instance.id
                    )
                    self._create(
                        Equipment(
                            f"{instance.id}/{kit}-{i}",
                            unit=instance.id,
                            equipment_kind=kit,
                            state=kit_states.get(kit, ""),
                            location=where,
                        )
                    )
            for role, shifts in sorted(instance.staff.items()):
                for shift, given in sorted(shifts.items()):
                    count = int(self.params.fixed(given[6:])) if isinstance(given, str) else given
                    for i in range(1, count + 1):
                        person = f"{instance.id}/{role}/{shift}-{i}"
                        held = set(self.hospital.role_qualifications.get(role, ()))
                        for code, by_role in instance.qualified.items():
                            if i <= by_role.get(role, {}).get(shift, 0):
                                held.add(code)
                        self._create(
                            Person(
                                person,
                                unit=instance.id,
                                roles=(role,),
                                shift=shift,
                                on_shift=self._in_shift(shift, self.clock.now),
                                variation=self._variation(person),
                                qualifications=tuple(sorted(held)),
                                home_unit=instance.id,
                                may_work_in=tuple(instance.may_work_in.get(role, ())),
                            )
                        )
        for unit_id in sorted(self.caseloads):
            self._restaff(unit_id)
        for member in self.truth.all(Person):
            if member.on_shift:
                self._schedule_breaks(member)
        for device in self.truth.all(Equipment):
            self._schedule_fault(device)
            self._schedule_maintenance(device, first=True)
        for name in sorted(self.hospital.shifts):
            for at in self._shift_boundaries(name, self.clock.now):
                self.clock.schedule_event(at - self.clock.now, E_SHIFT, {"shift": name})
        for source in self.population.sources:
            if source.kind == "arrival":
                self._schedule_arrival(source.source, 0, self.clock.now)
            elif source.kind == "booking":
                # Today's sessions and tomorrow's are booked now; each midnight the day after.
                today = self.clock.now - self.calendar.second_of_day(self.clock.now)
                self._book_day(source.source, today)
                self._book_day(source.source, today + DAY)
                self.clock.schedule_event(
                    today + DAY - self.clock.now, E_BOOKING_DAY, {"source": source.source}
                )
        self.foretelling.start()
        self.results.start()

    def _variation(self, person: str) -> float:
        if not self.params.has("person-variation"):
            return 1.0
        sigma = self.params.fixed("person-variation")
        return float(self.rng.named("person", person, "variation").lognormal(0.0, sigma))

    # ============================================================== small helpers

    def _create(self, entity: Any, actor: str = "world") -> None:
        self.truth.submit(create(entity, actor=actor))

    def _set(self, entity: Any, actor: str = "world", **fields: Any) -> None:
        self.truth.submit(update(entity.kind, entity.id, actor=actor, **fields))

    def note(self, event: str, **detail: Any) -> None:
        """Record something that happened which is not itself a change to an entity."""
        self.kernel.recorder.record(
            EntryKind.TRUTH, {"event": event, **detail}, visibility=Visibility.INTERNAL
        )

    def chain(self, unit: str, name: str) -> Chain:
        try:
            return self._chains[(unit, name)]
        except KeyError:
            raise WorldError(f"unit '{unit}' has no chain '{name}'") from None

    def _step_def(self, state: StepState) -> Step:
        case = self.truth.require(Case, state.case)
        return next(s for s in self.chain(case.unit, case.chain).steps if s.step == state.name)

    def steps_of(self, case_id: str) -> list[StepState]:
        return self.truth.query(StepState, case=case_id)

    # ===================================================================== people

    def _in_shift(self, shift: str, sim: float) -> bool:
        spec = self.hospital.shifts.get(shift)
        if spec is None:
            return True
        from wardsim_content.offsets import parse_time_of_day

        start, end = parse_time_of_day(spec.start), parse_time_of_day(spec.end)
        now = self.calendar.second_of_day(sim)
        if start == end or (start == 0 and end >= DAY):
            within = True
        else:
            within = start <= now < end if start < end else (now >= start or now < end)
        if not within or not spec.days:
            return within
        # Shifts by day of the week (M10): the day it started is one of its days.
        began = sim if (start < end or now >= start) else sim - DAY
        return self.calendar.weekday(began) in self._shift_days(shift)

    def _shift_days(self, shift: str) -> frozenset[int]:
        from wardsim_world.parameters import _DAYS

        spec = self.hospital.shifts[shift]
        return frozenset(_DAYS.index(d.lower()[:3]) for d in spec.days)

    def _shift_boundaries(self, shift: str, sim: float) -> list[float]:
        """The next start and the next end of a shift, as simulated times."""
        from wardsim_content.offsets import parse_time_of_day

        spec = self.hospital.shifts[shift]
        start, end = parse_time_of_day(spec.start), parse_time_of_day(spec.end) % DAY
        now = self.calendar.second_of_day(sim)
        if start == end:
            # Round the clock: no edges, unless it runs only on some days (M10): then its start.
            return [sim + ((start - now) % DAY or DAY)] if spec.days else []
        return sorted(sim + ((edge - now) % DAY or DAY) for edge in {start, end})

    def _on_shift(self, payload: dict[str, Any]) -> None:
        shift = str(payload["shift"])
        working = self._in_shift(shift, self.clock.now)
        units = set()
        for person in self.truth.all(Person):
            if person.shift == shift and person.on_shift != working:
                # Someone in the middle of a step, or held by a case, stays until released; the
                # time past the end of their shift is recorded, and named (H33).
                self._set(
                    person,
                    on_shift=working,
                    shift_edge=self.clock.now,
                    staying_late=(not working and person.status == "busy"),
                    break_due=None,
                )
                units.add(person.unit)
                if working:
                    # Back on shift: whatever was waiting in their inbox is got to now.
                    for message_id in person.inbox:
                        self._schedule_reply(message_id)
                    self.knowledge.back_on_shift(person.id)
                    self.intentions.back_on_shift(person.id)
                    self._schedule_breaks(self.truth.require(Person, person.id))
        for at in self._shift_boundaries(shift, self.clock.now)[:1]:
            self.clock.schedule_event(at - self.clock.now, E_SHIFT, {"shift": shift})
        if working:
            self._escort_next()
        self.teams.shift_changed(units)
        if self.params.has(P_HANDOVER) and units:
            # Once every shift that changes now has changed: pair who leaves with who arrives.
            self.clock.schedule_event(0.0, E_HANDOVER, {"units": sorted(units)})
            return
        for unit in sorted(units):
            self._restaff(unit)
        for unit in sorted(units):
            self._dispatch(unit)

    def location_of(self, person_id: str) -> str:
        """Derived, not stored: the place of their current step, otherwise "on the unit"."""
        person = self.truth.require(Person, person_id)
        if person.step:
            step = self.truth.get(StepState, person.step)
            if step and step.place:
                return step.place
        return person.at or person.unit

    def _view(self, person: Person) -> PersonView:
        return PersonView(
            id=person.id,
            roles=person.roles,
            on_shift=person.on_shift,
            attention="free" if person.status == "free" else "busy",
            variation=person.variation,
            knowledge=person.knowledge,
        )

    # ======================================================================= work

    def start_case(
        self,
        unit: str,
        chain_name: str,
        subject_kind: str,
        subject: str,
        *,
        service: str | None = None,
        request: str | None = None,
        booking: str | None = None,
        held: tuple[str, ...] = (),
        advance: bool = True,
    ) -> str:
        """Start one chain running for one subject. Returns the case id. With ``advance`` false
        nothing is made ready yet: a patient still on their way (H36)."""
        chain = self.chain(unit, chain_name)
        case_id = f"case/{subject}/{self._next_number(Case, subject)}"
        self._create(
            Case(
                case_id,
                unit=unit,
                chain=chain_name,
                subject_kind=subject_kind,
                subject=subject,
                service=service,
                request=request,
                booking=booking,
                held=held,
                started=self.clock.now,
            )
        )
        for step in chain.steps:
            self._create(
                StepState(f"{case_id}/{step.step}", unit=unit, case=case_id, name=step.step)
            )
        if self.upkeep.dues:
            self.upkeep.begin(self.truth.require(Case, case_id))
        if self.placing.on:
            self.placing.search_begun(self.truth.require(Case, case_id))
        if advance:
            self._advance(case_id)
        return case_id

    def _advance(self, case_id: str) -> None:
        """Make ready every step whose earlier steps are done."""
        case = self.truth.require(Case, case_id)
        if case.status != "active":
            return
        chain = self.chain(case.unit, case.chain)
        states = {s.name: s for s in self.steps_of(case_id)}
        for step in chain.steps:
            state = states[step.step]
            if state.status != WAITING:
                continue
            if all(states[a].status == DONE for a in step.after):
                if not self._applies(step, case):
                    # Not for this patient: skipped, and what waits on it can go ahead.
                    self._set(state, status=DONE, finished=self.clock.now)
                    self.note("skipped", step=state.id)
                    self._advance(case_id)
                    return
                self._set(state, status=READY, ready_since=self.clock.now)
                self._arm_deadline(case, step, state.id)
                if step.together is not None:
                    self.timing.became_ready(self.truth.require(StepState, state.id), step, case)
                if step.reserves is not None and case.subject_kind == "patient":
                    # A place asked for in a unit of a service: the decision to admit (M3).
                    self.teams.asked(step.reserves.service, case.subject)
        if all(s.status in (DONE, CANCELLED) for s in self.steps_of(case_id)):
            self._end_case(case_id, None)
            return
        self._seat(case)
        self._dispatch(case.unit)

    def _booked_at_work(self, case: Case, step: Step) -> bool:
        """Is everyone a booking names for this step at work? A step waits for the person booked,
        who does not start it from home (the fourth review of part 2.5); one already begun they
        finish, staying late, as anyone does."""
        booking = self.truth.get(Booking, case.booking) if case.booking else None
        if booking is None:
            return True
        for role, binding in step.who_binding.items():
            person = self.truth.get(Person, booking.people.get(role, ""))
            if binding == "booked" and person is not None and not person.on_shift:
                self._note_wait(case, step, "booked_off_shift", role=role, person=person.id)
                return False
        return True

    def _skip(self, state: StepState) -> None:
        """Mark a step done without doing it (M7), and let what waits on it go ahead."""
        if state.deadline_event is not None:
            self.clock.cancel(state.deadline_event)
        self._set(state, status=DONE, finished=self.clock.now, deadline_event=None)
        self.note("skipped", step=state.id)
        self._advance(state.case)

    def _slot_lost_now(self, case: Case) -> bool:
        """A booked slot has come and a condition it needs is not met (M7): the slot is lost and
        booked again a day later; the case waits for the new one."""
        booking = self.truth.get(Booking, case.booking or "")
        if booking is None or booking.start > self.clock.now:
            return False
        unmet = self.timing.slot_unmet(booking)
        if unmet is None:
            return False
        new = self._rebook(booking, unmet)
        # The waiting case takes the new slot: it is that case's, already begun, so its own due
        # moment starts nothing (the review of part 2.5, finding 6).
        self._set(self.truth.require(Booking, new), status="started", case=case.id)
        self._set(self.truth.require(Case, case.id), booking=new)
        self._look_at(case.unit, self.truth.require(Booking, new).start)
        return True

    def _rebook(self, booking: Booking, unmet: str) -> str:
        self._set(booking, status="lost")
        new = self.book(
            booking.unit,
            booking.service,
            booking.subject,
            booking.start + DAY,
            people=dict(booking.people),
            slot_owner=booking.slot_owner,
        )
        self.note(
            "slot_lost",
            booking=booking.id,
            subject=booking.subject,
            unit=booking.unit,
            cause=f"not ready: {unmet}",
            rebooked=new,
        )
        return new

    def _applies(self, step: Step, case: Case) -> bool:
        """Is this step done for this case at all? A chain reads what the population drew."""
        if not step.only_if:
            return True
        patient = self.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        if patient is None:
            return False
        for need, values in step.only_if.items():
            value = (
                patient.acuity if need == self._acuity_need(patient) else patient.needs.get(need)
            )
            if value not in values:
                return False
        return True

    # -------------------------------------------------------------- time limits

    def _arm_deadline(self, case: Case, step: Step, state_id: str) -> None:
        if step.time_limit is None:
            return
        deadline = step.time_limit.deadline
        now = self.clock.now
        if deadline is None:
            # A hazard: looked at once for each hour waited — counted from a named point the
            # subject reached, if the time limit names one, otherwise from now.
            since = self._reached(case, step.time_limit.hazard_from)
            hour, at = 1, now + HOUR
            if since is not None and since <= now:
                hour = int((now - since) // HOUR) + 1
                at = since + hour * HOUR
            event = self.clock.schedule_event(at - now, E_WAIT, {"step": state_id, "hour": hour})
            self._set(self.truth.require(StepState, state_id), deadline_event=event)
            return
        offset = self._ref_seconds(deadline.offset, case, step, "deadline")
        if deadline.anchor.startswith("point:"):
            since = self._reached(case, deadline.anchor)
            at = (since if since is not None else now) + offset
        elif deadline.anchor == "ready":
            at = now + offset
        elif deadline.anchor == "booked_start":
            booking = self.truth.get(Booking, case.booking) if case.booking else None
            at = (booking.start if booking else now) + offset
        elif deadline.anchor == "time_of_day":
            at = now + ((offset - self.calendar.second_of_day(now)) % DAY)
        else:  # the end of the staffed hours of the place the step needs
            at = self._staffed_hours_end(case.unit, step, now) + offset
        event = self.clock.schedule_event(max(0.0, at - now), E_DEADLINE, {"step": state_id})
        self._set(self.truth.require(StepState, state_id), deadline_event=event)

    def _reached(self, case: Case, anchor: str | None) -> float | None:
        """When the subject first reached the point ``point:<code>`` names; ``None`` if it has
        not, or if no point is named. A wait counted from a point not reached starts now."""
        if anchor is None or not anchor.startswith("point:"):
            return None
        point = anchor[6:]
        if case.subject_kind == "patient":
            patient = self.truth.get(Patient, case.subject)
            if patient is not None and point in patient.reached:
                return patient.reached[point]
        return case.reached.get(point)

    def _staffed_hours_end(self, unit: str, step: Step, now: float) -> float:
        definition = self.units[unit]
        kind = step.where.kind if step.where else None
        place = next((p for p in definition.places if p.kind == kind), None)
        if place is None or place.staffed_hours is None:
            return now
        _, _, end = self.params.hours(place.staffed_hours[6:])
        return now + ((end - self.calendar.second_of_day(now)) % DAY)

    def _on_deadline(self, payload: dict[str, Any]) -> None:
        state = self.truth.get(StepState, str(payload["step"]))
        if state is None or state.status not in (READY, QUEUED) or state.started is not None:
            return  # it started in time, or the case has moved on
        step = self._step_def(state)
        assert step.time_limit is not None
        self.note("time_limit_passed", step=state.id, path=step.time_limit.otherwise)
        self._take_path(state.case, step.time_limit.otherwise)

    def _on_wait(self, payload: dict[str, Any]) -> None:
        """An hour more has been waited: ask the consequences plug-in what it leads to.

        The chance comes from the patient — drawn with them, from the population — and the wait
        is a real one, for a person or a place. Nothing here is clinical.
        """
        state = self.truth.get(StepState, str(payload["step"]))
        if state is None or state.status not in (READY, QUEUED) or state.started is not None:
            return
        step, hour = self._step_def(state), int(payload["hour"])
        limit = step.time_limit
        assert limit is not None and limit.hazard is not None
        case = self.truth.require(Case, state.case)
        patient = self.truth.get(Patient, case.subject)
        curve = patient.hazards.get(limit.hazard[5:], ()) if patient else ()
        hazard = curve[min(hour, len(curve)) - 1] if curve else 0.0
        wait = WaitContext(
            subject=case.subject,
            step=step.step,
            waited=hour * HOUR,
            alternative=limit.otherwise,
            hazard_per_hour=hazard,
            needs=dict(patient.needs) if patient else {},
        )
        result = self.plugins.consequences.consequence(wait, self.rng)
        paths = self.chain(case.unit, case.chain).paths
        if result is None or result.path not in paths:
            event = self.clock.schedule_event(HOUR, E_WAIT, {"step": state.id, "hour": hour + 1})
            self._set(state, deadline_event=event)
            return
        self.note("wait_ended", step=state.id, path=result.path, waited=hour * HOUR)
        if result.course and patient is not None:
            # Level B only: the default consequences plug-in never does this.
            self._set(patient, needs={**patient.needs, **result.course})
        self._take_path(state.case, result.path)

    # ----------------------------------------------------------------- durations

    def _ref_seconds(self, ref: str, case: Case, step: Step, what: str) -> float:
        """Resolve ``zero``, ``param:<name>`` or ``need:<code>`` to seconds for this case."""
        if ref == "zero":
            return 0.0
        if ref.startswith("need:"):
            patient = self.truth.get(Patient, case.subject)
            code = ref[5:]
            if patient is None or code not in patient.durations:
                raise WorldError(f"step '{step.step}' needs duration '{code}', which was not drawn")
            return patient.durations[code]
        name = ref[6:]
        parameter = self.params.get(name)
        key = None
        if parameter.keyed_by:
            patient = self.truth.get(Patient, case.subject)
            key = patient.needs.get(parameter.keyed_by) if patient else None
        # Named by subject, chain and step: the same subject gets the same value for the same
        # step whatever order things happen in, and whichever unit the step is done in.
        return self.params.duration(name, what, case.subject, case.chain, step.step, key=key)

    def _allowed_now(self, step: Step, case: Case | None = None) -> float:
        """Zero if the step may start now, otherwise the seconds until it may."""
        if step.not_before == "booked_start" and case is not None and case.booking:
            booking = self.truth.get(Booking, case.booking)
            if booking is not None and booking.start > self.clock.now:
                return booking.start - self.clock.now
        if step.when_allowed is None:
            return 0.0
        days, start, end = self.params.hours(step.when_allowed[6:])
        now = self.clock.now
        second, day = self.calendar.second_of_day(now), self.calendar.weekday(now)
        if day in days and start <= second < end:
            return 0.0
        for ahead in range(8):
            candidate = (day + ahead) % 7
            wait = ahead * DAY + start - second
            if candidate in days and wait > 0:
                return wait
        return DAY

    def could_begin(self, state: StepState, step: Step, case: Case) -> bool:
        """Whether a step could begin now, but for who and what it takes (part 6): its hours are
        open, nothing asked for elsewhere holds it, and it need not wait for the patient to be
        fit. If not, the unit is looked at again when that may have changed."""
        wait = 0.0 if state.opened else self._allowed_now(step, case)
        if wait > 0:
            self._look_at(case.unit, float(round(self.clock.now + wait)))
            return False
        if step.not_while_asked and self._asked_and_open(case, step):
            return False
        return step.when_fit is None or self.leaving.may_say(case, step)

    # ------------------------------------------------------------------ dispatch

    def _dispatch(self, unit: str) -> None:
        """Let free people take on ready work in a unit, until nothing more can start."""
        if unit in self._dispatching:
            self._dirty.add(unit)
            return
        self._dispatching.add(unit)
        try:
            for person in self.truth.query(Person, unit=unit, status="free"):
                if person.going_home:
                    self._go_home(person)  # free again, however: home first (E4)
            escort = self.hospital.travel.escort if self.hospital.travel else None
            if escort is not None and unit == escort.unit:
                # Whoever has just come free there, however (back from absence, a break or
                # handover, a finished step), takes those waiting to be moved first (E1).
                self._escort_next()
            team = self.teams.is_team_unit(unit)
            while True:
                self._dirty.discard(unit)
                progressed = self._start_unattended(unit)
                if team:
                    progressed = self.teams.start_team(unit) or progressed
                else:
                    progressed = self._start_attended(unit) or progressed
                if not progressed and unit not in self._dirty:
                    break
        finally:
            self._dispatching.discard(unit)
        if unit in self._await_place:
            self._depart_for_place(unit)
        self.teams.dispatch_for(unit)

    def _waiting_steps(self, unit: str) -> list[StepState]:
        steps = self.truth.query(StepState, unit=unit, status=READY)
        steps += self.truth.query(StepState, unit=unit, status=QUEUED)
        return sorted(steps, key=lambda s: (s.ready_since or 0.0, s.id))

    def _start_unattended(self, unit: str) -> bool:
        """Steps that need nobody start as soon as what else they need is there."""
        progressed = False
        for state in self._waiting_steps(unit):
            if not self._step_def(state).who and self._try_start(state, None):
                progressed = True
        return progressed

    def _start_attended(self, unit: str) -> bool:
        people = [p for p in self.truth.query(Person, unit=unit, status="free") if p.on_shift]
        heeds_record = bool(getattr(self.plugins.staff_rules, "heeds_record", False))
        for person in sorted(people, key=lambda p: p.id):
            candidates = []
            for state in self._waiting_steps(unit):
                step = self._step_def(state)
                if not set(step.who) & set(person.roles) or state.coming is not None:
                    continue
                case = self.truth.require(Case, state.case)
                if self.teams.on and not any(
                    self.teams.unit_may_fill(step, r, case) for r in step.who if r in person.roles
                ):
                    continue  # theirs to fill only from the patient's team
                if person.owner is not None and person.owner != case.id:
                    continue  # held by another case
                if not any(
                    self._may_do(person, case, step, r) for r in step.who if r in person.roles
                ):
                    self._note_unqualified(case, step)
                    continue  # another's patient, or work they are not qualified for
                if not self._may_choose(person, state):
                    continue  # put off by them for now, or declined by them (M4)
                ready = self._ready_view(state, step, case, person)
                if ready.record_ready is False and heeds_record:
                    self._note_misled(person, state, step, case)
                self._note_noticed(person, ready)
                candidates.append(ready)
            while candidates:
                view = self._view(person)
                choice = self.plugins.staff_rules.choose(
                    view, candidates, self.clock.now, self.record
                )
                if choice is None:
                    # They took nothing, though there is work in their role. A rule that has
                    # people look only now and then says when this one looks next.
                    next_look = getattr(self.plugins.staff_rules, "next_look", None)
                    at = next_look(view, candidates, self.clock.now) if next_look else None
                    if at is not None and at > self.clock.now:
                        self._look_at(unit, at)
                    break
                state = self.truth.require(StepState, choice)
                chosen = next(c for c in candidates if c.id == choice)
                if self._defers(person, state, chosen):
                    candidates = [c for c in candidates if c.id != choice]
                    continue
                if self._try_start(state, person):
                    return True  # the world changed; look again from the top
                candidates = [c for c in candidates if c.id != choice]
        return False

    def _refused_by(self, case: Case, step: Step) -> set[str]:
        """Who has declined this step, or put it off until later (M4): they are not drawn in to
        do it by someone else's choosing."""
        state = self.truth.get(StepState, f"{case.id}/{step.step}")
        if state is None or (not state.declined_by and not state.put_off):
            return set()
        later = {p for p, until in state.put_off.items() if until > self.clock.now}
        return set(state.declined_by) | later

    def _may_choose(self, person: Person, state: StepState) -> bool:
        if person.id in state.declined_by:
            return False
        until = state.put_off.get(person.id)
        return until is None or until <= self.clock.now

    def _defers(self, person: Person, state: StepState, ready: ReadyStep) -> bool:
        """Ask the deferral plug-in, once for each person and step, whether they put it off or
        decline it (M4). True if they do: the log says who, why, and who asked for the work."""
        if person.id in state.put_off:
            return False  # decided once already
        answer = self.plugins.deferral.decide(self._view(person), ready, self.rng)
        if not answer.declined and not answer.put_off_for:
            return False
        case = self.truth.require(Case, state.case)
        request = self.truth.get(Request, case.request) if case.request else None
        asker = request.from_unit if request is not None else None
        if answer.declined:
            self._set(state, declined_by=(*state.declined_by, person.id))
            self.note(
                "declined",
                step=state.id,
                person=person.id,
                reason=answer.reason,
                asker=asker,
                unit=case.unit,
            )
            if asker:
                self._dispatch(asker)
            self._declined_by_all(state)
            return True
        until = self.clock.now + float(answer.put_off_for or 0.0)
        self._set(state, put_off={**state.put_off, person.id: until})
        self.note(
            "put_off",
            step=state.id,
            person=person.id,
            reason=answer.reason,
            until=until,
            asker=asker,
            unit=case.unit,
        )
        self._look_at(case.unit, until)
        return True

    def _ready_view(
        self, state: StepState, step: Step, case: Case, person: Person | None = None
    ) -> ReadyStep:
        definition = self.units[case.unit]
        role = next(iter(step.who), "")
        booking = self.truth.get(Booking, case.booking) if case.booking else None
        ordering = step.ordering or definition.ordering
        request = self.truth.get(Request, case.request) if case.request else None
        ready = ReadyStep(
            id=state.id,
            role=role,
            ready_since=state.ready_since or 0.0,
            urgency=self._urgency_of(case),
            booked_start=booking.start if booking else None,
            ordering=ordering,
            asked_first=case.hastened is not None,
            record_ready=self._record_ready(case, step),
            relation=self._relation(person, case) if person is not None else "",
            source=self._source(case),
            waited_on=self._waited_on(case) if ordering == "waited_on_first" else None,
            can_wait=step.can_wait,
            service=case.service or "",
            pressing=str(request.terms.get("pressing") or "") if request is not None else "",
        )
        rank = self.plugins.work_order.rank(ready)
        return replace(ready, rank=rank) if rank else ready

    def _relation(self, person: Person, case: Case) -> str:
        """Whose patient this is, to this person (M4): ``other`` for a team's member and another
        team's patient, or for a unit's staff and a patient placed outside the unit's service."""
        patient = self.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        if patient is None:
            return ""
        if self.teams.is_team_unit(person.unit):
            if patient.team != person.unit:
                return "other"
            # Their team's, held for someone else: covering (M10).
            return "cover" if patient.regular not in (None, person.id) else "own"
        return "other" if patient.outside is not None and patient.outside == case.unit else "own"

    def _source(self, case: Case) -> str:
        if case.request:
            request = self.truth.get(Request, case.request)
            if request is not None and request.from_unit:
                return request.from_unit
        return "booking" if case.booking else "arrival"

    def _waited_on(self, case: Case) -> bool:
        """Does anything wait on this case's work? A step of the subject's waiting for this
        service, or a step waiting for a place of the kind this case is about (M4)."""
        if case.subject_kind == "place":
            place = self.truth.get(Place, case.subject)
            if place is None:
                return False
            for state in self._waiting_steps(place.unit):
                wanted = self._step_def(state).where
                if wanted is not None and wanted.kind == place.place_kind and state.case != case.id:
                    return True
            return False
        for other in self.truth.query(Case, subject=case.subject, status="active"):
            if other.id == case.id:
                continue
            for state in self.steps_of(other.id):
                if state.status in (READY, QUEUED, WAITING):
                    if self._step_def(state).waits_for == case.service:
                        return True
        return False

    def _record_ready(self, case: Case, step: Step) -> bool | None:
        """Does the record show a free place in the state this step needs? ``None`` if the step
        needs no place in a particular state, or its case already holds one."""
        wanted, says = step.where, self.record_says
        if says is None or wanted is None or wanted.state is None:
            return None
        places = [p for p in self.truth.query(Place, unit=case.unit) if p.place_kind == wanted.kind]
        if any(p.id in case.held for p in places):
            return None  # they are standing in it
        for place in places:
            shown = says(place.id)
            if shown and shown.get("state") == wanted.state and shown.get("status") == "free":
                return True
        return False

    def _note_misled(self, person: Person, state: StepState, step: Step, case: Case) -> None:
        """A person passed over work the truth would have let them start, because the record
        said otherwise. Written to the log once for each such step."""
        wanted = step.where
        if state.id in self._misled or wanted is None:
            return
        in_truth = any(
            p.place_kind == wanted.kind and p.state == wanted.state and p.status == "free"
            for p in self.truth.query(Place, unit=case.unit)
        )
        if in_truth:
            self._misled.add(state.id)
            self.note(
                "passed_over_on_record",
                step=state.id,
                person=person.id,
                needs=f"{wanted.kind} in state {wanted.state}",
                record="shows none free",
                truth="one is free",
            )

    def record_changed(self, unit: str) -> None:
        """Something has reached the record late. Whoever goes by the board may now act."""
        if unit in self.units:
            self._dispatch(unit)

    def _urgency_of(self, case: Case) -> float:
        """A due's urgency is its visibility (M8); anything else's, the patient's acuity. Work
        someone rang about comes before both (part 6)."""
        if case.hastened is not None:
            return HASTENED
        seen = self.upkeep.visibility(case) if self.upkeep.dues else None
        return seen if seen is not None else self._urgency(case)

    def _urgency(self, case: Case) -> float:
        """Higher goes first. From the patient's acuity: the vocabulary lists the most urgent
        value first. An acuity some step finds is not known until that step is done."""
        patient = self.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        if patient is None or not patient.acuity:
            return 0.0
        journey = next((j for j in self.population.journeys if j.journey == patient.journey), None)
        need = journey.acuity if journey else None
        values = self.need_values.get(need or "", ())
        if need in self._found_by_a_step and need not in patient.found:
            # Not found out yet (H27): they could be the sickest, so they come before anyone
            # whose urgency is known, and among themselves in the order they became ready.
            return float(len(values) + 1)
        if patient.acuity not in values:
            return 0.0
        return float(len(values) - values.index(patient.acuity))

    def _try_start(self, state: StepState, chooser: Person | None) -> bool:
        """Start a step if everything it needs is there at once: people, place and equipment."""
        step = self._step_def(state)
        case = self.truth.require(Case, state.case)
        if case.subject_kind == "patient":
            patient = self.truth.get(Patient, case.subject)
            if patient is not None and patient.transit_to is not None:
                return False  # not here yet (H36)
        wait = 0.0 if state.opened else self._allowed_now(step, case)
        if wait > 0:
            self.clock.schedule_event(wait, E_LOOK, {"unit": case.unit})
            return False
        if step.not_before == "booked_start" and case.booking and self._slot_lost_now(case):
            return False
        if step.window is not None:
            verdict = self.timing.check(state, step, case)
            if verdict == "skipped":
                self._skip(state)
                return False
            if verdict == "wait":
                return False
        if step.waits_for and not self._placement_answered(case, step.waits_for):
            return False
        if step.not_while_asked and self._asked_and_open(case, step):
            return False
        if step.when_fit is not None and not self.leaving.may_say(case, step):
            return False
        if step.needs and not self.intentions.needs_met(case, step):
            return False
        if step.needs_things and not self.upkeep.things_here(step, case):
            return False
        reservation: Place | None = None
        if step.reserves is not None:
            subject = (
                self.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
            )
            if subject is None or not subject.reserved:
                reservation = self._find_reservation(case, step)
                if reservation is None:
                    return False
            # Otherwise the place is held for them already: kept from a start that was
            # interrupted, it is not looked for again (E6).
        if step.needs_sign_off and step.needs_sign_off not in case.signed_off:
            self._note_wait(case, step, "sign_off", what=step.needs_sign_off)
            return False
        if state.last_workers and chooser is not None and chooser.id not in state.last_workers:
            # Taken over part-way (M5): what the last hands knew passes, or not, to the taker.
            self.knowledge.interrupted_restart(state, [chooser])
        if step.who_binding and not self._booked_at_work(case, step):
            return False
        if step.needs_known and not self.knowledge.ready(case, step):
            return False

        # People: every role at the same moment.
        workers: list[Person] = []
        for role in step.who[:1] if state.alone else step.who:
            person = self._person_for(case, step, role, chooser, workers)
            if person is None:
                return False
            workers.append(person)

        # A place of the right kind and state: the one the case already holds, or a free one.
        place: Place | None = None
        if step.where is not None:
            place = self._place_for(case, step.where.kind, step.where.state)
            if place is None:
                return False

        # Equipment likewise.
        equipment: list[Equipment] = []
        for item in step.with_what:
            found = self._equipment_for(case, item.kind, item.state, equipment)
            if found is None:
                self._note_device_wait(case, step, item.kind)
                return False
            equipment.append(found)
        # A fixed device is a place the patient goes to (H34): the step is done where it stands,
        # and waits while that place is in use by someone else.
        for found in equipment:
            spec = self.kits.get((found.unit, found.equipment_kind))
            if spec is None or spec.mobility != "fixed" or found.location is None:
                continue
            at = self.truth.get(Place, found.location)
            if at is None or (at.status != "free" and at.owner != case.id):
                return False
            if place is None:
                place = at

        # Everything is there. Take it.
        if reservation is not None:
            self._set(reservation, status="held", owner=f"{RESERVED}{case.subject}")
            patient = self.truth.get(Patient, case.subject)
            if patient is not None:
                self._set(patient, reserved=reservation.id)
            self.note(
                "place_reserved",
                place=reservation.id,
                subject=case.subject,
                case=case.id,
                unit=reservation.unit,
            )
            self.teams.placed(case, reservation)
            if self.placing.on and patient is not None and step.reserves is not None:
                self.placing.kept(case, step, reservation)
            if self._caseload_kinds(reservation.unit, reservation.place_kind):
                self._restaff(reservation.unit)
        for person in workers:
            self._set(person, status="busy", step=state.id)
        if place is not None:
            self._set(place, status="held", owner=case.id)
            if place.status == "free":
                self.placing.passes(place.unit)
            if self._caseload_kinds(case.unit, place.place_kind):
                self._restaff(case.unit)
            if case.seat is not None:
                self._unseat(case.id)  # off to their place: the seat is someone else's
        for item_ in equipment:
            spec = self.kits.get((item_.unit, item_.equipment_kind))
            moves = spec is None or spec.mobility == "mobile"
            # A mobile device goes to where the work is; a fixed one stays where it stands.
            where = place.id if (moves and place is not None) else item_.location
            self._set(
                item_,
                status="held",
                owner=case.id,
                location=where,
                **self.upkeep.moved(item_, where),
            )
        if state.deadline_event is not None:
            self.clock.cancel(state.deadline_event)
        duration = state.remaining
        if duration is None:
            duration = self._ref_seconds(step.how_long, case, step, "duration")
            if step.until_hastened and case.hastened is not None:
                duration = 0.0
            if workers and step.how_long.startswith("param:"):
                duration *= sum(p.variation for p in workers) / len(workers)
            if workers:
                # Reading owed, and the slowing of a heavy load (M11): nothing, by default.
                current = [self.truth.require(Person, p.id) for p in workers]
                duration = self.attention.owed_and_slowing(current, duration)
            if equipment:
                # Finding the devices first (M8): only where content gives a time to find one.
                duration += self.upkeep.find_time(equipment, state)
            time_taken = getattr(self.plugins.staff_rules, "time_taken", None)
            if workers and time_taken is not None:
                duration = time_taken(
                    self._view(workers[0]), state.id, duration, step.interruptible, self.rng
                )
        if state.status == READY:
            self._set(state, status=QUEUED, owner=workers[0].id if workers else None)
        # A step has started: the case's spell of waiting is over, and a cause met again later is
        # a new wait, noted again (E12).
        self._noted_waits.pop(case.id, None)
        finish = self.clock.schedule_event(duration, E_FINISH, {"step": state.id})
        first_start = state.started is None
        self._set(
            self.truth.require(StepState, state.id),
            status=IN_PROGRESS,
            owner=workers[0].id if workers else None,
            started=state.started if state.started is not None else self.clock.now,
            workers=tuple(p.id for p in workers),
            place=place.id if place else None,
            equipment=tuple(e.id for e in equipment),
            remaining=None,
            finish_event=finish,
            deadline_event=None,
            last_workers=(),
        )
        if first_start and (step.needs or self._intentions_open):
            self.intentions.step_started(self.truth.require(StepState, state.id), step, case)
        if first_start and step.judged is not None:
            self.leaving.step_started(self.truth.require(StepState, state.id), step, case)
        if first_start and step.points.start:
            self._reach(step.points.start, case, state.id, place.id if place else None)
        if first_start and step.documents_at_start:
            self._document(
                step.documents_at_start,
                case,
                step=state.id,
                place=place.id if place else None,
                author=workers[0].id if workers else "",
            )
        return True

    def _person_for(
        self, case: Case, step: Step, role: str, chooser: Person | None, taken: list[Person]
    ) -> Person | None:
        used = {p.id for p in taken}
        if self.teams.on:
            source = self.teams.source(step, role, case)
            if source == "nobody":
                self.teams.note_no_owner(case, step, role)
                return None
            if source in ("team", "team_or_unit"):
                member = self.teams.person_for(case, step, role, chooser, used)
                if member is not None or source == "team":
                    return member
                self.teams.note_unqualified_team(case, step, role)
        if step.who_binding.get(role) == "booked":
            booking = self.truth.get(Booking, case.booking) if case.booking else None
            booked = self.truth.get(Person, booking.people.get(role, "")) if booking else None
            if booked is not None and not booked.on_shift:
                return None  # gone home: see _booked_at_work
            if booked and booked.status == "free" and booked.id not in used:
                # The person booked must know what the step needs of them, like anyone else.
                return booked if self._knows_for(booked, case, step, role) else None
            return None
        if (
            chooser
            and role in chooser.roles
            and chooser.id not in used
            and self._may_do(chooser, case, step, role)
            and self._knows_for(chooser, case, step, role)
        ):
            return chooser
        refused = self._refused_by(case, step)
        people = [
            p
            for p in self.truth.query(Person, unit=case.unit, status="free")
            if role in p.roles
            and p.id not in used
            and p.id not in refused
            and p.owner in (None, case.id)
            and self._may_do(p, case, step, role)
            and self._knows_for(p, case, step, role)
        ]
        if not people and step.requires.get(role):
            self._note_wait(case, step, "qualification", role=role, needs=list(step.requires[role]))
        # Someone the case already holds comes first; otherwise someone on shift.
        held = [p for p in people if p.owner == case.id]
        free = [p for p in people if p.owner is None and p.on_shift]
        ordered = sorted(held, key=lambda p: p.id) + sorted(free, key=lambda p: p.id)
        return ordered[0] if ordered else None

    def _place_for(self, case: Case, kind: str, state: str | None) -> Place | None:
        places = [p for p in self.truth.query(Place, unit=case.unit) if p.place_kind == kind]
        mine = [p for p in places if p.owner == case.id and p.id in case.held]
        if case.subject_kind == "place":
            # Work on a place is done where the place is, whichever unit's it is (H41).
            subject = self.truth.get(Place, case.subject)
            if subject is not None and subject.place_kind == kind and subject not in places:
                places.append(subject)
            mine = [p for p in places if p.id == case.subject and p.status == "free"] or mine
        if case.subject_kind == "patient" and not mine:
            # A place held for this patient here, while they were elsewhere (H41), is theirs.
            patient = self.truth.get(Patient, case.subject)
            if patient is not None and patient.reserved:
                held = next((p for p in places if p.id == patient.reserved), None)
                if held is not None:
                    self._take_reservation(case, held, patient)
                    return held if state is None or held.state == state else None
        if not mine and not self._room_for(case, case.unit, kind):
            # Free places there may be; nobody has room for one more patient (H31).
            if any(p.status == "free" for p in places):
                self._note_wait(case, None, "no_staffed_place", place_kind=kind)
            return None
        pool = mine or [p for p in places if p.status == "free"]
        pool = [p for p in pool if state is None or p.state == state]
        return sorted(pool, key=lambda p: p.id)[0] if pool else None

    def _equipment_for(
        self, case: Case, kind: str, state: str | None, taken: list[Equipment]
    ) -> Equipment | None:
        used = {e.id for e in taken}
        # A unit's own devices at home, and any it has borrowed (H34).
        items = [
            e
            for e in self.truth.query(Equipment, unit=case.unit)
            if e.equipment_kind == kind and e.id not in used and e.lent_to is None
        ] + [
            e
            for e in self.truth.all(Equipment)
            if e.lent_to == case.unit and e.equipment_kind == kind and e.id not in used
        ]
        mine = [e for e in items if e.owner == case.id and e.id in case.held]
        pool = mine or [e for e in items if e.status == "free"]
        pool = [e for e in pool if state is None or e.state == state]
        if pool:
            return sorted(pool, key=lambda e: e.id)[0]
        if not any(e.owner == case.id and e.status == "fetching" for e in items):
            self._borrow(case, kind, state)
        return None

    def _borrow(self, case: Case, kind: str, state: str | None) -> None:
        """None of its own free: ask the lending plug-in whether to fetch one from elsewhere."""
        definition = self.hospital_units.get(case.unit)
        candidates = []
        for item in sorted(self.truth.all(Equipment), key=lambda e: e.id):
            spec = self.kits.get((item.unit, item.equipment_kind))
            if (
                item.equipment_kind != kind
                or item.unit == case.unit
                or item.status != "free"
                or item.lent_to is not None
                or spec is None
                or spec.mobility != "mobile"
                or (state is not None and item.state != state)
                or not ({case.unit, definition} & set(spec.lend_to))
            ):
                continue
            candidates.append(LendCandidate(item.id, item.unit, item.location or item.unit))
        if not candidates:
            return
        chosen = self.plugins.lending.source(case.unit, kind, candidates)
        if chosen is None:
            return
        item = self.truth.require(Equipment, chosen)
        seconds = self._fetch_time(item, case.unit)
        self._set(item, status="fetching", owner=case.id, lent_to=case.unit)
        self.note(
            "equipment_lent",
            equipment=item.id,
            owner=item.unit,
            to=case.unit,
            case=case.id,
            seconds=seconds,
        )
        self.clock.schedule_event(seconds, E_FETCHED, {"equipment": item.id})

    def _fetch_time(self, item: Equipment, to_unit: str) -> float:
        if self.params.has(P_FETCH):
            return self.params.duration(P_FETCH, "fetch", item.id, int(self.clock.now))
        return self._travel(item.unit, to_unit)

    def _on_fetched(self, payload: dict[str, Any]) -> None:
        item = self.truth.get(Equipment, str(payload["equipment"]))
        if item is None or item.status != "fetching" or item.lent_to is None:
            return
        self._set(item, status="free", owner=None, location=item.lent_to)
        self._dispatch(item.lent_to)

    def _on_returned(self, payload: dict[str, Any]) -> None:
        item = self.truth.get(Equipment, str(payload["equipment"]))
        if item is None or item.status != "returning":
            return
        self._set(item, status="free", lent_to=None, location=item.unit)
        self.note("equipment_returned", equipment=item.id, owner=item.unit)
        self._take_due(self.truth.require(Equipment, item.id))
        self._dispatch(item.unit)

    # ------------------------------------------------- faults and maintenance (H35)

    def _schedule_fault(self, item: Equipment) -> None:
        """When this device next fails: an exponential gap at its kind's yearly rate, named by
        the device and how many faults it has had."""
        spec = self.kits.get((item.unit, item.equipment_kind))
        if spec is None or spec.faults is None:
            return
        rate = self.params.fixed(spec.faults[6:]) / YEAR
        if rate <= 0:
            return
        import math

        draw = self.rng.uniform("fault", item.id, item.faults)
        self.clock.schedule_event(
            -math.log(1.0 - draw) / rate, E_FAULT, {"equipment": item.id, "n": item.faults}
        )

    def _schedule_maintenance(self, item: Equipment, *, first: bool = False) -> None:
        """Its next planned maintenance, known ahead: devices of a kind are spread across the
        interval, each at a phase of its own."""
        spec = self.kits.get((item.unit, item.equipment_kind))
        if spec is None or spec.maintenance_every is None or spec.maintenance_takes is None:
            return
        every = self.params.fixed_seconds(spec.maintenance_every[6:])
        if first:
            due = self.clock.now + every * self.rng.uniform("maintenance", item.id)
        else:
            due = (item.maintenance_due or self.clock.now) + every
            due = max(due, self.clock.now)
        self._set(item, maintenance_due=due)
        self.clock.schedule_event(due - self.clock.now, E_MAINTENANCE, {"equipment": item.id})

    def _on_fault(self, payload: dict[str, Any]) -> None:
        item = self.truth.get(Equipment, str(payload["equipment"]))
        if item is None or item.faults != int(payload["n"]):
            return
        self._falls_due(item, "faulty")

    def _on_maintenance(self, payload: dict[str, Any]) -> None:
        item = self.truth.get(Equipment, str(payload["equipment"]))
        if item is None or item.maintenance_due is None or item.maintenance_due > self.clock.now:
            return
        self._falls_due(item, "maintenance")

    def _falls_due(self, item: Equipment, why: str, seconds: float | None = None) -> None:
        if item.status in ("free", "cleaning"):
            self._out_of_service(item, why, seconds)
            return
        if item.status == why:
            return  # out for this already
        # In use, on its way, or out for the other reason: it is taken as soon as it is let go
        # or back, and neither is lost (E3); a script's length goes with it (E15).
        if item.due is None:
            self._set(item, due=why, due_seconds=seconds)
        elif item.due == why:
            if seconds is not None:
                self._set(item, due_seconds=seconds)
        elif item.then_due is None:
            self._set(item, then_due=why, then_seconds=seconds)
        else:
            return
        self.note("device_due", equipment=item.id, why=why)

    def _take_due(self, item: Equipment) -> bool:
        """Take a device out for what fell due while it could not be, if anything did."""
        if item.due is None:
            return False
        why, seconds = item.due, item.due_seconds
        self._set(
            item, due=item.then_due, due_seconds=item.then_seconds, then_due=None, then_seconds=None
        )
        self._out_of_service(self.truth.require(Equipment, item.id), why, seconds)
        return True

    def _out_of_service(self, item: Equipment, why: str, seconds: float | None = None) -> None:
        """Take a device out of service, for a fault or for maintenance, for as long as the kind
        says or as given; logged against the device."""
        spec = self.kits.get((item.unit, item.equipment_kind))
        if seconds is None:
            ref = None
            if spec is not None:
                ref = spec.repair if why == "faulty" else spec.maintenance_takes
            seconds = (
                0.0
                if ref is None
                else self.params.duration(ref[6:], why, item.id, item.faults, int(self.clock.now))
            )
        fields: dict[str, Any] = {"status": why}
        if why == "faulty":
            fields["faults"] = item.faults + 1
        self._set(item, **fields)
        self.note("device_out", equipment=item.id, why=why, seconds=seconds, unit=item.unit)
        self.clock.schedule_event(seconds, E_BACK, {"equipment": item.id, "why": why})

    def _on_back(self, payload: dict[str, Any]) -> None:
        item = self.truth.get(Equipment, str(payload["equipment"]))
        why = str(payload["why"])
        if item is None or item.status != why:
            return
        self._set(item, status="free")
        self.note("device_back", equipment=item.id, why=why, unit=item.unit)
        item = self.truth.require(Equipment, item.id)
        if why == "faulty":
            self._schedule_fault(item)
        else:
            self._schedule_maintenance(item)
        if self._take_due(self.truth.require(Equipment, item.id)):
            return  # the other fell due while it was out: straight on to that
        self._dispatch(item.lent_to or item.unit)

    def _on_cleaned(self, payload: dict[str, Any]) -> None:
        item = self.truth.get(Equipment, str(payload["equipment"]))
        if item is None or item.status != "cleaning":
            return
        self._set(item, status="free")
        self._dispatch(item.lent_to or item.unit)

    def _look_at(self, unit: str, at: float) -> None:
        if at <= self.clock.now:
            # A moment that is not after now (a wait's remainder too small to move a clock this
            # far along, or a time already past) is looked at the moment after; looking again
            # now would find the same and ask again forever (CHANGES_NEEDED 18.9).
            at = math.nextafter(self.clock.now, math.inf)
        if (unit, at) in self._looks:
            return
        self._looks.add((unit, at))
        self.clock.schedule_event(at - self.clock.now, E_LOOK, {"unit": unit, "at": at})

    def _on_look(self, payload: dict[str, Any]) -> None:
        unit = str(payload["unit"])
        self._looks.discard((unit, float(payload.get("at", self.clock.now))))
        self._dispatch(unit)

    # -------------------------------------------------------------------- finish

    def _on_finish(self, payload: dict[str, Any]) -> None:
        state = self.truth.get(StepState, str(payload["step"]))
        if state is None or state.status != IN_PROGRESS:
            return
        step = self._step_def(state)
        case = self.truth.require(Case, state.case)
        if step.time_critical:
            # When it happened, and nothing else. Whether that was soon enough is not ours to say.
            self.note(
                "time_critical_step",
                step=step.step,
                subject=case.subject,
                unit=case.unit,
                ready=state.ready_since,
                started=state.started,
                finished=self.clock.now,
            )

        if step.treats is not None:
            self.courses.treated(case, step)
        if (step.effects or step.exposes) and case.subject_kind == "patient":
            self._state_acts(case, state, step)
        measured_as: str | None = None  # the template a measurement here already wrote
        if self.upkeep.dues and self.upkeep.is_due(case):
            due = self.upkeep.dues.get((case.unit, case.chain[4:]))
            if due is not None and due.observes:
                if self.readings.on:
                    self._measure(case, state, due.score, due.documents_as, "due")
                    measured_as = due.documents_as
                else:
                    self.courses.observed(case, state, due)
        elif step.observes and case.subject_kind == "patient" and self.readings.on:
            self._measure(case, state, None, step.documents_as, "asked")
            measured_as = step.documents_as
        if step.need_ends:
            self.upkeep.need_ended(state, step, case)
        if step.gives:
            self.upkeep.gives(step, case)
        # Changes of state the step makes: to what it used itself, or to what its case holds.
        touched_place = state.place
        for change in step.sets:
            if change.place:
                for place_id in self._in_hand(case, state, Place, change.place):
                    self._set(self.truth.require(Place, place_id), state=change.state)
                    touched_place = touched_place or place_id
            if change.equipment:
                for item in self._in_hand(case, state, Equipment, change.equipment):
                    self._set(self.truth.require(Equipment, item), state=change.state)

        # What it keeps for later steps, and what it lets go.
        held = set(case.held)
        acquire = {h.partition(":")[2]: h.partition(":")[0] for h in step.holds.acquire}
        release = {h.partition(":")[2]: h.partition(":")[0] for h in step.holds.release}
        used: list[tuple[str, str, str]] = []  # (head, kind-or-role, entity id)
        if state.place:
            used.append(("place", self.truth.require(Place, state.place).place_kind, state.place))
        for item in state.equipment:
            used.append(("equipment", self.truth.require(Equipment, item).equipment_kind, item))
        for role, person_id in zip(step.who, state.workers, strict=False):
            used.append(("role", role, person_id))
        for head, name, entity_id in used:
            if acquire.get(name) == head:
                held.add(entity_id)
        # Anything named for release is let go, whether or not this step used it; and each thing
        # once, though the step both used and released it (E5).
        freed: set[str] = set()
        for entity_id in sorted(held):
            if self._matches(entity_id, release):
                held.discard(entity_id)
                freed.add(entity_id)
                self._free(entity_id)
        for _head, _name, entity_id in used:
            if entity_id in held:
                self._keep(entity_id, case.id)
            elif entity_id not in freed:
                freed.add(entity_id)
                self._free(entity_id)
        self._set(case, held=tuple(sorted(held)))
        self._set(state, status=DONE, finished=self.clock.now, finish_event=None)

        held_places = sorted(h for h in held if self.truth.get(Place, h) is not None)  # E7
        where = touched_place or (held_places[0] if held_places else None)
        for point in (step.points.finish, step.point):
            if point:
                self._reach(point, case, state.id, where)
        if step.documents_as and step.documents_as != measured_as:
            # A step that measured wrote its panel already, with the readings: once is enough,
            # and a second, bare writing would replace the first (part 5).
            self._document(
                step.documents_as,
                case,
                step=state.id,
                place=touched_place,
                author=state.workers[0] if state.workers else "",
                **self.results.said_of(case, step),
            )
        for asked in step.asks_for:
            self._ask(asked, case, touched_place)
        if step.hastens:
            self._hasten(step, case)
        if step.placing is not None:
            self.placing.act(case, step)
        if step.moves is not None and not self.placing.move(case.subject, step.moves, case):
            self.note("not_moved", subject=case.subject, case=case.id)
        if step.when_fit is not None:
            self.leaving.said(case)
        if step.opens:
            self.leaving.opened(case, step.opens)
        self.knowledge.step_finished(state, step, case)
        self.results.step_finished(state, step, case)
        if step.intends or step.document is not None:
            self.intentions.step_finished(state, step, case)

        # A chain reads what the population drew; it never draws a clinical fact itself.
        patient = self.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        if step.finds and patient is not None:
            found = tuple(sorted({*patient.found, *step.finds}))
            if found != patient.found:
                self._set(patient, found=found)
                patient = self.truth.require(Patient, patient.id)
        for need, branch in step.branches_on.items():
            value = patient.needs.get(need) if patient else None
            if value is None and patient is not None and need == self._acuity_need(patient):
                value = patient.acuity
            if value in branch:
                self._take_path(case.id, branch[value])
                return
        self._advance(case.id)
        self._dispatch(case.unit)
        for worker in state.workers:
            person = self.truth.get(Person, worker)
            if person is not None and self.teams.is_team_unit(person.unit):
                self._dispatch(person.unit)  # free again, wherever they are: their list next

    def _in_hand(self, case: Case, state: StepState, entity: Any, kind: str) -> list[str]:
        """Ids of the places or equipment of a kind that a step used or its case holds."""
        ids = [state.place] if entity is Place else list(state.equipment)
        ids += list(case.held)
        found: list[str] = []
        for entity_id in ids:
            if entity_id is None:
                continue
            thing = self.truth.get(entity, entity_id)
            name = getattr(thing, "place_kind", None) or getattr(thing, "equipment_kind", None)
            if thing is not None and name == kind and entity_id not in found:
                found.append(entity_id)
        return found

    def _acuity_need(self, patient: Patient) -> str | None:
        journey = next((j for j in self.population.journeys if j.journey == patient.journey), None)
        return journey.acuity if journey else None

    def _matches(self, entity_id: str, wanted: dict[str, str]) -> bool:
        """Is this held entity one that a ``release`` list names?"""
        place = self.truth.get(Place, entity_id)
        if place is not None:
            return wanted.get(place.place_kind) == "place"
        equipment = self.truth.get(Equipment, entity_id)
        if equipment is not None:
            return wanted.get(equipment.equipment_kind) == "equipment"
        person = self.truth.get(Person, entity_id)
        return person is not None and any(wanted.get(r) == "role" for r in person.roles)

    def _free(self, entity_id: str) -> None:
        item = self.truth.get(Equipment, entity_id)
        if item is not None:
            self._release_equipment(item)
            return
        for kind in (Place, Equipment):
            entity = self.truth.get(kind, entity_id)
            if entity is not None:
                self.upkeep.released(entity)
                entity = self.truth.require(kind, entity_id)
                self._set(entity, status="free", owner=None)
                if isinstance(entity, Place) and self._caseload_kinds(
                    entity.unit, entity.place_kind
                ):
                    self._restaff(entity.unit)
                return
        person = self.truth.get(Person, entity_id)
        if person is not None:
            self._set(person, status="free", owner=None, step=None, staying_late=False)
            if person.on_shift and person.break_due is not None:
                self._start_break(self.truth.require(Person, entity_id))
            if person.going_home:
                self._go_home(self.truth.require(Person, entity_id))

    def _release_equipment(self, item: Equipment) -> None:
        """A device let go after use (H34): a borrowed one goes back to its owner; a mobile one
        rests in the store or where it was used, as its kind says; a fixed one stays put."""
        if item.lent_to is not None:
            seconds = self._fetch_time(item, item.lent_to)
            self._set(item, status="returning", owner=None)
            self.clock.schedule_event(seconds, E_RETURNED, {"equipment": item.id})
            return
        self.upkeep.released(item)
        item = self.truth.require(Equipment, item.id)
        spec = self.kits.get((item.unit, item.equipment_kind))
        where = item.location
        if spec is not None and spec.mobility == "mobile" and spec.rests == "store":
            where = item.unit
        self._set(item, owner=None, location=where, **self.upkeep.moved(item, where))
        item = self.truth.require(Equipment, item.id)
        if self._take_due(item):
            pass  # what fell due while it was in use
        elif spec is not None and spec.cleaned is not None:
            seconds = self.params.duration(spec.cleaned[6:], "clean", item.id, int(self.clock.now))
            self._set(item, status="cleaning")
            self.note("device_cleaning", equipment=item.id, seconds=seconds)
            self.clock.schedule_event(seconds, E_CLEANED, {"equipment": item.id})
        else:
            self._set(item, status="free")

    def _keep(self, entity_id: str, case_id: str) -> None:
        """Held by the case but not working on a step: reserved, and free only for that case."""
        person = self.truth.get(Person, entity_id)
        if person is not None:
            self._set(person, status="free", owner=case_id, step=None)
            return
        for kind in (Place, Equipment):
            entity = self.truth.get(kind, entity_id)
            if entity is not None:
                self._set(entity, status="held", owner=case_id)

    def _measure(
        self, case: Case, state: StepState, score: str | None, documents_as: str | None, why: str
    ) -> None:
        """Someone measured a patient (part 5): the panel, its score, the record, and the
        hospital's own practice on it — the calling rule and the next observation."""
        patient = self.truth.get(Patient, case.subject)
        if patient is None:
            return
        by = state.workers[0] if state.workers else None
        unit = self.units.get(case.unit)
        calls = unit.calls if unit is not None else None
        if score is None and calls is not None:
            score = calls.score
        scored = self.readings.measured(patient, case, by, score, documents_as, why)
        self.practice.measured(patient, case, by, scored, why)

    def _state_acts(self, case: Case, state: StepState, step: Step) -> None:
        """A finished step's exposures and effects on its patient's hidden state (part 5)."""
        for act in step.exposes:
            lasts = (
                self._ref_seconds(act.lasts, case, step, "exposure-lasts") if act.lasts else None
            )
            self.states.exposed(case.subject, act.exposure, act.act, lasts, act.amount)
        if step.treats_result:
            # What was ordered on a result: nobody came to look, and with nothing wrong it does
            # nothing (part 6, stage D).
            if step.effects and self.results.shows_trouble(case):
                self.states.affected(case.subject, step.effects, case.unit)
        elif step.effects:
            self.states.affected(case.subject, step.effects, case.unit)
            self.practice.attended(case.subject, case.service)

    def _document(self, template: str, case: Case, **context: Any) -> None:
        """Content says this is written down. What is written, when and how accurately is the
        documentation plug-in's business, not the world's."""
        detail = {"case": case.id, "subject": case.subject, "unit": case.unit, **context}
        self.note("documents", template=template, **detail)
        for listener in self.document_listeners:
            listener(template, detail)

    def _reach(self, point: str, case: Case, step: str, place: str | None) -> None:
        if point in self._anchor_points:
            # Kept on the subject, first time only, because some wait is counted from it.
            holder: Patient | Case | None = (
                self.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
            )
            if holder is None:
                holder = self.truth.get(Case, case.id)
            if holder is not None and point not in holder.reached:
                self._set(holder, reached={**holder.reached, point: self.clock.now})
        self.note(
            "point",
            point=point,
            case=case.id,
            subject=case.subject,
            unit=case.unit,
            step=step,
            place=place,
        )
        self.knowledge.reached(point, case, step)

    # --------------------------------------------------------- paths and endings

    def _take_path(self, case_id: str, path_name: str) -> None:
        """Leave the chain by an alternative path: stop what is left and do what the path says."""
        case = self.truth.require(Case, case_id)
        path = self.chain(case.unit, case.chain).paths[path_name]
        for state in self.steps_of(case_id):
            if state.status in (DONE, CANCELLED):
                continue
            for event in (state.finish_event, state.deadline_event):
                if event is not None:
                    self.clock.cancel(event)
            for entity_id in (*state.workers, state.place, *state.equipment):
                if entity_id and entity_id not in case.held:
                    self._free(entity_id)
            self._set(state, status=CANCELLED, finish_event=None, deadline_event=None)
        if path.documents_as:
            self._document(path.documents_as, case, path=path_name)
        if path.point:
            self._reach(path.point, case, f"{case_id}/path:{path_name}", None)
        for asked in path.asks_for:
            self._ask(asked, case, None)
        if path.releases_booking and case.booking:
            booking = self.truth.get(Booking, case.booking)
            if booking is not None:
                self._set(booking, status="released")
        self._end_case(case_id, path_name)

    def may_withdraw(self, request_id: str) -> bool:
        """Whether content lets whoever asked for this from outside end it (part 6, stage D)."""
        request = self.truth.require(Request, request_id)
        return any(
            unit == request.answered_by and d.withdrawable
            for unit, definition in self.units.items()
            for d in definition.demand
            if d.service == request.service
        )

    def set_terms(self, request_id: str, terms: dict[str, Any]) -> None:
        """What was said with a request, kept beside it."""
        if terms:
            request = self.truth.require(Request, request_id)
            self._set(request, terms={**request.terms, **terms})

    def asked_by(self, origin: str) -> Request | None:
        """The open request something in the record made."""
        return next(
            (r for r in self.truth.all(Request) if r.origin == origin and r.status != "done"),
            None,
        )

    def end_unstarted(self, request_id: str, outcome: str) -> bool:
        """End work asked for that nobody has begun (part 6, stage D); false if someone has, or it
        is over."""
        request = self.truth.get(Request, request_id)
        case = self.truth.get(Case, request.case) if request is not None and request.case else None
        if request is None or request.status == "done":
            return False
        if case is None:
            # Asked for this moment: nothing has been put on anyone's list yet.
            self._set(request, status="done", closed=self.clock.now, outcome=outcome)
            self._request_done(request_id)
            return True
        states = self.steps_of(case.id)
        if case.status != "active" or any(s.started is not None or s.coming for s in states):
            return False
        for state in states:
            if state.status in (DONE, CANCELLED):
                continue
            if state.deadline_event is not None:
                self.clock.cancel(state.deadline_event)
            self._set(state, status=CANCELLED, deadline_event=None)
        self.placing.withdrawn(case, outcome)
        self._set(request, outcome=outcome)
        self._end_case(case.id, None)
        return True

    def _end_asked_left_behind(self, patient_id: str) -> None:
        """Work asked for from the record (a request with an ``origin``: an agent's Task) to be
        done to a patient where they lie, on a unit they have now left, before anyone came: ended,
        and said so, so the asker does not wait on it for ever (WardLab request 3, 0.10.1).

        Only such requests: the hospital's own work is untouched, so a run with nothing attached
        is as it was. Before, the case stayed active and the request open."""
        self.results.moved(patient_id)
        patient = self.truth.get(Patient, patient_id)
        here = patient.unit if patient is not None else None
        # Gone from the hospital: whatever was asked for them and not begun is left behind. Still
        # here: only work tied to where they lay — a demand answered only by the unit the patient
        # lies in (``here_only``) — on a unit they are no longer in. Work another unit comes to do
        # wherever they are (a team called to them) goes on (review of 0.10.1, decision 453).
        gone = patient is None or patient.status == "departed"
        if gone and self._await_place:
            for waiting in self.truth.query(Request, status="awaiting_place"):
                if waiting.subject != patient_id:
                    continue
                gone_first = "cancelled:The patient left the hospital before a place was free."
                self._set(waiting, status="done", closed=self.clock.now, outcome=gone_first)
                self.note("asked_left_behind", subject=patient_id, request=waiting.id, unit=None)
                self._request_done(waiting.id)
        for case in sorted(self.truth.query(Case, subject=patient_id), key=lambda c: c.id):
            if case.status != "active" or case.unit == here or not case.request:
                continue
            request = self.truth.get(Request, case.request)
            if (
                request is None
                or not (request.origin or request.closes)
                or request.status == "done"
            ):
                continue
            if self.chain(case.unit, case.chain).patient_comes:
                continue  # the patient goes to it: not work left behind where they were
            if not gone and not self._asked_here_only(case):
                continue  # not tied to where they lay: it follows them
            if any(s.status == IN_PROGRESS for s in self.steps_of(case.id)):
                continue  # someone is at it: it finishes as it would have
            for state in self.steps_of(case.id):
                if state.status in (DONE, CANCELLED):
                    continue
                if state.deadline_event is not None:
                    self.clock.cancel(state.deadline_event)
                self._set(state, status=CANCELLED, deadline_event=None)
            left = "the hospital" if gone else "the unit"
            self._set(request, outcome=f"cancelled:The patient left {left} before it was done.")
            self.note("asked_left_behind", subject=patient_id, request=request.id, unit=case.unit)
            self._end_case(case.id, None)

    def _asked_here_only(self, case: Case) -> bool:
        """Whether the demand that answered this case is one only the unit the patient lies in
        answers: found by the case's unit, service and chain."""
        definition = self.units.get(case.unit)
        return definition is not None and any(
            d.here_only
            for d in definition.demand
            if d.source == "request" and d.service == case.service and d.chain == case.chain
        )

    def _end_case(self, case_id: str, path: str | None) -> None:
        case = self.truth.require(Case, case_id)
        if case.status != "active":
            return
        for entity_id in case.held:
            self._free(entity_id)
        self._unseat(case_id)
        self._set(
            self.truth.require(Case, case_id),
            status="done",
            path=path,
            held=(),
            finished=self.clock.now,
        )
        if case.request:
            request = self.truth.get(Request, case.request)
            if request is not None and request.status != "done":
                self._set(request, status="done", closed=self.clock.now)
                self._request_done(request.id)
        self._case_done(self.truth.require(Case, case_id))
        self.teams.case_ended(case)
        if case.subject_kind == "patient" and case.request:
            self._back_where_asked(case)
        if case.subject_kind == "patient":
            self._depart_waiting(case.subject)
        self._retire_later(case.subject_kind, case.subject)
        self._dispatch(case.unit)

    # ---------------------------------------------------------------- interrupt

    def interrupt(self, step_id: str) -> bool:
        """Pull the people off a step part-way. It keeps its place in the queue and its progress.

        False if the step is not in progress or its content says it cannot be interrupted.
        """
        state = self.truth.get(StepState, step_id)
        if state is None or state.status != IN_PROGRESS or state.finish_event is None:
            return False
        if not self._step_def(state).interruptible:
            return False
        pending = {e.seq: e for e in self.clock.pending_events()}
        due = pending[state.finish_event].time
        self.clock.cancel(state.finish_event)
        case = self.truth.require(Case, state.case)
        # What it took for itself goes back, people, place and devices alike; what the case holds
        # stays with the case. A restart takes again whatever it then needs (E6).
        for entity_id in (
            *state.workers,
            *([state.place] if state.place else []),
            *state.equipment,
        ):
            if entity_id not in case.held:
                self._free(entity_id)
        self._set(
            self.truth.require(StepState, step_id),
            status=QUEUED,
            remaining=max(0.0, due - self.clock.now),
            finish_event=None,
            last_workers=state.workers,
            workers=(),
            place=None,
            equipment=(),
        )
        self.note("interrupted", step=step_id)
        self._dispatch(state.unit)
        return True

    # =============================================== requests, stand-ins, placement

    @property
    def _intentions_open(self) -> bool:
        return bool(self.truth.query(Intention, status="open"))

    def _ask(self, asked: AsksFor, case: Case, place: str | None) -> None:
        if asked.unless_asked and any(
            r.service == asked.service and (r.status != "done" or not r.outcome)
            for r in self.truth.query(Request, subject=case.subject)
        ):
            return
        if asked.unless_placed and self.placing.has_place(case.subject):
            return
        request = self.request_service(
            asked.service,
            case.subject_kind,
            case.subject,
            from_unit=case.unit,
            mode="placement" if asked.as_ == "placement" else "request",
            place=place,
            closes=(
                {"template": asked.closes_as, "case": case.id, "unit": case.unit}
                if asked.closes_as
                else None
            ),
            part_of=self.placing.part_of(case),
        )
        if asked.documents_as:
            self._document(asked.documents_as, case, service=asked.service)
        if asked.result is not None:
            self._set(self.truth.require(Request, request), result=result_of(asked))

    def request_service(
        self,
        service: str,
        subject_kind: str,
        subject: str,
        *,
        from_unit: str | None = None,
        mode: str = "request",
        place: str | None = None,
        origin: str | None = None,
        location: str | None = None,
        closes: dict[str, str] | None = None,
        until: float | None = None,
        part_of: str | None = None,
    ) -> str:
        """Ask the hospital for a service. The hospital definition decides which unit answers."""
        if subject_kind == "patient":
            self.teams.asked(service, subject)
        request_id = f"request/{subject}/{self._next_number(Request, subject)}"
        stand_in = self._stand_ins.get(service)
        answering = self._units_offering(service, subject if subject_kind == "patient" else None)
        if not answering and stand_in is None:
            raise WorldError(f"nothing answers service '{service}' for {subject}")
        self._create(
            Request(
                request_id,
                service=service,
                mode=mode,
                subject_kind=subject_kind,
                subject=subject,
                from_unit=from_unit,
                place=place,
                origin=origin,
                location=location,
                opened=self.clock.now,
                addressable=bool(answering),
                closes=closes or {},
                until=until,
                part_of=part_of,
                lying=self.placing.lying_as_asked(answering, location),
            )
        )
        request = self.truth.require(Request, request_id)
        if not answering:
            assert stand_in is not None
            if stand_in.places is not None and self._outside_busy(service) >= stand_in.places:
                # An outside party working on all it takes (M6): this one waits its turn.
                self._set(request, status="awaiting_outside", answered_by=STAND_IN)
                self.note(
                    "waiting_for", why="outside_party_full", subject=subject, request=request_id
                )
                return request_id
            self._outside_start(request)
            return request_id
        unit, demand = self._choose_unit(answering, subject if subject_kind == "patient" else None)
        self._set(request, status="answered", answered_by=unit, chain=demand.chain)
        if not self.placing.waits(request, demand):
            self._go_to(request_id, demand)
        return request_id

    def _go_to(self, request_id: str, demand: Demand) -> None:
        """A request that a unit has answered begins: the patient sets off for it, or, already
        there or not needed there, its work does."""
        request = self.truth.require(Request, request_id)
        unit, subject = request.answered_by or "", request.subject
        comes = self.chain(unit, demand.chain).patient_comes
        travel = (
            self._travel(request.from_unit, unit)
            if request.subject_kind == "patient" and comes
            else 0.0
        )
        if (
            (travel > 0 or (demand.waits_for_place and comes))
            and self.chain(unit, demand.chain).for_ == "patient"
            and self.truth.get(Patient, subject) is not None
        ):
            # A patient moving between units is on their way, in neither (H36).
            self._depart(request_id)
            return
        self.clock.schedule_event(
            travel, E_BEGIN_SERVICE, {"request": request_id, "unit": unit, "chain": demand.chain}
        )

    def units_answering(self, service: str, patient_id: str | None = None) -> set[str]:
        """The units that answer a service, for this patient if one is given."""
        return {unit for unit, _ in self._units_offering(service, patient_id)}

    def _units_offering(
        self, service: str, patient_id: str | None = None
    ) -> list[tuple[str, Demand]]:
        """The units that answer a service — for this patient, if one is given: a unit may take
        only patients with certain needs."""
        patient = self.truth.get(Patient, patient_id) if patient_id else None
        found = []
        for unit_id, definition in sorted(self.units.items()):
            for demand in definition.demand:
                if demand.service != service:
                    continue
                if demand.here_only and (patient is None or patient.unit != unit_id):
                    continue  # a look at a patient is for the unit they lie in (part 5)
                if patient is not None and not self._takes(demand, patient):
                    if not (patient.outside == unit_id and self._holds_there(patient, unit_id)):
                        continue  # placed outside their service (M3): this unit takes them
                found.append((unit_id, demand))
        return found

    def _holds_there(self, patient: Patient, unit_id: str) -> bool:
        held = self.truth.get(Place, patient.reserved) if patient.reserved else None
        return held is not None and held.unit == unit_id

    def _takes(self, demand: Demand, patient: Patient) -> bool:
        acuity_need = self._acuity_need(patient)
        for need, values in demand.only_if.items():
            value = patient.acuity if need == acuity_need else patient.needs.get(need)
            if value not in values:
                return False
        return True

    def _choose_unit(
        self, answering: list[tuple[str, Demand]], patient_id: str | None = None
    ) -> tuple[str, Demand]:
        """Two units offering the same service share the demand: the less busy one takes it —
        unless a place is held for the patient in one of them (H41): then that one."""
        patient = self.truth.get(Patient, patient_id) if patient_id else None
        if patient is not None and patient.reserved:
            place = self.truth.get(Place, patient.reserved)
            held_there = [pair for pair in answering if place is not None and pair[0] == place.unit]
            if held_there:
                return held_there[0]

        def load(unit: str) -> int:
            return len(self.truth.query(Case, unit=unit, status="active"))

        return min(answering, key=lambda pair: (load(pair[0]), pair[0]))

    def _travel(self, from_unit: str | None, to_unit: str) -> float:
        travel = self.hospital.travel
        if travel is None or from_unit is None or from_unit == to_unit:
            return 0.0
        for pair in (f"{from_unit}|{to_unit}", f"{to_unit}|{from_unit}"):
            if pair in travel.between:
                return self.params.fixed_seconds(travel.between[pair][6:])
        return self.params.fixed_seconds(travel.default[6:])

    # ------------------------------------------------------------ in transit (H36)

    def _depart(self, request_id: str) -> None:
        """A patient sets off for the unit that answered: with an escort if the hospital says
        who escorts, waiting for one if nobody is free. The case there starts now, so a place
        can be held for them; none of its work starts until they arrive."""
        request = self.truth.require(Request, request_id)
        patient = self.truth.get(Patient, request.subject)
        to_unit, chain = request.answered_by or "", request.chain or ""
        if patient is None or to_unit not in self.units:
            return
        if self._away(patient, request):
            # One trip at a time: on their way somewhere, or being seen where they went, they go
            # on this one once that is over (E10).
            if request.status != "awaiting_patient":
                self._set(request, status="awaiting_patient")
                self.note(
                    "waiting_for",
                    why="patient_elsewhere",
                    subject=patient.id,
                    request=request.id,
                    unit=request.from_unit,
                )
            return
        if to_unit in self._await_place:
            demand = next(
                d
                for d in self.units[to_unit].demand
                if d.service == request.service and d.chain == chain
            )
            if demand.waits_for_place and not self._place_free_for(request):
                if request.status != "awaiting_place":
                    self._set(request, status="awaiting_place")
                    self.note(
                        "waiting_for",
                        why="place",
                        subject=patient.id,
                        request=request.id,
                        unit=request.from_unit,
                    )
                return
        origin = patient.unit or request.from_unit
        spec = self.hospital.travel.escort if self.hospital.travel else None
        escort = None
        if spec is not None:
            free = sorted(
                (
                    p
                    for p in self.truth.query(Person, unit=spec.unit, status="free")
                    if spec.role in p.roles and p.on_shift and p.owner is None
                ),
                key=lambda p: p.id,
            )
            if not free:
                if request.status != "awaiting_escort":
                    self._set(request, status="awaiting_escort")
                    self.note(
                        "waiting_for",
                        why="escort",
                        subject=patient.id,
                        request=request.id,
                        unit=request.from_unit,
                    )
                return
            escort = free[0]
            self._set(escort, status="busy", step=None)
        seconds = self._travel(origin, to_unit)
        self._set(
            patient,
            unit=None,
            transit_from=origin,
            transit_to=to_unit,
            transit_by=escort.id if escort else None,
            transit_since=self.clock.now,
        )
        if request.status != "answered":
            self._set(request, status="answered")
        self.note(
            "transit",
            subject=patient.id,
            from_unit=origin,
            to_unit=to_unit,
            by=escort.id if escort else None,
            seconds=seconds,
        )
        case_id = self.start_case(
            to_unit,
            chain,
            "patient",
            patient.id,
            service=request.service,
            request=request.id,
            advance=False,
        )
        self._set(self.truth.require(Request, request.id), case=case_id)
        self._hold_for_arrival(case_id)
        self.clock.schedule_event(
            seconds,
            E_PATIENT_ARRIVES,
            {"patient": patient.id, "escort": escort.id if escort else None},
        )

    def _away(self, patient: Patient, asking: Request) -> bool:
        """On their way to a unit, or being seen in another unit than the one asking, for work a
        request sent them there for (E10)."""
        if patient.transit_to is not None:
            return True
        if patient.unit == asking.from_unit:
            return False
        for case in self.truth.query(Case, subject=patient.id, status="active"):
            if case.request is None or case.unit != patient.unit:
                continue
            request = self.truth.get(Request, case.request)
            if request is not None and request.from_unit != case.unit:
                if self.chain(case.unit, case.chain).patient_comes:
                    return True
        return False

    def _depart_waiting(self, patient_id: str) -> None:
        """Trips that waited for a patient to be free of another go now, oldest first (E10)."""
        waiting = sorted(
            (
                r
                for r in self.truth.query(Request, status="awaiting_patient")
                if r.subject == patient_id
            ),
            key=lambda r: (r.opened, r.id),
        )
        for request in waiting:
            self._depart(request.id)

    def _hold_for_arrival(self, case_id: str) -> None:
        """Hold the place the arriving patient's first work needs, if one is free (H36), and
        write that down where content says: the record can then show where they will be."""
        case = self.truth.require(Case, case_id)
        chain = self.chain(case.unit, case.chain)
        for step in chain.steps:
            if step.where is None:
                continue
            place = self._place_for(case, step.where.kind, step.where.state)
            if place is None:
                return
            self._set(place, status="held", owner=case.id)
            self._set(case, held=tuple(sorted({*case.held, place.id})))
            self.note("place_held", place=place.id, case=case.id, subject=case.subject)
            self.placing.passes(place.unit)
            if self._caseload_kinds(case.unit, place.place_kind):
                self._restaff(case.unit)
            if chain.documents_on_hold:
                self._document(
                    chain.documents_on_hold, self.truth.require(Case, case.id), place=place.id
                )
            return

    def _on_patient_arrives(self, payload: dict[str, Any]) -> None:
        patient = self.truth.get(Patient, str(payload["patient"]))
        if patient is None or patient.transit_to is None:
            return
        to_unit, from_unit = patient.transit_to, patient.transit_from
        self._set(
            patient,
            unit=to_unit,
            transit_from=None,
            transit_to=None,
            transit_by=None,
            transit_since=None,
        )
        self.note("arrived_in_unit", subject=patient.id, unit=to_unit)
        self._end_asked_left_behind(patient.id)
        self.states.arrived_in_unit(patient.id)
        self.upkeep.arrived(patient.id, to_unit)
        self.courses.arrived(patient.id)
        self.teams.arrived(patient.id)
        escort = payload.get("escort")
        if escort:
            person = self.truth.require(Person, str(escort))
            self.clock.schedule_event(
                self._travel(to_unit, person.unit), E_ESCORT_BACK, {"person": person.id}
            )
        for case in self.truth.query(Case, subject=patient.id, status="active"):
            if case.unit == to_unit and all(s.status == WAITING for s in self.steps_of(case.id)):
                # Here now: their work can begin, and the case's work begins now.
                self._set(case, started=self.clock.now)
                self.placing.seen_elsewhere(case, self._demand_of(case))
                self._advance(case.id)
        self._dispatch(to_unit)
        del from_unit

    def _on_escort_back(self, payload: dict[str, Any]) -> None:
        person = self.truth.get(Person, str(payload["person"]))
        if person is None:
            return
        self._free(person.id)
        self._escort_next()
        self._dispatch(person.unit)

    def _escort_next(self) -> None:
        """Those waiting for someone to take them go, oldest first, while escorts are free."""
        waiting = sorted(
            self.truth.query(Request, status="awaiting_escort"), key=lambda r: (r.opened, r.id)
        )
        for request in waiting:
            self._depart(request.id)
            if self.truth.require(Request, request.id).status == "awaiting_escort":
                return  # nobody free: the rest wait too

    # ---------------------------------------------------------- waiting areas (H36)

    def _seat(self, case: Case) -> None:
        """A patient waiting for a step, holding no place, takes a seat in the unit's waiting
        area, if it has one with a seat free (H36). Otherwise they wait where they are."""
        definition = self.units.get(case.unit)
        if definition is None or not definition.waiting or case.subject_kind != "patient":
            return
        case = self.truth.require(Case, case.id)
        if case.seat is not None or case.status != "active" or case.held:
            return
        patient = self.truth.get(Patient, case.subject)
        if patient is not None and patient.transit_to is not None:
            return
        if not any(s.status in (READY, QUEUED) for s in self.steps_of(case.id)):
            return
        for kind in definition.waiting:
            free = sorted(
                (
                    p
                    for p in self.truth.query(Place, unit=case.unit, status="free")
                    if p.place_kind == kind
                ),
                key=lambda p: p.id,
            )
            if free:
                self._set(free[0], status="held", owner=case.id)
                self._set(case, seat=free[0].id)
                return

    def _unseat(self, case_id: str) -> None:
        case = self.truth.get(Case, case_id)
        if case is None or case.seat is None:
            return
        seat = self.truth.get(Place, case.seat)
        self._set(case, seat=None)
        if seat is not None and seat.owner == case_id:
            self._set(seat, status="free", owner=None)
        # Whoever is waiting without a seat takes it, oldest first.
        for other in sorted(
            self.truth.query(Case, unit=case.unit, status="active"), key=lambda c: (c.started, c.id)
        ):
            if other.seat is None and other.id != case_id:
                self._seat(other)
                if seat is not None and self.truth.require(Place, seat.id).status == "held":
                    return

    def _on_begin_service(self, payload: dict[str, Any]) -> None:
        request = self.truth.require(Request, str(payload["request"]))
        if request.status == "done" and request.outcome:
            return  # ended before it began (part 6, stage D)
        unit, chain = str(payload["unit"]), str(payload["chain"])
        subject_kind, subject = request.subject_kind, request.subject
        if self.chain(unit, chain).for_ == "place" and request.place:
            subject_kind, subject = "place", request.place
        if subject_kind == "patient" and self.chain(unit, chain).patient_comes:
            patient = self.truth.get(Patient, subject)
            if patient is not None:
                self._set(patient, unit=unit)
                self._end_asked_left_behind(patient.id)
                self.upkeep.arrived(patient.id, unit)
                self.courses.arrived(patient.id)
                self.teams.arrived(patient.id)
        case = self.start_case(
            unit, chain, subject_kind, subject, service=request.service, request=request.id
        )
        self._set(self.truth.require(Request, request.id), case=case)
        if (begun := self.truth.get(Case, case)) is not None:
            self.placing.seen_elsewhere(begun, self._demand_of(begun))

    def _outside_busy(self, service: str) -> int:
        return (
            sum(1 for r in self.truth.query(Request, status="answered") if r.service == service)
            if service in self._stand_ins
            else 0
        )

    def _outside_start(self, request: Request) -> None:
        """A stand-in answers after a drawn time, with nothing behind it; an outside party with
        hours answers only within them (part 2.5, M6)."""
        stand_in = self._stand_ins[request.service]
        wait = self.params.duration(
            stand_in.time[6:],
            "stand-in",
            request.subject,
            request.service,
            *((request.tries,) if request.tries else ()),
        )
        if stand_in.hours is not None:
            at = self.clock.now + wait
            wait += self._until_open(stand_in.hours[6:], at)
        self._set(request, status="answered", answered_by=STAND_IN)
        self.clock.schedule_event(wait, E_STAND_IN_DONE, {"request": request.id})

    def _until_open(self, hours: str, at: float) -> float:
        """Seconds from ``at`` until a moment inside an ``hours`` parameter's days and times."""
        days, start, end = self.params.hours(hours)
        second, day = self.calendar.second_of_day(at), self.calendar.weekday(at)
        if day in days and start <= second < end:
            return 0.0
        for ahead in range(8):
            candidate = (day + ahead) % 7
            wait = ahead * DAY + start - second
            if candidate in days and wait > 0:
                return wait
        return DAY

    def _on_stand_in_done(self, payload: dict[str, Any]) -> None:
        request = self.truth.require(Request, str(payload["request"]))
        stand_in = self._stand_ins.get(request.service)
        if stand_in is not None and stand_in.not_yet is not None:
            share = self.params.fixed(stand_in.not_yet[6:])
            if self.rng.uniform("not-yet", request.id, request.tries) < share:
                # "Not yet": asked again after another wait (M6).
                self._set(request, tries=request.tries + 1)
                self.note(
                    "not_yet", subject=request.subject, request=request.id, service=request.service
                )
                self._outside_start(self.truth.require(Request, request.id))
                return
        self._set(request, status="done", closed=self.clock.now)
        if stand_in is not None and stand_in.places is not None:
            waiting = sorted(
                (
                    r
                    for r in self.truth.query(Request, status="awaiting_outside")
                    if r.service == request.service
                ),
                key=lambda r: (r.opened, r.id),
            )
            if waiting:
                self._outside_start(waiting[0])
        self._request_done(request.id)
        if request.subject_kind == "patient" and request.mode == "request":
            self._service_delivered(request.subject, (request.service,))
        if request.from_unit:
            self._dispatch(request.from_unit)

    def _request_done(self, request_id: str) -> None:
        request = self.truth.require(Request, request_id)
        if request.result or self._intentions_open:
            self.intentions.request_done(request)
            request = self.truth.require(Request, request_id)
        if request.service and request.service == self.hospital.staff_move_service:
            self._answer_move(request)
            request = self.truth.require(Request, request_id)
        if request.closes:
            outcome = (request.outcome or "").partition(":")[0]
            about = {"case": request.closes["case"], "subject": request.subject}
            detail = {
                **about,
                "unit": request.closes["unit"],
                "outcome": {"refused": "rejected", "cancelled": "cancelled"}.get(
                    outcome, "completed"
                ),
                "answered_case": request.case,
            }
            template = request.closes["template"]
            self.note("documents", template=template, **detail)
            for write in self.document_listeners:
                write(template, detail)
        for listener in self.request_listeners:
            listener(request)
        if request.subject_kind == "patient":
            self.placing.answered(request)
            self.results.examined(request)
            if request.origin:
                self.results.not_done(request)
        self._retire_later(request.subject_kind, request.subject)
        if request.from_unit:
            self._dispatch(request.from_unit)  # something there may have been waiting for it

    # ------------------------------------------------- what an agent can do to it

    def deliver_message(
        self,
        person_id: str,
        message_id: str,
        *,
        sender: str,
        purpose: str = "",
        text: str = "",
        about: dict[str, str] | None = None,
        origin: str | None = None,
    ) -> bool:
        """Put a message in a person's inbox. False if there is no such person."""
        person = self.truth.get(Person, person_id)
        if person is None or self.truth.get(Message, message_id) is not None:
            return False
        self._create(
            Message(
                message_id,
                owner=person_id,
                sender=sender,
                purpose=purpose,
                text=text,
                about=dict(about or {}),
                origin=origin,
                sent=self.clock.now,
            ),
            actor=sender,
        )
        self._set(person, actor=sender, inbox=(*person.inbox, message_id))
        self.attention.counted(person_id)
        for listener in self.message_listeners:
            listener(message_id)
        self._schedule_reply(message_id)
        self._maybe_interrupt(person_id, message_id)
        return True

    def _maybe_interrupt(self, person_id: str, message_id: str) -> None:
        """A message may stop the step in hand, if the response plug-in's rule says so (H39)."""
        interrupts = getattr(self.plugins.response, "interrupts", None)
        person = self.truth.get(Person, person_id)
        message = self.truth.get(Message, message_id)
        if interrupts is None or person is None or message is None or person.step is None:
            return
        view = MessageView(
            message.id, message.sender, message.purpose, message.text, dict(message.about)
        )
        if interrupts(self._view(person), view):
            step = person.step
            if self.interrupt(step):
                self.note("interrupted_by_message", person=person_id, step=step, message=message_id)

    # ------------------------------------------------------------- conversation

    def _schedule_reply(self, message_id: str) -> None:
        """Have a person get to a message, after the response plug-in's delay, in their own
        time: someone off shift gets to it when they are back."""
        message = self.truth.get(Message, message_id)
        if message is None or message.status != "waiting" or message.due is not None:
            return
        person = self.truth.get(Person, message.owner or "")
        if person is None or not person.on_shift:
            return
        view = MessageView(
            message.id, message.sender, message.purpose, message.text, dict(message.about)
        )
        delay = max(0.0, self.plugins.response.delay(self._view(person), view, self.rng))
        self._set(message, due=self.clock.now + delay)
        self.clock.schedule_event(delay, E_REPLY, {"message": message_id})

    def _on_reply(self, payload: dict[str, Any]) -> None:
        message = self.truth.get(Message, str(payload["message"]))
        if message is None or message.status != "waiting":
            return
        person = self.truth.get(Person, message.owner or "")
        if person is None:
            return
        if not person.on_shift:
            self._set(message, due=None)  # they left before getting to it; it waits for them
            return
        view = MessageView(
            message.id, message.sender, message.purpose, message.text, dict(message.about)
        )
        reply = self.plugins.conversation.reply(self.conversation_view(person), view)
        self._set(
            message,
            actor=person.id,
            status="answered",
            answered=self.clock.now,
            reply=reply.text,
            understood=reply.understood,
            facts=dict(reply.facts),
            can_answer=tuple(reply.can_answer),
        )
        self._set(
            self.truth.require(Person, person.id),
            actor=person.id,
            inbox=tuple(m for m in person.inbox if m != message.id),
        )
        for listener in self.reply_listeners:
            listener(message.id)
        self._act_on_reply(self.truth.require(Message, message.id), person)
        if self.retire_finished:
            # Answered: in the log and the record; it leaves memory as long after as the run's
            # settings say (H44, E11).
            self.clock.schedule_event(
                self.answered_kept_seconds, E_RETIRE_MESSAGE, {"message": message.id}
            )

    def _on_retire_message(self, payload: dict[str, Any]) -> None:
        message = self.truth.get(Message, str(payload["message"]))
        if message is not None and message.status == "answered":
            self.truth.submit(remove(Message.kind, message.id, actor=RETIRE))

    def _act_on_reply(self, message: Message, person: Person) -> None:
        """What a check or a sign-off changes in the world (H39). A check: the person has looked,
        and writes down what they see. A sign-off: it is recorded on the subject's cases, and a
        step that needs it may start."""
        subject = str(message.about.get("subject") or "")
        if message.purpose == "ask_check" and message.understood and subject:
            self.note("checked", person=person.id, thing=subject, message=message.id)
            for listener in self.check_listeners:
                listener(subject)
        if message.purpose == "ask_sign_off" and message.facts.get("signed") == "yes" and subject:
            what = str(message.facts.get("for") or message.about.get("for") or "")
            units = set()
            for case in self.truth.query(Case, subject=subject, status="active"):
                self._set(case, actor=person.id, signed_off={**case.signed_off, what: person.id})
                units.add(case.unit)
            self.note(
                "signed_off", person=person.id, subject=subject, what=what, message=message.id
            )
            for unit in sorted(units):
                self._dispatch(unit)

    def asks_of(self, unit: str, roles: tuple[str, ...]) -> tuple[Ask, ...]:
        """What someone with these roles in this unit can be asked: the unit's catalogue."""
        definition = self.units.get(unit)
        if definition is None:
            return ()
        asks = []
        for entry in definition.conversation:
            if entry.of and not set(entry.of) & set(roles):
                continue
            kind = next((k for k in ("place", "equipment") if k in entry.about), "")
            asks.append(
                Ask(
                    purpose=f"ask_{entry.ask}",
                    subject_kind=entry.about.get(kind, ""),
                    fact=entry.about.get("field", ""),
                    signs_for=entry.for_ or "",
                    patterns=tuple(entry.patterns),
                )
            )
        return tuple(asks)

    def conversation_view(self, person: Person) -> PersonView:
        """A person as the conversation plug-in sees them: what they can be asked, and what they
        know first-hand.

        First-hand knowledge is the truth of the things their unit's catalogue says they can
        speak about — they are standing there. It is not read from the record, so the two can
        differ. Anything held on the person themselves is laid over it.
        """
        asks = self.asks_of(person.unit, person.roles)
        knowledge: dict[str, dict[str, str]] = {}
        for ask in asks:
            if not ask.subject_kind or not ask.fact:
                continue
            things: list[Place] | list[Equipment] = [
                p
                for p in self.truth.query(Place, unit=person.unit)
                if p.place_kind == ask.subject_kind
            ] or [
                e
                for e in self.truth.query(Equipment, unit=person.unit)
                if e.equipment_kind == ask.subject_kind
            ]
            for thing in things:
                value = getattr(thing, ask.fact, None)
                if value is not None:
                    knowledge.setdefault(thing.id, {})[ask.fact] = str(value)
        for subject, facts in person.knowledge.items():
            knowledge.setdefault(subject, {}).update(facts)
        view = self._view(person)
        return PersonView(
            id=view.id,
            roles=view.roles,
            on_shift=view.on_shift,
            attention=view.attention,
            variation=view.variation,
            knowledge=knowledge,
            asks=asks,
        )

    def assign_place(self, subject: str, place_id: str, actor: str = "") -> bool:
        """Answer a placement: give a waiting case the place it is waiting for.

        Staff do this by a rule; an agent can do it too. False if the place is not free, or the
        subject has no step waiting for a place of that kind there.
        """
        place = self.truth.get(Place, place_id)
        if place is None or place.status != "free":
            return False
        for case in self.truth.query(Case, unit=place.unit, status="active"):
            if case.subject != subject:
                continue
            if not self._room_for(case, place.unit, place.place_kind):
                return False  # nobody has room for one more patient there (H31)
            for state in self.steps_of(case.id):
                step = self._step_def(state)
                wanted = step.where
                if state.status not in (READY, QUEUED) or wanted is None:
                    continue
                if wanted.kind != place.place_kind:
                    continue
                if wanted.state is not None and wanted.state != place.state:
                    continue
                self._set(place, actor=actor, status="held", owner=case.id)
                self._set(case, actor=actor, held=tuple(sorted({*case.held, place.id})))
                self.note("place_assigned", place=place.id, case=case.id, by=actor)
                self.placing.passes(place.unit)
                if self._caseload_kinds(place.unit, place.place_kind):
                    self._restaff(place.unit)
                self._dispatch(place.unit)
                return True
        return False

    def _placement_answered(self, case: Case, service: str) -> bool:
        """Has everything this subject asked of a service been answered? A step that waits for a
        service — a place to go, a result to come back — starts only then."""
        asked = [r for r in self.truth.query(Request, subject=case.subject) if r.service == service]
        if self.placing.on and not asked and self.placing.has_place(case.subject):
            return True  # never asked, since they have a place to go to (part 6, stage C)
        return bool(asked) and all(r.status == "done" for r in asked)

    def already_asked(self, service: str, subject: str) -> bool:
        """Whether a service content lets be asked once at a time is open for a subject."""
        answers = self._units_offering(service, subject)
        return (
            bool(answers)
            and all(d.once for _, d in answers)
            and any(
                r.service == service and r.status != "done"
                for r in self.truth.query(Request, subject=subject)
            )
        )

    def _asked_and_open(self, case: Case, step: Step) -> bool:
        """Whether a request that holds this step is open for its subject (part 6)."""
        held_by = sorted(
            {
                r.service
                for r in self.truth.query(Request, subject=case.subject)
                if r.service in step.not_while_asked and r.status != "done"
            }
        )
        if held_by:
            self._note_wait(case, step, "asked_elsewhere", services=held_by)
        return bool(held_by)

    def _hasten(self, step: Step, case: Case) -> None:
        """Someone has asked after work open for this patient (part 6): it goes to the front."""
        units, services = set(), set()
        for other in self.truth.query(Case, subject=case.subject, status="active"):
            if other.service not in step.hastens or other.hastened is not None:
                continue
            self._set(other, hastened=self.clock.now)
            units.add(other.unit)
            services.add(other.service)
            for state in self.steps_of(other.id):
                if state.status == IN_PROGRESS and self._step_def(state).until_hastened:
                    if state.finish_event is not None:
                        self.clock.cancel(state.finish_event)
                    self._on_finish({"step": state.id})
        self.note(
            "hastened",
            subject=case.subject,
            unit=case.unit,
            services=sorted(services),
            by_case=case.id,
        )
        for unit in sorted(units):
            self._dispatch(unit)

    def _declined_by_all(self, state: StepState) -> bool:
        """End a request's work that everyone on shift who could do it has declined (part 6),
        where content says so."""
        case = self.truth.require(Case, state.case)
        demand = self._demand_of(case)
        if demand is None or not demand.ends_when_declined or not case.request:
            return False
        step = self._step_def(state)
        state = self.truth.require(StepState, state.id)
        could = [
            p.id
            for p in self.truth.query(Person, unit=case.unit)
            if p.on_shift and p.status != "absent" and set(step.who) & set(p.roles)
        ]
        if state.started is not None or not could or set(could) - set(state.declined_by):
            return False
        for each in self.steps_of(case.id):
            if each.status in (DONE, CANCELLED):
                continue
            if each.deadline_event is not None:
                self.clock.cancel(each.deadline_event)
            self._set(each, status=CANCELLED, deadline_event=None)
        request = self.truth.require(Request, case.request)
        self._set(request, outcome="refused:Everyone on the unit who could do it declined.")
        self.note("declined_by_all", subject=case.subject, unit=case.unit, request=request.id)
        self._end_case(case.id, None)
        return True

    def _demand_of(self, case: Case) -> Demand | None:
        """The unit's demand a request's case answers."""
        definition = self.units.get(case.unit)
        if definition is None:
            return None
        return next(
            (
                d
                for d in definition.demand
                if d.source == "request" and d.service == case.service and d.chain == case.chain
            ),
            None,
        )

    def _place_free_for(self, request: Request) -> bool:
        """Whether the place this request's first work needs could be taken now (part 6)."""
        unit, chain = request.answered_by or "", request.chain or ""
        where = next((s.where for s in self.chain(unit, chain).steps if s.where), None)
        if where is None:
            return True
        asking = Case(f"asking/{request.id}", unit=unit, chain=chain, subject=request.subject)
        patient = self.truth.get(Patient, request.subject)
        held = self.truth.get(Place, patient.reserved) if patient and patient.reserved else None
        if held is not None and held.unit == unit and held.place_kind == where.kind:
            return True  # kept for them there: they can go to it
        if not self._room_for(asking, unit, where.kind):
            return False
        return any(
            p.place_kind == where.kind
            and p.status == "free"
            and (where.state is None or p.state == where.state)
            for p in self.truth.query(Place, unit=unit)
        )

    def _depart_for_place(self, unit: str) -> None:
        """Those waiting where they are for a place here set off as one comes free (part 6)."""
        for request in sorted(
            self.truth.query(Request, status="awaiting_place"), key=lambda r: (r.opened, r.id)
        ):
            if request.answered_by == unit:
                self._depart(request.id)

    def _back_where_asked(self, case: Case) -> None:
        """Seen elsewhere, the patient goes back to the unit that asked, if their stay there is
        open and the demand says they do (part 6)."""
        demand = self._demand_of(case)
        request = self.truth.get(Request, case.request) if case.request else None
        patient = self.truth.get(Patient, case.subject)
        if demand is None or not demand.returns or request is None or patient is None:
            return
        home = request.from_unit
        if patient.status != "in_care" or patient.unit != case.unit or home in (None, case.unit):
            return
        assert home is not None
        if not any(
            c.unit == home and self.chain(c.unit, c.chain).patient_comes
            for c in self.truth.query(Case, subject=patient.id, status="active")
        ):
            return
        if demand.gives_up is not None and patient.reserved:
            # Theirs was given up: they go to the one found for them (part 6, stage C).
            self.placing.move(patient.id, demand.gives_up.move)
            return
        self._set(patient, unit=home)
        self.note("arrived_in_unit", subject=patient.id, unit=home, back_from=case.unit)
        self.states.arrived_in_unit(patient.id)
        self.upkeep.arrived(patient.id, home)
        self.courses.arrived(patient.id)
        self.teams.arrived(patient.id)
        self._dispatch(home)

    # ============================================================ patients, demand

    def _schedule_arrival(self, source_id: str, ordinal: int, after: float) -> None:
        source = next(s for s in self.population.sources if s.source == source_id)
        factor = self.source_factor(source_id)
        assert source.per_day is not None  # an arrival source says how many come
        curve = RateCurve(
            source=source_id,
            per_day=self.params.fixed(source.per_day[6:]) * factor,
            by_hour=self.params.curve(source.by_hour[6:], 24) if source.by_hour else (1.0,) * 24,
            by_weekday=(
                self.params.curve(source.by_weekday[6:], 7) if source.by_weekday else (1.0,) * 7
            ),
            start_weekday=self.calendar.start_weekday,
            start_second_of_day=self.calendar.start_second_of_day,
            by_month=(
                self.params.curve(source.by_month[6:], 12) if source.by_month else (1.0,) * 12
            ),
            start_ordinal=self.calendar.start_ordinal,
        )
        arrival = self.plugins.arrivals.next_arrival(curve, after, ordinal, self.rng)
        if arrival is None:
            return
        self.clock.schedule_event(
            arrival.at - self.clock.now, E_ARRIVAL, {"source": source_id, "ordinal": ordinal}
        )

    def restart_arrivals(self, first_ordinal: dict[str, int]) -> None:
        """Start every arrival source of this population from now.

        For a run loaded from a snapshot made with another population: the patients in the
        building stay as they were drawn, and this population governs who arrives next.
        """
        for source in self.population.sources:
            if source.kind == "arrival":
                ordinal = first_ordinal.get(source.source, 0)
                self._schedule_arrival(source.source, ordinal, self.clock.now)

    def source_factor(self, source_id: str) -> float:
        """The factor a disruption has put on a demand source; 1 if none."""
        marker = self.truth.get(DemandFactor, source_id)
        return marker.factor if marker is not None else 1.0

    def _on_arrival(self, payload: dict[str, Any]) -> None:
        source_id, ordinal = str(payload["source"]), int(payload["ordinal"])
        self.admit(source_id, ordinal)
        self._schedule_arrival(source_id, ordinal + 1, self.clock.now)

    def admit(self, source_id: str, ordinal: int, booking: str | None = None) -> str:
        """A patient turns up. Their whole clinical course is drawn now, and never again. A booked
        patient's first service waits for their booking's time (H43)."""
        source = next(s for s in self.population.sources if s.source == source_id)
        # The identity comes from the population, never from the hospital: the same population
        # gives the same patients to any hospital, and to a baseline run and an agent run alike.
        patient_id = f"{self.population.population}/{source_id}/{ordinal}"
        journeys, options = self._journey_options(source)
        course = self.plugins.clinical_course.draw(patient_id, options, self.rng)
        journey = next(j for j in journeys if j.journey == course.journey)
        durations, hazards = {}, {}
        for need, ref in journey.needs.items():
            parameter = self.params.get(ref[6:])
            key = None
            if parameter.keyed_by:
                key = (
                    course.acuity
                    if parameter.keyed_by == journey.acuity
                    else course.needs.get(parameter.keyed_by)
                )
            drawn = self.params.value_of(ref[6:], key)
            if drawn.table is not None:
                continue
            if drawn.curve is not None:
                hazards[need] = tuple(drawn.curve)
            else:
                durations[need] = self.params.duration(ref[6:], "course", patient_id, need, key=key)
        services = list(journey.services)
        for branch in journey.branches:
            value = (
                course.acuity if branch.need == journey.acuity else course.needs.get(branch.need)
            )
            if value == branch.value:
                services.extend(branch.then)
        self._create(
            Patient(
                patient_id,
                source=source_id,
                ordinal=ordinal,
                journey=course.journey,
                acuity=course.acuity,
                needs=dict(course.needs),
                durations=durations,
                hazards=hazards,
                remaining=tuple(services),
                arrived=self.clock.now,
                booking=booking,
            ),
            actor="arrivals",
        )
        if journey.course is not None:
            self.courses.draw(patient_id, journey.course)
        self.states.arrived(patient_id, journey.journey)
        self._next_service(patient_id, None)
        return patient_id

    def _journey_options(self, source: Any) -> tuple[list[Any], list[JourneyOption]]:
        journeys = [j for j in self.population.journeys if j.journey in source.journeys]
        options = [
            JourneyOption(
                journey=j.journey,
                share=self.params.fixed(j.share[6:]),
                acuity_shares=self.params.table(j.acuity_shares[6:]) if j.acuity_shares else {},
                need_shares={
                    need: self.params.table(ref[6:])
                    for need, ref in j.needs.items()
                    if (shares := self.params.get(ref[6:]).value) is not None
                    and shares.table is not None
                },
            )
            for j in journeys
        ]
        return journeys, options

    def _expected_length(self, source: Any, subject: str, books: Any) -> float | None:
        """How long a booked case is expected to take (part 3, H63): the quantile of its own
        need's distribution, for the patient the slot is for, plus a fixed allowance. The course
        is drawn by name, so it is the course the patient will have when they come."""
        journeys, options = self._journey_options(source)
        course = self.plugins.clinical_course.draw(subject, options, self.rng)
        journey = next(j for j in journeys if j.journey == course.journey)
        ref = journey.needs.get(books.expected_from)
        if ref is None:
            return None
        parameter = self.params.get(ref[6:])
        key = None
        if parameter.keyed_by:
            key = (
                course.acuity
                if parameter.keyed_by == journey.acuity
                else course.needs.get(parameter.keyed_by)
            )
        value = self.params.value_of(ref[6:], key)
        q = self.params.fixed(books.expected_quantile[6:])
        seconds = quantile(value, q) * UNIT_SECONDS[value.unit]
        if books.expected_plus:
            seconds += self.params.fixed_seconds(books.expected_plus[6:])
        return seconds

    def _next_service(self, patient_id: str, from_unit: str | None) -> None:
        patient = self.truth.require(Patient, patient_id)
        if not patient.remaining:
            if patient.reserved:
                # Gone with a place still held for them elsewhere: it is let go (E9).
                held = self.truth.get(Place, patient.reserved)
                self._set(patient, reserved=None)
                self.placing.kept_over(patient, held, "given_back")
                if held is not None and held.owner == f"{RESERVED}{patient_id}":
                    self._free(held.id)
                    self.note("reservation_released", place=held.id, subject=patient_id)
                    self._dispatch(held.unit)
                patient = self.truth.require(Patient, patient_id)
            self.teams.release(patient_id)
            patient = self.truth.require(Patient, patient_id)
            self._set(patient, status="departed", departed=self.clock.now, unit=None)
            self.note("departed", patient=patient_id)
            self.leaving.departed(patient)
            self._end_asked_left_behind(patient_id)
            self.placing.gone(patient_id)
            self._retire_later("patient", patient_id)
            return
        booking = self.truth.get(Booking, patient.booking) if patient.booking else None
        if booking is not None and booking.service == patient.remaining[0]:
            # Booked (H43): checked in now; what must wait for the booked time waits for it.
            self._set(patient, unit=booking.unit)
            if booking.cancelled and booking.status in ("booked", "awaited"):
                self._set(booking, status="cancelled")
                self.note(
                    "booking_cancelled", booking=booking.id, subject=patient_id, unit=booking.unit
                )
                self._set(self.truth.require(Patient, patient_id), remaining=())
                self._next_service(patient_id, booking.unit)  # called off on the day: home
                return
            if booking.status in ("booked", "awaited"):
                self._start_booked(booking)
            return
        self.request_service(patient.remaining[0], "patient", patient_id, from_unit=from_unit)

    def _case_done(self, case: Case) -> None:
        """A case has ended. If it delivered a service of a patient's journey, move them on."""
        if case.subject_kind != "patient" or case.service is None:
            return
        definition = self.units[case.unit]
        demand = next(
            (d for d in definition.demand if d.service == case.service and d.chain == case.chain),
            None,
        )
        covered = (case.service, *(demand.covers if demand else ()))
        self._service_delivered(case.subject, covered, case.unit)

    def _service_delivered(
        self, patient_id: str, services: tuple[str, ...], unit: str | None = None
    ) -> None:
        patient = self.truth.get(Patient, patient_id)
        if patient is None or patient.status != "in_care":
            return
        remaining = list(patient.remaining)
        if not remaining or remaining[0] != services[0]:
            return  # not the journey's current service: a side request, such as a test
        for service in services:
            if service in remaining:
                remaining.remove(service)
        self._set(patient, remaining=tuple(remaining))
        self.teams.delivered(patient_id, services)
        self._next_service(patient_id, unit)

    # ============================================================ caseloads (H31)

    def _find_reservation(self, case: Case, step: Step) -> Place | None:
        """A place for a step's ``reserves``: free, in the state asked, in a unit that offers the
        service and takes this patient, with someone there with room for one more. ``None`` if
        there is none — and the log says why: none free, none clean, or none staffed."""
        wanted = step.reserves
        assert wanted is not None
        patient = self.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        if patient is not None and patient.reserved:
            return None  # already has one
        terms = self.placing.terms_of(case)
        if terms:
            return self.placing.by_terms(case, step, wanted, terms)
        spoken_for = self.placing.spoken_for(case.subject)
        free = dirty = unstaffed = 0
        offering = [
            u for u, _ in self._units_offering(wanted.service, patient.id if patient else None)
        ]
        if (left := self.placing.leaves(case)) is not None:
            offering = [u for u in offering if u != left]
        would_do: list[Place] = []
        for unit_id in sorted(offering):
            room: bool | None = None  # the same for every place of the unit: asked once
            for place in self.truth.query(Place, unit=unit_id, status="free"):
                if place.place_kind != wanted.kind or place.id in spoken_for:
                    continue
                free += 1
                if wanted.state is not None and place.state != wanted.state:
                    dirty += 1
                    continue
                if room is None:
                    room = self._room_for(case, unit_id, wanted.kind)
                if room:
                    would_do.append(place)
                else:
                    unstaffed += 1
        if would_do:
            return self.placing.choose(case, wanted, would_do)
        if self.teams.on and left is None:
            outside = self.teams.choose_outside(
                case, step, wanted.service, wanted.kind, wanted.state, dirty, spoken_for
            )
            if outside is not None:
                return outside
        why = (
            "no_place_free"
            if free == 0
            else "no_place_ready"
            if dirty == free
            else "no_place_staffed"
        )
        self._note_wait(
            case,
            step,
            why,
            place_kind=wanted.kind,
            free=free,
            not_ready=dirty,
            not_staffed=unstaffed,
        )
        return None

    def _take_reservation(self, case: Case, place: Place, patient: Patient) -> None:
        """The patient a place was held for has come: it is their case's now (H41)."""
        self._set(place, status="held", owner=case.id)
        self._set(case, held=tuple(sorted({*case.held, place.id})))
        self._set(patient, reserved=None)
        self.placing.kept_over(patient, place, "taken")
        self.note("reservation_taken", place=place.id, case=case.id, subject=patient.id)
        if self._caseload_kinds(place.unit, place.place_kind):
            self._restaff(place.unit)

    def _caseload_kinds(self, unit: str, place_kind: str) -> list[tuple[Any, int]]:
        """The caseloads of a unit that cover a kind of place."""
        return [
            (load, limit)
            for load, limit in self.caseloads.get(unit, [])
            if place_kind in load.places
        ]

    def _carers_available(self, unit: str, role: str) -> list[Person]:
        """People of a role on a unit able to take responsibility now: on shift, not absent."""
        return [
            p
            for p in self.truth.query(Person, unit=unit)
            if role in p.roles
            and (
                (p.on_shift and p.status in ("free", "busy", "on_break", "handover"))
                # Someone handing over keeps their patients until the handover ends (H33).
                or p.status == "handover"
            )
        ]

    def _room_for(self, case: Case, unit: str, place_kind: str) -> bool:
        """May this case take a place of this kind here? Only if, for every caseload over it,
        the case already has someone responsible or someone has room for one more — and the unit
        is not closed to new patients (H44)."""
        if self.truth.get(Closure, f"closure/{unit}") is not None and not case.carers:
            return False
        for load, limit in self._caseload_kinds(unit, place_kind):
            if case.carers.get(load.role):
                continue
            mine = {c for c in self._holding(unit, load)}
            if not any(
                len([c for c in p.responsible if c in mine]) < limit
                for p in self._carers_available(unit, load.role)
            ):
                return False
            # Places held for patients on their way count against the room left (H41).
            people = len(self._carers_available(unit, load.role))
            kept = self._reserved_count(unit, load) if load.counts_kept else 0
            if len(mine) + kept >= people * limit:
                return False
        return True

    def _reserved_count(self, unit: str, load: Any) -> int:
        return sum(
            1
            for p in self.truth.query(Place, unit=unit, status="held")
            if p.place_kind in load.places and (p.owner or "").startswith(RESERVED)
        )

    def _holding(self, unit: str, load: Any) -> list[str]:
        """Active cases holding a place of the caseload's kinds in a unit, in a stable order."""
        held = []
        for place in self.truth.query(Place, unit=unit, status="held"):
            if place.place_kind in load.places and place.owner and place.owner not in held:
                case = self.truth.get(Case, place.owner)
                if case is not None and case.status == "active":
                    held.append(place.owner)
        return sorted(held, key=lambda c: (self.truth.require(Case, c).started, c))

    def _knows_for(self, person: Person, case: Case, step: Step, role: str) -> bool:
        """Does this person know what the step needs whoever fills this role to know? (M5)"""
        return not step.needs_known or self.knowledge.may_do(person, case, step, role)

    def _may_do(self, person: Person, case: Case, step: Step, role: str) -> bool:
        """May this person fill this role in this step? Only with the qualifications the step
        requires of the role, and, for a case with someone responsible for it in the role, only
        if it is them. A case under a caseload with nobody responsible waits (H31)."""
        needed = step.requires.get(role, ())
        if needed and not set(needed) <= set(person.qualifications):
            return False
        for load, _ in self.caseloads.get(case.unit, []):
            if load.role != role:
                continue
            carer = case.carers.get(role)
            if carer:
                return carer == person.id
            if any(
                self.truth.get(Place, h) and self.truth.require(Place, h).place_kind in load.places
                for h in case.held
            ):
                return False  # holding such a place with nobody responsible: uncovered
        return True

    def _note_device_wait(self, case: Case, step: Step, kind: str) -> None:
        """Say once why a step waits for a kind of device (H42): all in use, or some out of
        service — faulty, in maintenance or being cleaned — and how many of each."""
        mine = [
            e
            for e in self.truth.all(Equipment)
            if e.equipment_kind == kind and (e.unit == case.unit or e.lent_to == case.unit)
        ]
        counts: dict[str, int] = {}
        for item in mine:
            counts[item.status] = counts.get(item.status, 0) + 1
        out = sum(counts.get(s, 0) for s in ("faulty", "maintenance"))
        why = "device_out_of_service" if out and not counts.get("held") else "device_in_use"
        if out and counts.get("held"):
            why = "device_in_use_or_out_of_service"
        past = self.upkeep.past_need(case.unit, kind)
        extra: dict[str, Any] = {"held_past_need": past} if past else {}
        self._note_wait(
            case,
            step,
            why,
            kind=kind,
            **{f"devices_{k}": v for k, v in sorted(counts.items())},
            **extra,
        )

    def _note_unqualified(self, case: Case, step: Step) -> None:
        """If nobody on shift in the unit holds what a step requires of a role, say so."""
        for role, needed in step.requires.items():
            if not any(
                set(needed) <= set(p.qualifications)
                for p in self._carers_available(case.unit, role)
            ):
                self._note_wait(case, step, "qualification", role=role, needs=list(needed))

    def _dump_notes(self) -> dict[str, Any]:
        return {
            "waits": {case: sorted(why) for case, why in sorted(self._noted_waits.items()) if why},
            "noticed": sorted(self._noticed),
            "misled": sorted(self._misled),
        }

    def _load_notes(self, data: dict[str, Any]) -> None:
        self._noted_waits = {case: set(why) for case, why in data.get("waits", {}).items()}
        self._noticed = set(data.get("noticed", ()))
        self._misled = set(data.get("misled", ()))

    def _note_wait(self, case: Case, step: Step | None, why: str, **detail: Any) -> None:
        """Say once, for each case, cause and spell of waiting, what a case is waiting for."""
        noted = self._noted_waits.setdefault(case.id, set())
        if why in noted:
            return
        noted.add(why)
        self.note(
            "waiting_for",
            why=why,
            case=case.id,
            subject=case.subject,
            unit=case.unit,
            step=step.step if step else None,
            **detail,
        )

    def _restaff(self, unit: str) -> None:
        """Settle who is responsible for whom in a unit's caseloads, as the shortfall plug-in
        decides, and record where the unit stands: counts, and which free places are not
        staffed (H31)."""
        loads = self.caseloads.get(unit)
        if not loads:
            return
        responsible: dict[str, set[str]] = {}
        carers_of: dict[str, dict[str, str | None]] = {}
        not_staffed: set[str] = set()
        free_by_kind: dict[str, list[Place]] = {}
        for place in self.truth.query(Place, unit=unit, status="free"):
            free_by_kind.setdefault(place.place_kind, []).append(place)
        covered_kinds: set[str] = set()
        holding_for: dict[str, set[str]] = {}
        for load, limit in loads:
            people = sorted(self._carers_available(unit, load.role), key=lambda p: p.id)
            holding = self._holding(unit, load)
            holding_for.setdefault(load.role, set()).update(holding)
            in_view = set(holding)
            carers = {p.id: tuple(c for c in p.responsible if c in in_view) for p in people}
            assigned = {c for cases in carers.values() for c in cases}
            unassigned = tuple(c for c in holding if c not in assigned)
            answer = self.plugins.shortfall.assign(
                CaseloadView(unit, load.role, limit, carers, unassigned)
            )
            for carer, their_cases in answer.carers.items():
                responsible.setdefault(carer, set()).update(their_cases)
                for case_id in their_cases:
                    carers_of.setdefault(case_id, {})[load.role] = carer
            for case_id in answer.uncovered:
                carers_of.setdefault(case_id, {})[load.role] = None
            for member in self.truth.query(Person, unit=unit):
                if load.role in member.roles:
                    responsible.setdefault(member.id, set())
            kept = self._reserved_count(unit, load) if load.counts_kept else 0
            spare = max(0, len(people) * limit - len(holding) - kept)
            free = sorted(
                (p for kind in load.places for p in free_by_kind.get(kind, [])), key=lambda p: p.id
            )
            if self.truth.get(Closure, f"closure/{unit}") is not None:
                spare = 0  # closed: no free place is staffed for anyone new
            not_staffed.update(p.id for p in free[spare:])
            covered_kinds.update(load.places)
            over = sum(max(0, len(c) - limit) for c in answer.carers.values())
            self._record_staffing(
                unit,
                load,
                limit,
                people=len(people),
                patients=len(holding),
                over=over,
                uncovered=len(answer.uncovered),
                not_staffed=len(free[spare:]),
                ask_cover=answer.ask_cover,
            )
        # A case that holds no place under a role's caseload any more has nobody responsible for
        # it in that role: its carer is not kept, to be waited for or to open a closed unit (E8).
        for case in self.truth.query(Case, unit=unit, status="active"):
            for role_code in sorted(case.carers):
                if role_code in holding_for and case.id not in holding_for[role_code]:
                    carers_of.setdefault(case.id, {}).setdefault(role_code, None)
        # Apply: who is responsible for which cases, and which cases have whom.
        for person_id, held_cases in sorted(responsible.items()):
            holder = self.truth.require(Person, person_id)
            ordered = tuple(sorted(held_cases))
            if ordered != holder.responsible:
                self._set(holder, responsible=ordered)
        for case_id, roles in sorted(carers_of.items()):
            case = self.truth.require(Case, case_id)
            new: dict[str, str] = {**case.carers}
            for role_code, carer_id in roles.items():
                if carer_id is None:
                    new.pop(role_code, None)
                else:
                    new[role_code] = carer_id
            if new != case.carers:
                self._set(case, carers=new)
        for kind in sorted(covered_kinds):  # sorted: a set's order hangs on hashing (E7)
            for place in free_by_kind.get(kind, []):
                staffed = place.id not in not_staffed
                if place.staffed != staffed:
                    self._set(place, staffed=staffed)
        for place in self.truth.query(Place, unit=unit, status="held"):
            if not place.staffed:
                self._set(place, staffed=True)

    def _record_staffing(
        self, unit: str, load: Any, limit: int, *, ask_cover: int, **counts: int
    ) -> None:
        staffing_id = f"staffing/{unit}/{load.role}"
        current = self.truth.get(Staffing, staffing_id)
        cover = current.cover_request if current else None
        if cover is not None:
            request = self.truth.get(Request, cover)
            if request is None or request.status == "done":
                cover = None
        if ask_cover > 0 and cover is None and load.cover_service:
            cover = self.request_service(
                load.cover_service, "unit", unit, from_unit=unit, origin=staffing_id
            )
            self.note("cover_asked", unit=unit, role=load.role, people=ask_cover, request=cover)
        fields: dict[str, Any] = {"limit": limit, "cover_request": cover, **counts}
        if current is None:
            self._create(Staffing(staffing_id, unit=unit, role=load.role, **fields))
        elif any(getattr(current, k) != v for k, v in fields.items()):
            self._set(current, "world", **fields)

    # ======================================================== moving staff (H32)

    def move_staff(
        self,
        person_id: str,
        to_unit: str,
        *,
        actor: str = "world",
        until: float | None = None,
        request: str | None = None,
        homeward: bool = False,
        planned: bool = False,
    ) -> tuple[bool, str]:
        """Move a member of staff to work in another unit, if the staff-move plug-in agrees.

        They travel for the time the hospital's travel table gives, and take no work on the way;
        their patients in the unit they leave are settled by its shortfall rule. With ``until``
        they go home when that time comes, or as soon as they are free after it. Returns whether
        the move is made, and why.
        """
        person = self.truth.get(Person, person_id)
        if person is None:
            return False, "no-such-person"
        if to_unit not in self.units:
            return False, "no-such-unit"
        view = MoveView(
            person=person.id,
            roles=person.roles,
            from_unit=person.unit,
            to_unit=to_unit,
            allowed=to_unit in (person.home_unit, *person.may_work_in),
            on_shift=person.on_shift,
            status=person.status if person.owner is None else "busy",
            leaves_over=self._over_without(person),
        )
        if homeward:
            answer = MoveAnswer(True, "lent-time-up")
        elif planned:
            # Planned ahead for a shift by a script (C1): sent before the shift, so the rule
            # about being on shift and free is not asked; where they may work still is.
            answer = MoveAnswer(view.allowed, "planned" if view.allowed else "not-allowed")
        else:
            answer = self.plugins.staff_move.decide(view)
        self.note(
            "staff_move",
            person=person.id,
            from_unit=person.unit,
            to_unit=to_unit,
            accepted=answer.accepted,
            reason=answer.reason,
            by=actor,
            request=request,
        )
        if not answer.accepted:
            return False, answer.reason
        origin = person.unit
        self._set(person, actor, unit=to_unit, status="travelling", responsible=())
        self.clock.schedule_event(
            self._travel(origin, to_unit), E_STAFF_ARRIVE, {"person": person.id}
        )
        if until is not None and to_unit != person.home_unit:
            self.clock.schedule_event(
                max(0.0, until - self.clock.now),
                E_STAFF_RETURN,
                {"person": person.id, "unit": to_unit},
            )
        self._restaff(origin)
        self._dispatch(origin)
        return True, answer.reason

    def _on_staff_arrive(self, payload: dict[str, Any]) -> None:
        person = self.truth.get(Person, str(payload["person"]))
        if person is None or person.status != "travelling":
            return
        self._set(person, status="free")
        self.note("staff_arrived", person=person.id, unit=person.unit)
        self._restaff(person.unit)
        self._dispatch(person.unit)

    def _on_staff_return(self, payload: dict[str, Any]) -> None:
        person = self.truth.get(Person, str(payload["person"]))
        if person is None or person.unit != payload["unit"] or person.unit == person.home_unit:
            return
        self._set(person, going_home=True)
        person = self.truth.require(Person, person.id)
        if person.status == "free" and person.owner is None:
            self._go_home(person)
        # Otherwise when they are next free, on shift or not (E4).

    def _go_home(self, person: Person) -> None:
        """The time a unit was lent someone for is up: they go home, whether or not they are on
        shift. It was agreed when they were lent, so the move rule is not asked again (E4)."""
        if person.status != "free" or person.owner is not None:
            return
        self._set(person, going_home=False)
        if person.unit != person.home_unit:
            self.move_staff(person.id, person.home_unit, actor="world", homeward=True)

    def roster(self, until: float, since: float | None = None) -> dict[str, Any]:
        """Everyone's shifts from ``since`` (now, if not given) to ``until``, from the resolved
        content, and what scripts say ahead of time will change them (H32, ``CHANGES_NEEDED.md``
        §1.8). For the view index to carry, so a person's schedule to come can be shown.

        ``people``: person -> ``{"unit", "home_unit", "shifts": [[start, end], ...]}``. ``planned``:
        the scripted absences, returns and moves still to come, as the script states them — who
        exactly is taken is decided when the moment comes.
        """
        start = self.clock.now if since is None else since
        people: dict[str, Any] = {}
        spans: dict[str, list[list[float]]] = {}
        for name in sorted(self.hospital.shifts):
            spans[name] = self._shift_spans(name, start, until)
        for person in self.truth.all(Person):
            people[person.id] = {
                "unit": person.unit,
                "home_unit": person.home_unit,
                "shifts": spans.get(person.shift, [[start, until]]),
            }
        planned = []
        for event in self.clock.pending_events():
            if event.kind != E_DISRUPTION or event.time > until:
                continue
            for change in event.payload.get("changes", []):
                if change.get("change") in ("staff_absent", "staff_return", "move_staff"):
                    planned.append({"at": event.time, **change})
        maintenance = []
        for item in self.truth.all(Equipment):
            spec = self.kits.get((item.unit, item.equipment_kind))
            if item.maintenance_due is None or spec is None or spec.maintenance_every is None:
                continue
            every = self.params.fixed_seconds(spec.maintenance_every[6:])
            due = item.maintenance_due
            while due <= until and every > 0:
                if due >= start:
                    maintenance.append({"equipment": item.id, "at": due})
                due += every
        maintenance.sort(key=lambda m: (m["at"], m["equipment"]))
        return {
            "since": start,
            "until": until,
            "people": people,
            "planned": planned,
            "maintenance": maintenance,
        }

    def _shift_spans(self, shift: str, start: float, until: float) -> list[list[float]]:
        """The stretches between ``start`` and ``until`` when a shift is on."""
        spec = self.hospital.shifts.get(shift)
        if spec is None:
            return [[start, until]]
        from wardsim_content.offsets import parse_time_of_day

        on, off = parse_time_of_day(spec.start), parse_time_of_day(spec.end) % DAY
        if on == off:
            return [[start, until]]
        spans: list[list[float]] = []
        day_start = start - self.calendar.second_of_day(start)
        day = day_start - DAY
        days = self._shift_days(shift) if spec.days else None
        while day < until:
            begin = day + on
            end = day + off if off > on else day + DAY + off
            runs = days is None or self.calendar.weekday(day) in days
            if runs and end > start and begin < until:
                spans.append([max(begin, start), min(end, until)])
            day += DAY
        return spans

    # ====================================================== a shift's frictions (H33)

    def _note_noticed(self, person: Person, ready: ReadyStep) -> None:
        """With staff who look now and then: log the first time anyone sees a piece of ready
        work, naming who and when (H33, ``CHANGES_NEEDED.md`` §1.5)."""
        seen_at = getattr(self.plugins.staff_rules, "seen_at", None)
        if seen_at is None or ready.id in self._noticed:
            return
        at = float(seen_at(self._view(person), ready))
        if at <= self.clock.now:
            self._noticed.add(ready.id)
            self.note("noticed", step=ready.id, person=person.id, at=at, ready=ready.ready_since)

    def _schedule_breaks(self, person: Person) -> None:
        """Breaks spread evenly over what is left of the shift, if the behaviour has breaks."""
        if not self.params.has(P_BREAK_LENGTH) or person.shift not in self.hospital.shifts:
            return
        count = int(self.params.fixed(P_BREAKS)) if self.params.has(P_BREAKS) else 1
        edges = self._shift_boundaries(person.shift, self.clock.now)
        if not edges:
            return
        # Of the next start and end, the end is the edge after which they are off shift.
        end = next((t for t in edges if not self._in_shift(person.shift, t + 1.0)), edges[-1])
        span = end - self.clock.now
        for k in range(1, count + 1):
            self.clock.schedule_event(
                span * k / (count + 1), E_BREAK, {"person": person.id, "k": k}
            )

    def _on_break(self, payload: dict[str, Any]) -> None:
        person = self.truth.get(Person, str(payload["person"]))
        if person is None or not person.on_shift or person.status in ("absent", "travelling"):
            return
        role = person.roles[0] if person.roles else None
        share = self.params.fixed(P_BREAK_TAKEN, role) if self.params.has(P_BREAK_TAKEN) else 1.0
        if self.rng.uniform("break", person.id, int(self.clock.now), payload.get("k", 1)) >= share:
            self.note("break_missed", person=person.id, unit=person.unit)
            return
        if person.status == "free" and person.owner is None:
            self._start_break(person)
        else:
            self._set(person, break_due=self.clock.now)  # as soon as they are free

    def _start_break(self, person: Person) -> None:
        length = self.params.duration(P_BREAK_LENGTH, "break", person.id, int(self.clock.now))
        self._set(person, status="on_break", break_due=None)
        self.note("break", person=person.id, unit=person.unit, seconds=length)
        self.clock.schedule_event(length, E_BREAK_END, {"person": person.id})

    def _on_break_end(self, payload: dict[str, Any]) -> None:
        person = self.truth.get(Person, str(payload["person"]))
        if person is None or person.status != "on_break":
            return
        self._set(person, status="free")
        self._dispatch(person.unit)

    def _on_handover(self, payload: dict[str, Any]) -> None:
        """At a change of shift: each person leaving who is free hands over to one arriving, of
        the same role and unit, for the time their patients take. Neither takes new work while it
        runs; responsibility passes when it ends."""
        now = self.clock.now
        for unit in payload["units"]:
            people = sorted(self.truth.query(Person, unit=unit), key=lambda p: p.id)
            for role in sorted({r for p in people for r in p.roles}):
                leaving = [
                    p
                    for p in people
                    if role in p.roles
                    and not p.on_shift
                    and p.shift_edge == now
                    and p.status == "free"
                    and p.owner is None
                ]
                arriving = [
                    p
                    for p in people
                    if role in p.roles and p.on_shift and p.shift_edge == now and p.status == "free"
                ]
                active = len(self.truth.query(Case, unit=unit, status="active"))
                for leaver, arriver in zip(leaving, arriving, strict=False):
                    patients = len(leaver.responsible) or -(-active // max(1, len(leaving)))
                    per = self.params.duration(
                        P_HANDOVER, "handover", leaver.id, int(now), key=role
                    )
                    seconds = per * max(1, patients)
                    self._set(leaver, status="handover")
                    self._set(arriver, status="handover")
                    self.knowledge.pass_on(leaver.id, arriver.id, "handover")
                    self.note(
                        "handover",
                        unit=unit,
                        leaving=leaver.id,
                        arriving=arriver.id,
                        patients=patients,
                        seconds=seconds,
                    )
                    self.clock.schedule_event(
                        seconds, E_HANDOVER_END, {"people": [leaver.id, arriver.id], "unit": unit}
                    )
            self._restaff(unit)
            self._dispatch(unit)

    def _on_handover_end(self, payload: dict[str, Any]) -> None:
        for person_id in payload["people"]:
            person = self.truth.get(Person, person_id)
            if person is not None and person.status == "handover":
                self._set(person, status="free")
        unit = str(payload["unit"])
        self._restaff(unit)
        self._dispatch(unit)

    def _over_without(self, person: Person) -> int:
        """How far over its caseload limit a person's unit would be without them."""
        over = 0
        for load, limit in self.caseloads.get(person.unit, []):
            if load.role not in person.roles:
                continue
            others = [
                p for p in self._carers_available(person.unit, load.role) if p.id != person.id
            ]
            over += max(0, len(self._holding(person.unit, load)) - len(others) * limit)
        return over

    def _spare_without(self, person: Person, role: str) -> int:
        """How much room a person's unit would have left without them, in the role."""
        for load, limit in self.caseloads.get(person.unit, []):
            if load.role == role:
                others = [p for p in self._carers_available(person.unit, role) if p.id != person.id]
                return len(others) * limit - len(self._holding(person.unit, load))
        # No caseload there: as many as there are others of the role free to carry on.
        return len([p for p in self._carers_available(person.unit, role) if p.id != person.id])

    def _answer_move(self, request: Request) -> None:
        """A request of the staff-move service is answered (H32): move the person it names to
        where it says, or — a call for cover from a unit — move whoever the plug-in picks."""
        outcome = "refused:nobody"
        if request.subject_kind == "person" and request.location:
            to_unit = request.location
            place = self.truth.get(Place, to_unit)
            if place is not None:
                to_unit = place.unit
            accepted, reason = self.move_staff(
                request.subject, to_unit, actor=request.origin or "world", request=request.id
            )
            outcome = "accepted" if accepted else f"refused:{reason}"
        elif request.subject_kind == "unit" and request.subject in self.units:
            role = (request.origin or "").rpartition("/")[2]
            candidates = [
                CoverCandidate(p.id, p.unit, self._spare_without(p, role))
                for p in self.truth.all(Person)
                if role in p.roles
                and p.unit != request.subject
                and request.subject in (p.home_unit, *p.may_work_in)
                and p.on_shift
                and p.status == "free"
                and p.owner is None
            ]
            chosen = self.plugins.staff_move.cover(request.subject, role, candidates)
            if chosen is not None:
                accepted, reason = self.move_staff(
                    chosen, request.subject, actor="cover", request=request.id
                )
                outcome = "accepted" if accepted else f"refused:{reason}"
        self._set(request, outcome=outcome)

    # ============================================ what an entry involves (H37)

    #: Note fields that name a subject, a place, a person, a device or a unit.
    _NOTE_SUBJECT = ("subject", "patient")
    _NOTE_PLACES = ("place",)
    _NOTE_PEOPLE = ("person", "leaving", "arriving", "by", "escort", "carer")
    _NOTE_DEVICES = ("equipment",)
    _NOTE_UNITS = ("unit", "from_unit", "to_unit", "to", "owner")

    def _involves(self, kind: EntryKind, payload: dict[str, Any]) -> dict[str, Any] | None:
        """The subject, places, people, devices and units an entry is about, so a reader of the
        log can follow any one of them without guessing (``CHANGES_NEEDED.md`` §4.7)."""
        found: dict[str, Any] = {
            "subject": None,
            "places": [],
            "people": [],
            "devices": [],
            "units": [],
        }

        def add(key: str, value: Any) -> None:
            if isinstance(value, str) and value and value not in found[key]:
                found[key].append(value)

        if kind is EntryKind.TRUTH and payload.get("entityKind"):
            data = payload.get("after") or payload.get("before") or {}
            self._involves_entity(str(payload["entityKind"]), data, found, add)
        elif kind in (EntryKind.TRUTH, EntryKind.DISRUPTION):
            for key in self._NOTE_SUBJECT:
                if isinstance(payload.get(key), str):
                    found["subject"] = payload[key]
            for key in ("case", "step"):
                if found["subject"] is None and isinstance(payload.get(key), str):
                    found["subject"] = _subject_of(payload[key])
            for key in self._NOTE_PLACES:
                add("places", payload.get(key))
            for key in self._NOTE_PEOPLE:
                add("people", payload.get(key))
            for key in self._NOTE_DEVICES:
                add("devices", payload.get(key))
            for key in self._NOTE_UNITS:
                value = payload.get(key)
                if value in self.units:
                    add("units", value)
            if kind is EntryKind.DISRUPTION:
                add("units", payload.get("unit"))
                add("units", payload.get("from"))
        else:
            return None
        out = {k: v for k, v in found.items() if v}
        return out or None

    def _involves_entity(
        self, kind: str, data: dict[str, Any], found: dict[str, Any], add: Any
    ) -> None:
        unit = data.get("unit")
        if kind == "patient":
            found["subject"] = data.get("id")
            add("units", unit)
            add("units", data.get("transit_to"))
            add("people", data.get("transit_by"))
        elif kind == "case":
            found["subject"] = data.get("subject")
            add("units", unit)
            for held in data.get("held") or ():
                if held in self._place_ids():
                    add("places", held)
            for person in (data.get("carers") or {}).values():
                add("people", person)
            add("places", data.get("seat"))
        elif kind == "step":
            found["subject"] = _subject_of(str(data.get("case", "")))
            add("units", unit)
            add("places", data.get("place"))
            for person in data.get("workers") or ():
                add("people", person)
            for device in data.get("equipment") or ():
                add("devices", device)
        elif kind == "person":
            add("people", data.get("id"))
            add("units", unit)
            add("units", data.get("home_unit"))
            add("units", data.get("at"))
            if data.get("step"):
                found["subject"] = _subject_of(str(data["step"]).rpartition("/")[0])
        elif kind == "place":
            add("places", data.get("id"))
            add("units", unit)
            if data.get("owner"):
                found["subject"] = _subject_of(str(data["owner"]))
        elif kind == "equipment":
            add("devices", data.get("id"))
            add("units", unit)
            add("units", data.get("lent_to"))
            location = data.get("location")
            if location in self._place_ids():
                add("places", location)
            if data.get("owner"):
                found["subject"] = _subject_of(str(data["owner"]))
        elif kind in ("request", "booking"):
            if data.get("subject_kind", "patient") == "patient":
                found["subject"] = data.get("subject")
            add("units", unit)
            add("units", data.get("from_unit"))
            add("units", data.get("answered_by"))
            add("places", data.get("place"))
        elif kind == "message":
            add("people", data.get("owner"))
            about = (data.get("about") or {}).get("subject")
            if isinstance(about, str) and about in self._place_ids():
                add("places", about)
        elif kind == "staffing":
            add("units", unit)

    def _place_ids(self) -> set[str]:
        if not hasattr(self, "_places_cache"):
            self._places_cache = {p.id for p in self.truth.all(Place)}
        if len(self._places_cache) == 0:
            self._places_cache = {p.id for p in self.truth.all(Place)}
        return self._places_cache

    # ================================================================ retirement

    def _next_number(self, entity_type: Any, subject: str) -> int:
        """The next number for a case, request or booking of a subject (H27).

        Not a count of what is in memory: finished ones are retired. The highest number still
        live, or the highest the subject's tally says was retired, whichever is more, plus one.
        """
        used = 0
        for entity in self.truth.query(entity_type, subject=subject):
            tail = entity.id.rpartition("/")[2]
            if tail.isdigit():
                used = max(used, int(tail))
        tally = self.truth.get(Tally, f"tally/{subject}")
        if tally is not None:
            used = max(used, tally.high.get(entity_type.kind, 0))
        return used + 1

    def _retire_later(self, subject_kind: str, subject: str) -> None:
        """Look, once the present moment has settled, at whether what is finished for this
        subject can leave memory. An event, so a snapshot taken now still holds the look."""
        if not self.retire_finished:
            return
        self.clock.schedule_event(0.0, E_RETIRE, {"kind": subject_kind, "subject": subject})

    def _on_retire(self, payload: dict[str, Any]) -> None:
        self.retire(str(payload["kind"]), str(payload["subject"]))

    def retire(self, subject_kind: str, subject: str) -> int:
        """Remove from the truth store what is finished for a subject, once it is in the log
        (H27, ``CHANGES_NEEDED.md`` §3.4). Returns how many entities left.

        A patient who has departed, with no case running, no request open and no booking to
        come, leaves with everything of theirs: cases, steps, requests, bookings; a patient in
        care keeps everything. For any other subject — a place — once no case of its is running,
        its finished cases, their steps and its finished requests leave, and the subject's tally
        keeps the highest numbers used. Each removal goes
        through the store's one door, so the log says when each thing left memory; nothing is
        lost, because the log holds every version of it.
        """
        whole = subject_kind == "patient"
        if whole:
            patient = self.truth.get(Patient, subject)
            if patient is None:
                return self._retire_unattended(subject)
            if patient.status != "departed":
                # A patient in care keeps everything: a step may wait on what they asked for.
                return 0
        cases = self.truth.query(Case, subject=subject)
        requests = self.truth.query(Request, subject=subject)
        bookings = self.truth.query(Booking, subject=subject)
        if any(c.status == "active" for c in cases):
            return 0  # something of theirs is still under way: look again when it ends
        if whole and (
            any(r.status != "done" for r in requests) or any(b.status == "booked" for b in bookings)
        ):
            return 0
        if not whole:
            # A place, say: its finished cases leave, and the requests made for it that are done.
            requests = [r for r in requests if r.status == "done"]
            bookings = []
        gone = 0
        high: dict[str, int] = {}
        for case in cases:
            self._noted_waits.pop(case.id, None)
            for state in self.steps_of(case.id):
                self._misled.discard(state.id)
                self._noticed.discard(state.id)
                self.truth.submit(remove(StepState.kind, state.id, actor=RETIRE))
                gone += 1
        for entity_type, things in ((Case, cases), (Request, requests), (Booking, bookings)):
            for thing in things:
                tail = thing.id.rpartition("/")[2]
                if tail.isdigit():
                    high[entity_type.kind] = max(high.get(entity_type.kind, 0), int(tail))
                self.truth.submit(remove(entity_type.kind, thing.id, actor=RETIRE))
                gone += 1
        if whole:
            for result in self.truth.query(Result, subject=subject):
                self.truth.submit(remove(Result.kind, result.id, actor=RETIRE))
                gone += 1
        tally = self.truth.get(Tally, f"tally/{subject}")
        if whole:
            if tally is not None:
                self.truth.submit(remove(Tally.kind, tally.id, actor=RETIRE))
            self.truth.submit(remove(Patient.kind, subject, actor=RETIRE))
            return gone + 1
        if high:
            merged = dict(tally.high) if tally is not None else {}
            for kind, number in high.items():
                merged[kind] = max(merged.get(kind, 0), number)
            if tally is None:
                self._create(Tally(f"tally/{subject}", subject=subject, high=merged), RETIRE)
            elif merged != tally.high:
                self._set(tally, RETIRE, high=merged)
        return gone

    def _retire_unattended(self, subject: str) -> int:
        """A booked patient who never came, or whose booking was called off (H44): their
        booking leaves memory, and the subject's tally with it, once nothing else of theirs is
        to come."""
        bookings = self.truth.query(Booking, subject=subject)
        if not bookings or any(b.status not in ("not_attended", "cancelled") for b in bookings):
            return 0
        if self.truth.query(Case, subject=subject):
            return 0
        if self.truth.query(Request, subject=subject):
            return 0
        for booking in bookings:
            self.truth.submit(remove(Booking.kind, booking.id, actor=RETIRE))
        tally = self.truth.get(Tally, f"tally/{subject}")
        if tally is not None:
            self.truth.submit(remove(Tally.kind, tally.id, actor=RETIRE))
        return len(bookings)

    # =================================================================== booking

    def book(
        self,
        unit: str,
        service: str,
        subject: str,
        start: float,
        *,
        people: dict[str, str] | None = None,
        slot_owner: str | None = None,
    ) -> str:
        """Reserve time on a unit's bookable place, and on named people, for a subject."""
        definition = self.units[unit]
        demand = next(
            (d for d in definition.demand if d.service == service and d.source == "booking"), None
        )
        if demand is None or demand.books is None:
            raise WorldError(f"unit '{unit}' takes no bookings for '{service}'")
        booking_id = f"booking/{subject}/{self._next_number(Booking, subject)}"
        duration = 0.0
        if demand.books.duration.startswith("param:"):
            duration = self.params.duration(demand.books.duration[6:], "booking", subject, service)
        released_at = None
        if demand.slot_ownership is not None:
            lead = self.params.fixed_seconds(demand.slot_ownership.release_before_start[6:])
            released_at = start - lead
        self._create(
            Booking(
                booking_id,
                unit=unit,
                place=demand.books.place,
                people=dict(people or {}),
                start=start,
                duration=duration,
                subject=subject,
                service=service,
                slot_owner=slot_owner,
                released_at=released_at,
            )
        )
        self.clock.schedule_event(
            max(0.0, start - self.clock.now), E_BOOKING_DUE, {"booking": booking_id}
        )
        return booking_id

    def may_book(self, booking_owner: str | None, released_at: float | None, who: str) -> bool:
        """A slot with an owner can be booked only by its owner until it is released."""
        if booking_owner is None or who == booking_owner:
            return True
        return released_at is not None and self.clock.now >= released_at

    def _on_booking_due(self, payload: dict[str, Any]) -> None:
        booking = self.truth.get(Booking, str(payload["booking"]))
        if booking is None or booking.status != "booked":
            return  # begun on arrival, cancelled or released
        patient = self.truth.get(Patient, booking.subject)
        unmet = None if booking.awaits_arrival else self.timing.slot_unmet(booking)
        if unmet is not None:
            # Booked by hand, and not ready when the slot comes (M7): lost, and booked again. A
            # patient who checked in early is checked at their booked step instead.
            self._rebook(booking, unmet)
            return
        if not booking.awaits_arrival:
            self._start_booked(booking)  # booked by hand, for whoever it names
            return
        if patient is not None:
            return  # here already: checked in, and the case began on arrival
        if booking.cancelled:
            # Called off on the day (H43), before they came: the slot is free.
            self._set(booking, status="cancelled")
            self.note(
                "booking_cancelled", booking=booking.id, subject=booking.subject, unit=booking.unit
            )
            self._retire_later("patient", booking.subject)
            return
        if patient is None:
            missed = booking.no_show
            self._set(booking, status="not_attended" if missed else "awaited")
            self.note(
                "booking_not_attended" if missed else "booking_awaited",
                booking=booking.id,
                subject=booking.subject,
                unit=booking.unit,
            )
            if missed:
                self._retire_later("patient", booking.subject)
            return
        self._start_booked(booking)

    def _start_booked(self, booking: Booking) -> None:
        definition = self.units[booking.unit]
        demand = next(d for d in definition.demand if d.service == booking.service and d.books)
        case = self.start_case(
            booking.unit,
            demand.chain,
            "patient",
            booking.subject,
            service=booking.service,
            booking=booking.id,
        )
        self._set(self.truth.require(Booking, booking.id), status="started", case=case)

    def _on_reopen(self, payload: dict[str, Any]) -> None:
        unit = str(payload["unit"])
        closure = self.truth.get(Closure, f"closure/{unit}")
        if closure is None:
            return
        if not payload.get("force"):
            # A timed closure's own reopening opens only that closure: not one made since, for
            # longer or with no end (E2).
            meant = payload.get("until")
            if closure.until is None or (
                meant is not None and abs(closure.until - float(meant)) > 1.0
            ):
                return
            if meant is None and closure.until > self.clock.now + 1.0:
                return  # scheduled before closures carried their end: as before
        self.truth.submit(remove("closure", closure.id, actor="disruption"))
        self.note("unit_opened", unit=unit)
        self._restaff(unit)
        for each in sorted(self.units):
            self._dispatch(each)  # whoever was waiting for a place there may take one now

    # ------------------------------------------------- booked patients (H43)

    def _on_booking_day(self, payload: dict[str, Any]) -> None:
        source = str(payload["source"])
        today = self.clock.now - self.calendar.second_of_day(self.clock.now)
        self._book_day(source, today + DAY)
        self.clock.schedule_event(DAY, E_BOOKING_DAY, {"source": source})

    def _book_day(self, source_id: str, day: float) -> None:
        """Fill a day's sessions: each bookable place of every unit that takes bookings for the
        source's service, slot after slot from each session's start, each slot as long as the
        booking's planned length, until the next would run past the session's end. Each slot is a
        patient to come — or not: their not coming, and a cancellation on the day, are drawn
        now, by name (H43)."""
        source = next(s for s in self.population.sources if s.source == source_id)
        tally = self.truth.get(Tally, f"tally/source/{source_id}")
        ordinal = tally.high.get("booking", 0) if tally else 0
        start_ordinal = ordinal
        for unit_id, demand in self._units_offering(source.service):
            if demand.source != "booking" or demand.books is None:
                continue
            books = demand.books
            places = sorted(
                (p for p in self.truth.query(Place, unit=unit_id) if p.place_kind == books.place),
                key=lambda p: p.id,
            )
            lead = (
                self.params.fixed_seconds(books.arrive_before[6:]) if books.arrive_before else 0.0
            )
            for session in books.sessions:
                days, start, end = self.params.hours(session[6:])
                if self.calendar.weekday(day) not in days:
                    continue
                for _place in places:
                    at = day + start
                    while True:
                        subject = f"{self.population.population}/{source_id}/{ordinal}"
                        # Each slot as long as its booking's planned length, from content (E11),
                        # or, if content asks, as its own case is expected to take (H63).
                        expected = (
                            self._expected_length(source, subject, books)
                            if books.expected_from
                            else None
                        )
                        planned = (
                            expected
                            if expected is not None
                            else self.params.duration(
                                books.duration[6:], "booking", subject, source.service
                            )
                        )
                        if planned <= 0:
                            raise WorldError(f"a booking at {unit_id} has no planned length")
                        if at + planned > day + end:
                            break
                        if at - lead < self.clock.now:
                            at += planned  # too late to book: the slot stays empty
                            continue
                        self._book_one(source, unit_id, subject, ordinal, at, lead)
                        ordinal += 1
                        at += planned
        if ordinal != start_ordinal:
            high = {"booking": ordinal}
            if tally is None:
                self._create(
                    Tally(f"tally/source/{source_id}", subject=f"source/{source_id}", high=high)
                )
            else:
                self._set(tally, high=high)

    def _book_one(
        self, source: Any, unit_id: str, subject: str, ordinal: int, at: float, lead: float
    ) -> None:
        booking_id = self.book(unit_id, source.service, subject, at)
        no_show = bool(
            source.no_show
            and self.rng.uniform("booking", subject, "no-show")
            < self.params.fixed(source.no_show[6:])
        )
        cancelled = bool(
            not no_show
            and source.cancelled
            and self.rng.uniform("booking", subject, "cancelled")
            < self.params.fixed(source.cancelled[6:])
        )
        self._set(
            self.truth.require(Booking, booking_id),
            no_show=no_show,
            cancelled=cancelled,
            awaits_arrival=True,
        )
        if no_show:
            return
        offset = 0.0
        if source.punctuality:
            shares = self.params.table(source.punctuality[6:])
            minutes = sorted(shares, key=float)
            offset = 60.0 * float(
                self.rng.choice(
                    minutes, [shares[m] for m in minutes], "booking", subject, "punctuality"
                )
            )
        comes = max(self.clock.now, at - lead + offset)
        self.clock.schedule_event(
            comes - self.clock.now,
            E_BOOKED_ARRIVAL,
            {"source": source.source, "ordinal": ordinal, "booking": booking_id},
        )

    def _on_booked_arrival(self, payload: dict[str, Any]) -> None:
        booking = self.truth.get(Booking, str(payload["booking"]))
        if booking is None or booking.status in ("cancelled", "not_attended", "released"):
            return
        if booking.cancelled:
            # Called off on the day, before they set out (H43): the slot is free.
            self._set(booking, status="cancelled")
            self.note(
                "booking_cancelled", booking=booking.id, subject=booking.subject, unit=booking.unit
            )
            self._retire_later("patient", booking.subject)
            return
        self.admit(str(payload["source"]), int(payload["ordinal"]), booking=booking.id)

    # ================================================================== measures

    def mechanisms(self) -> tuple[str, ...]:
        """What this configuration turns on (part 3, H61): each plug-in's binding, and each
        capability content may turn on, by a neutral name. A measure that depends on one that is
        absent is reported inactive by a judge, never as zero. Names nothing of a hospital."""
        found: set[str] = {f"plugin:{k}={v}" for k, v in self.plugins.bound.items()}
        units = list(self.units.values())
        steps = [s for d in units for c in d.chains for s in c.steps]
        flags = {
            "caseload": any(d.caseload for d in units),
            "facts": self.knowledge.on,
            "timetables": any(d.timetables for d in units),
            "dues": any(d.dues for d in units),
            "calls": any(d.calls is not None for d in units),
            "teams": self.teams.on,
            "intentions": any(s.intends for s in steps),
            "together": any(s.together is not None for s in steps),
            "windows": any(s.window is not None for s in steps),
            "sign-off": any(s.needs_sign_off for s in steps),
            "slot-conditions": any(
                d.books is not None and d.books.conditions for u in units for d in u.demand
            ),
            "bookings": any(
                d.books is not None and d.books.sessions for u in units for d in u.demand
            ),
            "course": any(j.course is not None for j in self.population.journeys),
            # Part 5: a patient who changes; and a set-up made for showing.
            "clinical": self.population.clinical is not None,
            # Part 6: a patient is fit to go, or not, and some come back.
            "leaving": self.leaving.spec is not None,
            "placing": self.placing.on,
            "foretelling": bool(self.foretelling.units),
            "results": self.results.on,
            "demonstration": self.demonstration,
        }
        found.update(name for name, on in flags.items() if on)
        return tuple(sorted(found))

    def measures(
        self,
        entries: Iterable[dict[str, Any]],
        extra: Iterable[Measure] = (),
        *,
        start: float = 0.0,
        initial: dict[str, list[dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        """The measures every unit's definition names, computed from a run log.

        ``entries`` are log entries as plain data. ``extra`` are measures a run manifest asked
        for beyond those; they are computed for every unit. Counts, times and durations only.
        A run that began from a snapshot gives the time it began and the truth it began with.
        """
        log = measuring.Log(entries, self.clock.now, start=start, initial=initial)
        extra = tuple(extra)
        out: dict[str, Any] = {}
        for unit_id, definition in sorted(self.units.items()):
            out[unit_id] = measuring.compute(
                unit_id,
                definition,
                (*definition.measures, *extra),
                log,
                start_second_of_day=self.calendar.start_second_of_day,
            )
        return out

    # =============================================================== disruptions

    def schedule_disruption(
        self,
        at: float,
        changes: list[dict[str, Any]],
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> None:
        """Lay a scripted change over the running world at a simulated time. Its name and
        description go in the log with it, marked planned (H37)."""
        payload: dict[str, Any] = {"changes": changes}
        if name:
            payload["name"] = name
        if description:
            payload["description"] = description
        self.clock.schedule_event(max(0.0, at - self.clock.now), E_DISRUPTION, payload)

    def _on_disruption(self, payload: dict[str, Any]) -> None:
        for change in payload["changes"]:
            self.apply_change(
                dict(change),
                name=payload.get("name"),
                description=payload.get("description"),
                planned=True,
            )

    def apply_change(
        self,
        change: dict[str, Any],
        *,
        name: str | None = None,
        description: str | None = None,
        planned: bool = False,
    ) -> None:
        """Apply one scripted change through the same door as everything else. The log says
        what it is called and whether it was planned — scripted ahead — or not (H37)."""
        kind = change.get("change")
        said: dict[str, Any] = {**change, "planned": planned}
        if name:
            said["name"] = name
        if description:
            said["description"] = description
        self.kernel.recorder.record(
            EntryKind.DISRUPTION, said, visibility=Visibility.INTERNAL, actor="disruption"
        )
        if kind == "scale_source":
            source, factor = str(change["source"]), float(change["factor"])
            marker = self.truth.get(DemandFactor, source)
            if marker is None:
                self._create(DemandFactor(source, factor=factor), "disruption")
            else:
                self._set(marker, "disruption", factor=factor)
        elif kind == "set_state":
            for place in self.truth.query(Place, unit=str(change["unit"])):
                if place.place_kind == change.get("place") and place.status == "free":
                    self._set(place, "disruption", state=str(change["state"]))
            for item in self.truth.query(Equipment, unit=str(change["unit"])):
                if item.equipment_kind == change.get("equipment") and item.status == "free":
                    self._set(item, "disruption", state=str(change["state"]))
            self._dispatch(str(change["unit"]))
        elif kind == "staff_absent":
            unit, role, count = (
                str(change["unit"]),
                str(change["role"]),
                int(change.get("count", 1)),
            )
            reason = change.get("reason")
            if reason is not None and str(reason) not in self.hospital.absence_reasons:
                raise WorldError(f"absence reason '{reason}' is not one the hospital lists")
            rostered = change.get("rostered_at")
            if rostered is not None:
                # Those rostered on at that moment (C1): a call before a shift takes someone
                # due on it, whatever they are doing now, and they never arrive.
                taken = sorted(
                    (
                        p
                        for p in self.truth.query(Person, unit=unit)
                        if role in p.roles
                        and p.status != "absent"
                        and self._in_shift(p.shift, float(rostered))
                    ),
                    key=lambda p: p.id,
                )[:count]
            else:
                present = [
                    p
                    for p in self.truth.query(Person, unit=unit, status="free")
                    if role in p.roles and p.owner is None
                ]
                # Those working now first: going home sick takes someone from the shift (H41).
                taken = sorted(present, key=lambda p: (not p.on_shift, p.id))[:count]
            for person in taken:
                self._set(
                    person,
                    "disruption",
                    status="absent",
                    absence=str(reason) if reason is not None else None,
                    absent_since=self.clock.now,
                )
            self._restaff(unit)
        elif kind == "staff_return":
            unit, role = str(change["unit"]), str(change["role"])
            for person in self.truth.query(Person, unit=unit, status="absent"):
                if role in person.roles:
                    self._set(person, "disruption", status="free", absence=None, absent_since=None)
            self._restaff(unit)
            self._dispatch(unit)
        elif kind == "move_staff":
            source, target, role = str(change["from"]), str(change["to"]), str(change["role"])
            count = int(change.get("count", 1))
            hours = change.get("hours")
            until = self.clock.now + float(hours) * HOUR if hours is not None else None
            rostered = change.get("rostered_at")
            moved = 0
            for person in sorted(self.truth.query(Person, unit=source), key=lambda p: p.id):
                if moved >= count:
                    break
                if rostered is not None and not self._in_shift(person.shift, float(rostered)):
                    continue  # moved for a shift (C1): only those rostered on it
                if person.status == "absent" or person.absence is not None:
                    continue  # the absent are never moved, and so never brought back (R1-15)
                if role in person.roles and person.owner is None:
                    accepted, _ = self.move_staff(
                        person.id,
                        target,
                        actor="disruption",
                        until=until,
                        planned=rostered is not None,
                    )
                    moved += accepted
        elif kind in ("device_fault", "device_maintenance"):
            # A device forced out of service by a script (H35): the one named, or the first of a
            # kind in a unit that is not already out.
            why = "faulty" if kind == "device_fault" else "maintenance"
            named = change.get("equipment")
            items = (
                [self.truth.require(Equipment, str(named))]
                if named
                else sorted(
                    (
                        e
                        for e in self.truth.query(Equipment, unit=str(change["unit"]))
                        if e.equipment_kind == change.get("kind")
                        and e.status not in ("faulty", "maintenance")
                    ),
                    key=lambda e: e.id,
                )[:1]
            )
            hours = change.get("hours")
            for item in items:
                self._falls_due(item, why, float(hours) * HOUR if hours is not None else None)
        elif kind == "close_unit":
            # Closed to new patients (H44): an outbreak, a shortage. Those there stay.
            unit = str(change["unit"])
            hours = change.get("hours")
            until = self.clock.now + float(hours) * HOUR if hours is not None else None
            closure = self.truth.get(Closure, f"closure/{unit}")
            if closure is None:
                self._create(Closure(f"closure/{unit}", unit=unit, until=until), "disruption")
            else:
                self._set(closure, "disruption", until=until)
            if until is not None:
                self.clock.schedule_event(
                    until - self.clock.now, E_REOPEN, {"unit": unit, "until": until}
                )
            self.placing.passes(unit)
            self._restaff(unit)
        elif kind == "open_unit":
            self._on_reopen({"unit": str(change["unit"]), "force": True})
        elif kind == "remove_equipment":
            for item in sorted(
                self.truth.query(Equipment, unit=str(change["unit"])), key=lambda e: e.id
            ):
                if item.equipment_kind == change["equipment"] and item.status == "free":
                    self.truth.submit(remove("equipment", item.id, actor="disruption"))
                    break
        else:
            raise WorldError(f"unknown disruption change '{kind}'")


def _subject_of(case_or_step: str) -> str | None:
    """The subject of a case id (``case/<subject>/<n>``), or of a step id (one part longer)."""
    if not case_or_step.startswith("case/"):
        return None
    body = case_or_step[5:]
    head, _, tail = body.rpartition("/")
    if not tail.isdigit():  # a step id: drop the step's name, then the number
        head, _, tail = head.rpartition("/")
    return head or None
