# SPDX-License-Identifier: Apache-2.0
"""What the world is made of: the entities held in the truth store.

Each is immutable plain data. None names a kind of unit or service; ``unit`` is the id of a unit
of whatever hospital was loaded, and ``place_kind``, roles and services are whatever the content
calls them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar

from wardsim_kernel.truth import quiet

from wardsim_kernel import Entity, TruthStore

# Step states (ARCHITECTURE §6.1).
WAITING, READY, QUEUED, IN_PROGRESS, DONE, CANCELLED = (
    "waiting",
    "ready",
    "queued",
    "in_progress",
    "done",
    "cancelled",
)


@dataclass(frozen=True)
class Place(Entity):
    """Somewhere work happens or a patient stays: one unit of capacity."""

    kind: ClassVar[str] = "place"
    unit: str = ""
    place_kind: str = ""
    #: A state content gives it, such as clean or dirty; empty if its kind has none.
    state: str = ""
    #: ``free`` or ``held``.
    status: str = "free"
    #: The case holding it, if any.
    owner: str | None = None
    #: False while it is free and nobody of a role its unit's caseload needs has room for one
    #: more patient (H31): there, clean, and unusable for want of staff.
    staffed: bool = True
    #: When the need it is held for ended, while it is still held (part 2.5, M8).
    need_ended: float | None = quiet()


@dataclass(frozen=True)
class Equipment(Entity):
    """A device: a thing with a history (H34). ``unit`` is the unit that owns it, always."""

    kind: ClassVar[str] = "equipment"
    unit: str = ""
    equipment_kind: str = ""
    state: str = ""
    #: ``free``, ``held``, ``fetching`` (on its way to a borrower) or ``returning`` (H34);
    #: ``cleaning``, ``faulty`` or ``maintenance`` (H35). The last two are out of service.
    status: str = "free"
    owner: str | None = None
    #: Where it is: a place, or a unit (its store). A fixed one never moves (H34).
    location: str | None = None
    #: The unit that has borrowed it, while lent; ``None`` at home (H34).
    lent_to: str | None = None
    #: How many faults it has had: names the draw of the next (H35).
    faults: int = 0
    #: A fault or a maintenance that fell due while it was in use or already out of service,
    #: taken when it is let go or back; with the length a script gave, if one did (E3, E15).
    due: str | None = None
    due_seconds: float | None = None
    #: The other of the two, if both fell due: taken after the first.
    then_due: str | None = None
    then_seconds: float | None = None
    #: When its next planned maintenance begins, known ahead (H35).
    maintenance_due: float | None = None
    #: When the need it is held for ended, while still held (M8); and where the record last
    #: says it is, when that is not where it is (``None``: the record is right).
    need_ended: float | None = quiet()
    recorded_at: str | None = quiet()


@dataclass(frozen=True)
class Person(Entity):
    """A member of staff: an individual, whatever their role."""

    kind: ClassVar[str] = "person"
    unit: str = ""
    roles: tuple[str, ...] = ()
    shift: str = ""
    on_shift: bool = False
    #: ``free``, ``busy``, ``absent``, ``travelling`` between units (H32), ``on_break`` or in a
    #: ``handover`` (H33).
    status: str = "free"
    #: The case that holds this person across steps, if any.
    owner: str | None = None
    #: The step they are working on now.
    step: str | None = None
    #: A per-person adjustment to speed and responsiveness, drawn once. An assumption.
    variation: float = 1.0
    #: Facts they hold that are not in the record: subject -> fact -> value.
    knowledge: dict[str, dict[str, str]] = field(default_factory=dict)
    #: Messages waiting for them.
    inbox: tuple[str, ...] = ()
    #: Qualification codes they hold beyond their roles (H31). The engine holds the codes
    #: because a step may need them; what each means is in the record.
    qualifications: tuple[str, ...] = ()
    #: The cases they are responsible for (H31): not the same as busy, which is one step.
    responsible: tuple[str, ...] = ()
    #: The unit they belong to (H32). ``unit`` is where they work now, which a move changes.
    home_unit: str = ""
    #: Other units they may be moved to work in (H32).
    may_work_in: tuple[str, ...] = ()
    #: Why they are absent, a code from content, while ``status`` is ``absent`` (H32); and since
    #: when.
    absence: str | None = None
    absent_since: float | None = None
    #: When they last came on or went off shift (H33).
    shift_edge: float | None = None
    #: Busy past the end of their shift (H33).
    staying_late: bool = False
    #: A break that fell due while they were busy, taken as soon as they are free (H33).
    break_due: float | None = None
    #: Lent to another unit for a time that is up: they go home as soon as they are free (E4).
    going_home: bool = False
    #: For a member of a team (part 2.5, M3): the unit they are in now. ``unit`` stays the
    #: team's; ``None`` means they are at the team's own base.
    at: str | None = quiet()
    #: What this person knows of facts about patients, as ``subject|fact`` (part 2.5, M5); what
    #: they are reading now; and what was sent to them while they were away.
    knows: tuple[str, ...] = quiet(factory=tuple)
    reading: tuple[str, ...] = quiet(factory=tuple)
    pending: tuple[str, ...] = quiet(factory=tuple)
    #: When they were last told things, in the recent window, and the reading they owe their
    #: next step (part 2.5, M11).
    load_times: tuple[float, ...] = quiet(factory=tuple)
    owed: float = quiet(0.0)


@dataclass(frozen=True)
class Patient(Entity):
    """A patient, with a clinical course drawn once at arrival and stored in full."""

    kind: ClassVar[str] = "patient"
    source: str = ""
    ordinal: int = 0
    journey: str = ""
    acuity: str = ""
    needs: dict[str, str] = field(default_factory=dict)
    #: Durations drawn for this patient, in seconds: the medically necessary times.
    durations: dict[str, float] = field(default_factory=dict)
    #: Needs that are a chance per hour of giving up a wait, by hours waited: need -> curve.
    hazards: dict[str, tuple[float, ...]] = field(default_factory=dict)
    #: Services of the journey still to come, in order.
    remaining: tuple[str, ...] = ()
    #: ``in_care`` or ``departed``.
    status: str = "in_care"
    unit: str | None = None
    arrived: float = 0.0
    departed: float | None = None
    #: Needs a step has found out (H27): only these may order a queue, of the needs some step
    #: finds. Needs no step finds are known from arrival and are not listed here.
    found: tuple[str, ...] = ()
    #: When they first reached each named point that some wait is counted from (H27).
    reached: dict[str, float] = field(default_factory=dict)
    #: A place held for them in another unit, until they get there (H41).
    reserved: str | None = None
    #: Since when it is held, where content lets that end (part 6, stage C); and the search it was
    #: found by, to begin another.
    reserved_since: float | None = quiet()
    reserved_by: str | None = quiet()
    #: The booking they came for (H43): their first service starts at its time, not on arrival.
    booking: str | None = None
    #: While moving between units (H36): from where, to where, who is taking them, since when.
    #: ``unit`` is ``None`` meanwhile: they are in neither.
    transit_from: str | None = None
    transit_to: str | None = None
    transit_by: str | None = None
    transit_since: float | None = None
    #: The team responsible for them, apart from where they lie (part 2.5, M3), since when, when
    #: it took them up, and which of its people holds them on their list.
    team: str | None = quiet()
    team_since: float | None = quiet()
    taken_up: float | None = quiet()
    team_member: str | None = quiet()
    #: The member who first took them on: their regular (part 2.5, M10).
    regular: str | None = quiet()
    #: The unit outside their own service they were placed in, if they were (M3).
    outside: str | None = quiet()
    #: Earlier holders of the patient on their team's lists, latest first (M5).
    team_before: tuple[str, ...] = quiet(factory=tuple)
    #: Facts about the patient (M5): fact -> ``{"true": when, "recorded": when}``.
    facts: dict[str, dict[str, float]] = quiet(factory=dict)
    #: Things of theirs in a unit's keeping, and where each is (M8).
    things: dict[str, str] = quiet(factory=dict)
    #: The course of their condition, in the truth only (part 2.5, M9).
    course: dict[str, float] = quiet(factory=dict)
    #: Their hidden state (part 5): episodes, exposures, what is pending. In the truth only;
    #: worked out at a moment when someone looks (``wardsim_world.state``).
    clinical: dict[str, Any] = quiet(factory=dict)
    #: For someone who came back after a stay (part 6): the patient they were (``was``), the
    #: first (``root``), how many times, and when they first arrived.
    returned: dict[str, Any] = quiet(factory=dict)


@dataclass(frozen=True)
class Case(Entity):
    """One chain running for one patient, one piece of equipment, or one place."""

    kind: ClassVar[str] = "case"
    unit: str = ""
    chain: str = ""
    subject_kind: str = "patient"
    subject: str = ""
    #: ``active`` or ``done``.
    status: str = "active"
    #: The service this case answers, if it was started by a request or an arrival.
    service: str | None = None
    #: The request that started it, if any.
    request: str | None = None
    #: The alternative path it ended on, if it did not run to the end.
    path: str | None = None
    #: What it holds across steps: ids of places, equipment and people.
    held: tuple[str, ...] = ()
    booking: str | None = None
    started: float = 0.0
    finished: float | None = None
    #: What has been signed off for it, by whom (H39): what -> person.
    signed_off: dict[str, str] = field(default_factory=dict)
    #: The seat in a waiting area the case holds while it waits for a step (H36).
    seat: str | None = None
    #: role -> the person responsible for this case in that role, while it holds a place
    #: under a caseload (H31).
    carers: dict[str, str] = field(default_factory=dict)
    #: When the case first reached each named point some wait is counted from (H27), for a
    #: subject that is not a patient. A patient's are kept on the patient, across cases.
    reached: dict[str, float] = field(default_factory=dict)
    #: Someone rang about it (part 6), and when: it goes ahead of the rest.
    hastened: float | None = quiet()


@dataclass(frozen=True)
class StepState(Entity):
    """One step of one case, moving through waiting, ready, queued, in progress, done."""

    kind: ClassVar[str] = "step"
    unit: str = ""
    case: str = ""
    name: str = ""
    status: str = WAITING
    #: The first person working on it, for the owner index.
    owner: str | None = None
    ready_since: float | None = None
    started: float | None = None
    finished: float | None = None
    workers: tuple[str, ...] = ()
    place: str | None = None
    equipment: tuple[str, ...] = ()
    #: Work left, in seconds, when a step has been interrupted part-way.
    remaining: float | None = None
    #: Scheduled events that belong to this step, so they can be cancelled.
    finish_event: int | None = None
    deadline_event: int | None = None
    #: A member of a team on their way to do this step (part 2.5, M3).
    coming: str | None = quiet()
    #: Who has put this step off, until when; and who has declined it (part 2.5, M4).
    put_off: dict[str, float] = quiet(factory=dict)
    declined_by: tuple[str, ...] = quiet(factory=tuple)
    #: Who was doing the step when it was interrupted (M5): what they knew may pass on.
    last_workers: tuple[str, ...] = quiet(factory=tuple)
    #: Started outside its window, or to be done by its first role alone (part 2.5, M7).
    out_of_step: bool = quiet(False)
    alone: bool = quiet(False)
    #: Someone came to see: it need not wait for its hours (part 6).
    opened: bool = quiet(False)


@dataclass(frozen=True)
class Request(Entity):
    """A service asked of somewhere else in the hospital."""

    kind: ClassVar[str] = "request"
    service: str = ""
    #: ``request`` or ``placement``.
    mode: str = "request"
    subject_kind: str = "patient"
    subject: str = ""
    from_unit: str | None = None
    #: ``open``, ``answered``, ``awaiting_escort`` (H36) or ``done``.
    status: str = "open"
    #: The chain the answering unit runs for it (H36).
    chain: str | None = None
    #: The unit answering it, or ``stand-in``.
    answered_by: str | None = None
    #: False behind a stand-in: agents cannot act on a drawn delay.
    addressable: bool = True
    case: str | None = None
    #: The place the asking step was using, for work done to a place.
    place: str | None = None
    #: What in the record asked for it, if an agent did: a reference such as ``Task/abc``.
    origin: str | None = None
    #: Where the work asked for is to happen, if the asker said (H32): a unit or a place.
    location: str | None = None
    #: ``accepted`` or ``refused`` with a reason, for work that can be turned down (H32).
    outcome: str | None = None
    opened: float = 0.0
    closed: float | None = None
    #: What its answer becomes when it comes back (part 2.5, M6), as content wrote it.
    result: dict[str, str] = quiet(factory=dict)
    #: What is written when it is over (part 6): ``template``, ``unit`` and ``case``.
    closes: dict[str, str] = quiet(factory=dict)
    #: For an outside party (M6): how many times it has answered "not yet".
    tries: int = quiet(0)
    #: What was asked for beyond the service (part 6, stage C): ``until``, a moment.
    until: float | None = quiet()
    #: The case of a move this is part of the work of (part 6, stage C).
    part_of: str | None = quiet()
    #: For what is asked about a named place (0.13.1): who lay in it, or had it kept for them, as it
    #: was asked; ``""`` for nobody.
    lying: str | None = quiet()
    #: On an open search for a place: the ``unit`` or ``place`` to look at, ``until`` when, and
    #: the request ``by`` which that was said.
    terms: dict[str, Any] = quiet(factory=dict)


@dataclass(frozen=True)
class Booking(Entity):
    """Reserved time on a place, and on named people."""

    kind: ClassVar[str] = "booking"
    unit: str = ""
    place: str = ""
    #: role -> the person reserved in it.
    people: dict[str, str] = field(default_factory=dict)
    start: float = 0.0
    duration: float = 0.0
    subject: str = ""
    service: str = ""
    #: The role's holder who owns the slot, and when it is released to others.
    slot_owner: str | None = None
    released_at: float | None = None
    #: ``booked``, ``started``, ``released``, ``not_attended`` (they never came), ``awaited``
    #: (due, and not here yet) or ``cancelled`` (on the day, H43). Plain words: the log
    #: judges nothing.
    status: str = "booked"
    case: str | None = None
    #: Drawn when booked (H43): they will not come; or the case will be cancelled on the day.
    no_show: bool = False
    cancelled: bool = False
    #: Made for a patient still to come, by a booking source (H43): the case waits for them.
    awaits_arrival: bool = False


@dataclass(frozen=True)
class Message(Entity):
    """A message to a member of staff, waiting in their inbox or answered."""

    kind: ClassVar[str] = "message"
    #: The person it is for.
    owner: str | None = None
    sender: str = ""
    #: A declared purpose from the conversation catalogue, or empty.
    purpose: str = ""
    text: str = ""
    about: dict[str, str] = field(default_factory=dict)
    #: What in the record carried it: a reference such as ``Communication/abc``.
    origin: str | None = None
    #: ``waiting`` or ``answered``.
    status: str = "waiting"
    sent: float = 0.0
    answered: float | None = None
    #: When the person will get to it; ``None`` while they are off shift.
    due: float | None = None
    #: What they said back.
    reply: str = ""
    understood: bool | None = None
    facts: dict[str, str] = field(default_factory=dict)
    can_answer: tuple[str, ...] = ()


@dataclass(frozen=True)
class DemandFactor(Entity):
    """A factor a disruption has put on a demand source. The id is the source's."""

    kind: ClassVar[str] = "demand_factor"
    factor: float = 1.0


@dataclass(frozen=True)
class Closure(Entity):
    """A unit closed to new patients by a disruption (H44): those there stay until they leave;
    nobody new takes a place. The id is ``closure/<unit>``."""

    kind: ClassVar[str] = "closure"
    unit: str = ""
    #: When it opens again, if the script said.
    until: float | None = None


@dataclass(frozen=True)
class Staffing(Entity):
    """How one role of one unit stands against its caseload (H31). The id is
    ``staffing/<unit>/<role>``. Counts only: nothing here says whether they are acceptable."""

    kind: ClassVar[str] = "staffing"
    unit: str = ""
    role: str = ""
    limit: int = 0
    #: People of the role able to take responsibility now.
    people: int = 0
    #: Patients holding a place that needs someone of the role.
    patients: int = 0
    #: Patients past everyone's limit: the sum of how far each person is over it.
    over: int = 0
    #: Patients with nobody of the role responsible for them.
    uncovered: int = 0
    #: Free places nobody has room for.
    not_staffed: int = 0
    #: An open request for cover, if one has been asked for.
    cover_request: str | None = None


@dataclass(frozen=True)
class Tally(Entity):
    """How many of each numbered thing a subject has had, past those still in memory (H27).

    Finished cases, and the requests and bookings of a subject, are retired from the truth
    store once they are in the log. Their ids carry a number per subject; a subject that
    outlives what was retired — a place cleaned again and again — keeps here the highest number
    used, so a new case never takes an old one's id. The id is ``tally/<subject>``.
    """

    kind: ClassVar[str] = "tally"
    subject: str = ""
    #: entity kind -> the highest number retired.
    high: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Intention(Entity):
    """Something meant to happen later (part 2.5, M6). The id is ``intention/<subject>/<n>``.

    ``becomes`` is ``task`` (worked by ``request``), ``message`` (sent to ``addressed``) or
    ``line`` (in the record only). It has no due time; it is ``open`` until someone who knows of it
    acts, and may stay open after its subject has left."""

    kind: ClassVar[str] = "intention"
    subject: str = ""
    what: str = ""
    becomes: str = "line"
    role: str | None = None
    unit: str | None = None
    status: str = "open"
    owner: str | None = None
    addressed: str | None = None
    request: str | None = None
    opened: float = 0.0
    closed: float | None = None
    closed_by: str | None = None
    how: str | None = None
    closes_as: str | None = None


@dataclass(frozen=True)
class Document(Entity):
    """A document about a subject (part 2.5, M6): ``started``, ``complete``, ``sent``,
    ``received`` or ``lost``. The id is ``document/<subject>/<name>``."""

    kind: ClassVar[str] = "document"
    subject: str = ""
    name: str = ""
    status: str = "started"
    author: str | None = None
    changed: float = 0.0


@dataclass(frozen=True)
class Result(Entity):
    """A set of tests of one patient (part 6, stage D). The id is ``result/<subject>/<n>``.

    ``status``: ``meant`` (to be asked for later), ``asked``, ``taken``, ``back``,
    ``unremarkable`` (back, with nothing flagged), ``seen``, ``acted`` (what was ordered on it is
    given), ``lost`` (meant, and forgotten) or ``lapsed``."""

    kind: ClassVar[str] = "result"
    subject: str = ""
    unit: str = ""
    number: int = 0
    occasion: str = ""
    #: Which of its occasion: a day, or a count. Its luck is named by it.
    which: int = 0
    status: str = "asked"
    #: Who responsible for the patient has it in mind: waiting for it, meaning to ask for it, or
    #: with it on their list.
    holder: str | None = None
    #: Who was told of it by telephone.
    carer: str | None = None
    #: How many times whoever is responsible has been told.
    told: int = 0
    #: The request now open about it.
    work: str | None = None
    asked: float = 0.0
    taken: float | None = None
    back: float | None = None
    seen: float | None = None
    acted: float | None = None
    values: dict[str, Any] = field(default_factory=dict)
    flags: dict[str, str] = field(default_factory=dict)
    critical: bool = False
    #: Whether the record says it waits to be seen.
    listed: bool = False
    #: What was going wrong that a flagged reading shows, as it was when taken.
    shows: tuple[str, ...] = ()


ALL = (
    Place,
    Equipment,
    Person,
    Patient,
    Case,
    StepState,
    Request,
    Booking,
    Message,
    DemandFactor,
    Closure,
    Staffing,
    Tally,
    Intention,
    Document,
    Result,
)


def register_all(store: TruthStore) -> None:
    """Make every world entity type known to a truth store."""
    for entity in ALL:
        store.register(entity)
