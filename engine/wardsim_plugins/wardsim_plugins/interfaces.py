# SPDX-License-Identifier: Apache-2.0
"""The behaviour plug-in interfaces (ARCHITECTURE §8): the ten of part 1, and those part 2 adds.

Each is a small protocol answering one question. The interfaces and the data they pass depend
only on the kernel and on plain data, so the world can call a plug-in it is handed at start-up
without importing any implementation, and without an import cycle (DECISIONS §18.39).

None of this names a kind of unit or service.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from wardsim_kernel import Randomness

# --------------------------------------------------------------------------- plain data


@dataclass(frozen=True)
class RateCurve:
    """How often work turns up from one demand source.

    ``per_day`` is the absolute level; ``by_hour`` (24 shares) and ``by_weekday`` (7 shares,
    Monday first) shape it. Shares need not sum to one: they are normalised.
    """

    source: str
    per_day: float
    by_hour: tuple[float, ...] = (1.0,) * 24
    by_weekday: tuple[float, ...] = (1.0,) * 7
    #: The weekday of simulated second zero, Monday = 0. Set from the run's start date.
    start_weekday: int = 0
    #: Seconds after midnight at simulated second zero.
    start_second_of_day: float = 0.0
    #: Twelve factors, January first, against the year's monthly mean (H39); and the calendar
    #: day of simulated second zero as a proleptic Gregorian ordinal (0: no calendar given).
    by_month: tuple[float, ...] = (1.0,) * 12
    start_ordinal: int = 0


@dataclass(frozen=True)
class Arrival:
    """The next thing to turn up from a source: when, and its ordinal within that source."""

    source: str
    ordinal: int
    at: float


@dataclass(frozen=True)
class JourneyOption:
    """One journey a patient might be on, with its share and the needs it can branch on."""

    journey: str
    share: float
    #: For each acuity level, its share among patients on this journey.
    acuity_shares: dict[str, float] = field(default_factory=dict)
    #: For each need the journey draws, the share of each value: need -> value -> share.
    need_shares: dict[str, dict[str, float]] = field(default_factory=dict)


@dataclass(frozen=True)
class Course:
    """What a patient needs, drawn once at arrival, in the shared needs vocabulary."""

    journey: str
    acuity: str
    needs: dict[str, str] = field(default_factory=dict)


#: The declared purposes a message to a person may carry. The list is fixed; what each person
#: can answer under each is content.
PURPOSES = ("ask_availability", "ask_fact", "ask_check", "ask_sign_off")


@dataclass(frozen=True)
class Ask:
    """Something a person can be asked: one entry of the conversation catalogue, from content."""

    purpose: str
    #: For a fact or a check: the kind of thing asked about, and which of its fields.
    subject_kind: str = ""
    fact: str = ""
    #: For a sign-off: what is signed for.
    signs_for: str = ""
    #: Fixed phrasings that mean this, such as ``is {subject} clean``.
    patterns: tuple[str, ...] = ()


@dataclass(frozen=True)
class PersonView:
    """What a plug-in may know about a member of staff."""

    id: str
    roles: tuple[str, ...]
    on_shift: bool = True
    #: ``free``, ``busy`` or ``interrupted``.
    attention: str = "free"
    #: A small per-person adjustment to speed and responsiveness, drawn once.
    variation: float = 1.0
    #: Facts this person holds first-hand: subject -> fact -> value. Not necessarily the record's.
    knowledge: dict[str, dict[str, str]] = field(default_factory=dict)
    #: What this person can be asked, from the unit they work in.
    asks: tuple[Ask, ...] = ()


@dataclass(frozen=True)
class ReadyStep:
    """A step that is ready for someone to take on."""

    id: str
    role: str
    ready_since: float
    #: Higher goes first under an urgency rule; taken from a patient need or a booking.
    urgency: float = 0.0
    booked_start: float | None = None
    #: The ordering rule named by the unit the step belongs to.
    ordering: str = "first_come"
    #: For a step that needs a place in a particular state: whether **the record** shows one
    #: free in that state. ``None`` if the step needs no such place, or nothing keeps a record.
    #: The record may be behind the truth.
    record_ready: bool | None = None
    #: Whose patient the work is for, to the person choosing (part 2.5, M4): ``own`` (theirs, or
    #: their unit's or team's own), ``other`` (another's: placed outside this unit's service, or
    #: another team's), ``cover`` (their team's, held for someone else: M10), or ``""``.
    relation: str = ""
    #: Where the work came from: the unit that asked for it, ``booking`` or ``arrival``.
    source: str = ""
    #: Whether anyone waits on it: a step elsewhere waiting for this service, or a step waiting for
    #: the place this work is on. Worked out only for a rule that asks (``waited_on_first``).
    waited_on: bool | None = None
    #: Whether it can wait for the patient's regular team (part 2.5, M10).
    can_wait: bool = False
    #: Someone asked that it go ahead of the rest (part 6, stage C).
    asked_first: bool = False
    #: The service it answers, and how pressing whoever asked, or what is known of the patient,
    #: makes it (part 6, stage D): a word of content's, or empty.
    service: str = ""
    pressing: str = ""
    #: Where the ``work_order`` plug-in puts it: lower goes first, whatever the unit's rule.
    rank: float = 0.0


@dataclass(frozen=True)
class MessageView:
    """A message to a simulated person."""

    id: str
    sender: str
    #: A declared purpose from the conversation catalogue, or empty.
    purpose: str = ""
    text: str = ""
    about: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Reply:
    """What a person says back."""

    understood: bool
    text: str
    #: When not understood: what this person can answer.
    can_answer: tuple[str, ...] = ()
    facts: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class TruthChange:
    """A change to the truth, as the documentation plug-in sees it."""

    entity_kind: str
    entity_id: str
    change: str
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    actor: str = ""
    #: The documentation template named by content for this change, if any.
    template: str = ""
    #: When it changed, in simulated seconds (H38): for a unit that writes at its rounds.
    at: float = 0.0


@dataclass(frozen=True)
class RecordWrite:
    """Something to be written to the record, and when."""

    template: str
    subject: str
    content: dict[str, Any]
    #: Simulated seconds after the truth changed that this is written. Zero is "at once".
    delay: float = 0.0
    author: str = ""
    #: How faithful it is (H38): ``faithful``; ``late``; ``wrong`` (a plausible other value);
    #: ``gap`` (never written: nothing lands); ``local-practice`` (written as the unit's habit
    #: has it — at its rounds).
    kind: str = "faithful"


@dataclass(frozen=True)
class WaitContext:
    """A wait and its context, for the consequence model."""

    subject: str
    step: str
    waited: float
    #: The alternative path the content names for when the wait is too long, if any.
    alternative: str = ""
    #: Hourly chance of taking the alternative at this point, from the parameter set.
    hazard_per_hour: float = 0.0
    needs: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Consequence:
    """What a wait leads to: a path taken instead."""

    subject: str
    step: str
    path: str
    #: **Level B, unused by the default.** A change to the patient's needs that the delay
    #: caused. The operational default never sets it: it makes no clinical claim.
    course: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Reading:
    """One observation of a patient, for charting."""

    subject: str
    code: str
    at: float
    value: float


@dataclass(frozen=True)
class CallerView:
    id: str
    role: str


@dataclass(frozen=True)
class RequestView:
    """What a caller is asking to do."""

    #: ``read``, ``write`` or ``control``.
    kind: str
    target: str = ""


# --------------------------------------------------------------------------- the ten


@runtime_checkable
class Arrivals(Protocol):
    """Who turns up, and when?"""

    def next_arrival(
        self, curve: RateCurve, after: float, ordinal: int, rng: Randomness
    ) -> Arrival | None: ...


@runtime_checkable
class ClinicalCourse(Protocol):
    """What does this patient need?"""

    def draw(self, patient: str, options: list[JourneyOption], rng: Randomness) -> Course: ...


@runtime_checkable
class RecordReader(Protocol):
    """The record as a member of staff can read it — which may not be what is true."""

    def get(self, resource_type: str, resource_id: str) -> dict[str, Any] | None: ...


@runtime_checkable
class ParameterReader(Protocol):
    """The run's parameters, as a plug-in may read them. Numbers live in data, not in a plug-in."""

    def has(self, name: str) -> bool: ...

    def fixed(self, name: str, key: str | None = None) -> float: ...

    def fixed_seconds(self, name: str, key: str | None = None) -> float: ...

    def duration(self, name: str, *draw: Any, key: str | None = None) -> float: ...


@runtime_checkable
class StaffRules(Protocol):
    """What does this person do next?

    ``record`` is the record as it stands, for rules that consult it. A rule acts on the record
    and on what the person knows first-hand, never on the truth.

    An implementation may also offer, and the world uses them if they are there:

    * ``configure(parameters)`` — read what it needs from the run's parameters (any plug-in may);
    * ``next_look(person, ready, now) -> float | None`` — when this person will next look for
      work, if they took nothing now: the world comes back then;
    * ``time_taken(person, step_id, seconds, interruptible, rng) -> float`` — how long a step of
      ``seconds`` really takes this person.
    """

    def choose(
        self,
        person: PersonView,
        ready: list[ReadyStep],
        now: float,
        record: RecordReader | None = None,
    ) -> str | None: ...


@runtime_checkable
class Response(Protocol):
    """How long until they answer?

    An implementation may also offer ``interrupts(person, message) -> bool`` (H39): whether this
    message stops the step the person is working on. Without it, no message does.
    """

    def delay(self, person: PersonView, message: MessageView, rng: Randomness) -> float: ...


@runtime_checkable
class Conversation(Protocol):
    """What do they say?"""

    def reply(self, person: PersonView, message: MessageView) -> Reply: ...


@dataclass(frozen=True)
class NameLists:
    """Names content offers, to be drawn and combined (H29). Every full name drawn is invented:
    a given name and a family name put together at random, never a list of real people."""

    #: Administrative sex (a FHIR ``AdministrativeGender`` code) -> given names for it.
    given: dict[str, tuple[str, ...]] = field(default_factory=dict)
    family: tuple[str, ...] = ()


@dataclass(frozen=True)
class IdentityRequest:
    """What the identity plug-in is given to say who a patient is (H29).

    Nothing here is the truth's: the subject's id, where they came from, the day they arrived,
    and what the population package says about names, ages and sexes.
    """

    subject: str
    #: Their demand source's position in the population's list, and their ordinal within it:
    #: together unique, so a record number made from them is unique by construction.
    source_index: int
    ordinal: int
    #: The calendar date they arrived, ``YYYY-MM-DD``. A birth date is drawn back from it.
    arrived_on: str
    names: NameLists
    #: Age band (``18-24``, ``85+``) -> share, and administrative sex -> share.
    age_shares: dict[str, float] = field(default_factory=dict)
    sex_shares: dict[str, float] = field(default_factory=dict)
    #: A Python format string for the record number, with ``{source}`` and ``{ordinal}``.
    record_number: str = "{source:02d}{ordinal:07d}"
    #: How many years an open-ended band such as ``85+`` spans, from the population (E11).
    open_band_years: float | None = None


@dataclass(frozen=True)
class PatientIdentity:
    """Who a patient is, as the record will say it (H29). Held nowhere in the truth."""

    family: str
    given: tuple[str, ...]
    birth_date: str
    #: A FHIR ``AdministrativeGender`` code.
    sex: str
    record_number: str


@dataclass(frozen=True)
class PersonName:
    """A member of staff's name, as the record will say it (H29)."""

    family: str
    given: tuple[str, ...]


@runtime_checkable
class Identity(Protocol):
    """Who is this? (H29)

    Asked when a patient's registration is written to the record, and when the hospital's staff
    are first written. The same subject and seed always give the same answer, whenever asked.
    """

    def patient(self, request: IdentityRequest, rng: Randomness) -> PatientIdentity: ...

    def person(self, person: str, names: NameLists, rng: Randomness) -> PersonName: ...


@dataclass(frozen=True)
class CaseloadView:
    """Who of one role in one unit is responsible for which patients, and who is not yet
    anyone's (H31). Cases are named by id, in the order they took a place."""

    unit: str
    role: str
    #: The most patients one person may be responsible for.
    limit: int
    #: Each person of the role able to take responsibility now -> the cases they hold.
    carers: dict[str, tuple[str, ...]]
    #: Cases holding a place that need someone of the role and have nobody.
    unassigned: tuple[str, ...] = ()


@dataclass(frozen=True)
class CaseloadAnswer:
    """Who is responsible for what now. Every case of the view appears exactly once: under a
    person, or as uncovered."""

    carers: dict[str, tuple[str, ...]]
    uncovered: tuple[str, ...] = ()
    #: How many more people of the role the unit is short, to ask for cover; 0 for none.
    ask_cover: int = 0


@runtime_checkable
class Shortfall(Protocol):
    """Who looks after the patients when there are fewer staff than they need? (H31)

    Asked whenever responsibility in a unit with a caseload may have to change: a patient takes
    a place, a person comes on shift, leaves, is absent or is moved away. Nothing it answers
    says whether being over a limit is acceptable; the truth only records by how much.
    """

    def assign(self, view: CaseloadView) -> CaseloadAnswer: ...


@dataclass(frozen=True)
class MoveView:
    """A move of a member of staff to another unit, as asked (H32)."""

    person: str
    roles: tuple[str, ...]
    from_unit: str
    to_unit: str
    #: May they work there at all: their home unit, or one they may be moved to.
    allowed: bool
    on_shift: bool
    #: ``free``, ``busy``, ``absent`` or ``travelling``.
    status: str
    #: How far over its caseload limit the unit they leave would be without them; 0 if none.
    leaves_over: int = 0


@dataclass(frozen=True)
class MoveAnswer:
    accepted: bool
    #: Why, in a word or two: ``accepted``, ``not-allowed``, ``busy``, ``off-shift``, …
    reason: str


@dataclass(frozen=True)
class CoverCandidate:
    person: str
    unit: str
    #: How many more patients their unit could take under its caseload without them leaving.
    spare: int


@runtime_checkable
class StaffMove(Protocol):
    """Is this member of staff moved, and who answers a call for cover? (H32)

    ``decide`` answers a request — from a script, a rule or an agent — to move someone. ``cover``
    picks, from those who may work in a unit short of a role, who goes; ``None`` for nobody.
    """

    def decide(self, move: MoveView) -> MoveAnswer: ...

    def cover(self, unit: str, role: str, candidates: list[CoverCandidate]) -> str | None: ...


@dataclass(frozen=True)
class LendCandidate:
    """A free device of the kind wanted, in another unit that may lend it (H34)."""

    item: str
    owner: str
    location: str


@runtime_checkable
class Lending(Protocol):
    """Where does a step's device come from when its own unit has none free? (H34)

    Given the unit asking, the kind, and the free devices of that kind other units may lend it,
    answer which to fetch, or ``None`` to wait for one of the unit's own.
    """

    def source(self, unit: str, kind: str, candidates: list[LendCandidate]) -> str | None: ...


@runtime_checkable
class Documentation(Protocol):
    """What is written down, when, and how accurately?"""

    def document(self, change: TruthChange, rng: Randomness) -> list[RecordWrite]: ...


@runtime_checkable
class Consequences(Protocol):
    """What does this delay lead to?"""

    def consequence(self, wait: WaitContext, rng: Randomness) -> Consequence | None: ...


@runtime_checkable
class Charting(Protocol):
    """How much detail goes in the record?"""

    def chart(self, readings: list[Reading]) -> list[Reading]: ...


@runtime_checkable
class ClockPacing(Protocol):
    """Jump, or run at a speed?"""

    def quiet_speed(self, requested: float | None) -> float | None: ...


@runtime_checkable
class Access(Protocol):
    """May this caller do this?"""

    def allowed(self, caller: CallerView | None, request: RequestView) -> bool: ...


@dataclass(frozen=True)
class PlacementOption:
    """A unit that offers the service a patient asked for but does not take patients like them,
    with a place free, ready and staffed (part 2.5, M3)."""

    unit: str
    #: How many such places it has free now.
    free: int


@dataclass(frozen=True)
class PlacementView:
    """A patient waiting for a place among the units of their own service, none of which has one
    (part 2.5, M3)."""

    subject: str
    service: str
    #: Seconds the patient has waited for a place so far.
    waited: float
    #: The units of the service that do take them.
    home: tuple[str, ...]
    #: Units of the service that do not take them, with a place free.
    outside: tuple[PlacementOption, ...] = ()
    #: Places of their own service's units that are empty and being got ready (part 6, stage C).
    coming: int = 0


@dataclass(frozen=True)
class PlacementAnswer:
    """A unit outside the patient's service to place them in, or none — then, if given, when to
    ask again (seconds from now). ``cause`` says why, in plain words, for the log."""

    unit: str | None = None
    ask_again_in: float | None = None
    cause: str = ""


@runtime_checkable
class Placement(Protocol):
    """May a patient be placed in a unit outside their own service? (part 2.5, M3)

    Asked only when no unit of the patient's own service has a place for them. The default never
    places anyone outside; the patient waits, as before part 2.5.
    """

    def place(self, view: PlacementView) -> PlacementAnswer: ...


@dataclass(frozen=True)
class PlaceOption:
    """A place someone could be given now: free, ready, and with someone there with room for them
    (part 6, stage C)."""

    place: str
    unit: str
    #: Places of the kind in use, and in all, in its unit.
    in_use: int
    size: int


@dataclass(frozen=True)
class PlaceChoiceView:
    """Someone to be given a place, and the places of their own service there are."""

    subject: str
    service: str
    kind: str
    options: tuple[PlaceOption, ...]


@runtime_checkable
class PlaceChoice(Protocol):
    """Which of the places that would do is someone given? (part 6, stage C)

    Asked only when there is at least one; the answer is one of them. The default is the first
    place of the unit with the fewest in use.
    """

    def choose(self, view: PlaceChoiceView) -> str: ...


@dataclass(frozen=True)
class DeferralAnswer:
    """Whether a person puts off work they have chosen, or declines it, and why (part 2.5, M4)."""

    put_off_for: float | None = None
    declined: bool = False
    reason: str = ""


@runtime_checkable
class Deferral(Protocol):
    """Does this person take on this work now, put it off, or decline it? (part 2.5, M4)

    Asked once for each person and piece of work, when they first choose it. The default takes
    everything on. Work declined goes to someone else or waits; work put off waits for that
    person, or anyone else, until the time given.
    """

    def decide(self, person: PersonView, step: ReadyStep, rng: Randomness) -> DeferralAnswer: ...


@runtime_checkable
class Knowing(Protocol):
    """When is a fact written down, when does a person read it, and what passes when work
    changes hands? (part 2.5, M5)

    * ``recorded_after(fact, subject, rng)`` — seconds after a fact became true that it is
      recorded, when no step records it; ``None`` if it never is.
    * ``read_after(person, fact, subject, rng)`` — seconds after it is recorded that a person who
      needs it reads it; ``None`` if they do not read it and learn only by being told.
    * ``passes(fact, subject, giver, taker, how, rng)`` — whether a fact one person knows passes
      to the next when work changes hands (``how``: ``handover``, ``cover``, ``mid_task``).
    * ``believed(actual, previous, subject, rng)`` — whom a sender believes holds a role for a
      patient: the one who does, or one who did (``previous``, most recent first).
    * ``acts(person, recipients, subject, rng)`` — whether a person sent something with
      ``recipients`` others acts on it (comes to know it). One recipient: the default acts.
    * ``misaddressed(person, status)`` — what happens to something sent to someone off duty or
      away (``status``): ``wait`` for them, ``forward`` to whoever holds the role now, or ``lost``.

    The default is the world before part 2.5: recorded and read at once, everything passes, the
    sender knows who is responsible, and everyone acts.
    """

    def recorded_after(self, fact: str, subject: str, rng: Randomness) -> float | None: ...

    def read_after(
        self, person: PersonView, fact: str, subject: str, rng: Randomness
    ) -> float | None: ...

    def passes(
        self, fact: str, subject: str, giver: str, taker: str, how: str, rng: Randomness
    ) -> bool: ...

    def believed(
        self, actual: str, previous: tuple[str, ...], subject: str, rng: Randomness
    ) -> str: ...

    def acts(self, person: PersonView, recipients: int, subject: str, rng: Randomness) -> bool: ...

    def misaddressed(self, person: PersonView, status: str) -> str: ...


@runtime_checkable
class Closing(Protocol):
    """Does someone who comes across an open intention act on it, and does a document sent
    arrive? (part 2.5, M6)

    ``closes(person, intention, becomes, how, rng)``: a person who reads a ``line`` or gets a
    ``message`` (``how``: ``read``, ``told``) closes it, or leaves it open. ``received(document,
    subject, rng)``: whether a document sent reaches whoever it is for. The default closes
    whatever is come across and delivers everything sent.
    """

    def closes(
        self, person: PersonView, intention: str, becomes: str, how: str, rng: Randomness
    ) -> bool: ...

    def received(self, document: str, subject: str, rng: Randomness) -> bool: ...


@dataclass(frozen=True)
class DueView:
    """A due that has gone unbegun for as long as it may (part 2.5, M8)."""

    due: str
    subject: str
    unit: str
    visibility: float
    waited: float
    #: Work waiting in the unit for the due's role, for each person of the role on shift.
    load: float
    #: The least visibility among the dues waiting in the unit for the same role.
    least_waiting: float
    #: Whether it fell due at night, by the unit's day hours (part 5), and the second it did.
    night: bool = False
    moment: int = 0


@runtime_checkable
class Upkeep(Protocol):
    """What is dropped, what the record says of where things are, and how a patient's things
    follow them (part 2.5, M8).

    * ``lapses(due)`` — whether a due not begun in time is dropped now.
    * ``location_recorded(device, rng)`` — whether a device's new place is written down.
    * ``follows(thing, subject, rng)`` — how a patient's thing follows them to another unit:
      ``now``, ``late`` or ``asked`` (only when a step asks for it).
    * ``missed(due, rng)`` — whether a due is not done at all as it falls due (part 5): not
      begun, nobody told; the next falls due as usual.

    The default drops nothing, misses nothing, records every move, and moves everything with
    the patient.
    """

    def lapses(self, due: DueView) -> bool: ...

    def missed(self, due: DueView, rng: Randomness) -> bool: ...

    def location_recorded(self, device: str, rng: Randomness) -> bool: ...

    def follows(self, thing: str, subject: str, rng: Randomness) -> str: ...


@dataclass(frozen=True)
class CallView:
    """A recorded level that calls for a response, or a worry (part 2.5, M9)."""

    subject: str
    unit: str
    level: float
    threshold: float
    night: bool
    #: ``number`` (the level reached the threshold), ``worry`` (it did not), or ``review`` (a
    #: lower rung reached, asking for the patient's own doctors; part 5).
    why: str = "number"


@runtime_checkable
class Calling(Protocol):
    """Is a response called for, how soon, and does a worry count? (part 2.5, M9)

    ``call(person, view, rng)`` answers seconds until the call is made, or ``None`` if it is not.
    ``person`` is whoever made the observation. The default calls at once on a number and never
    on a worry.
    """

    def call(self, person: PersonView | None, view: CallView, rng: Randomness) -> float | None: ...


@runtime_checkable
class Attention(Protocol):
    """What being told something costs (part 2.5, M11).

    * ``read_time(person, direct, rng)`` — seconds the receiver spends on one message, or on a
      direct contact (which takes the sender's time too).
    * ``slowing(person, load)`` — how much longer a step takes for someone with ``load`` messages
      and interruptions in the recent window: a factor, 1 for none.
    * ``acts(person, load, recipients, direct, about, rng)`` — whether they act on what they
      were told (``about`` names it, so each message has a draw of its own).
    * ``window()`` — how far back, in seconds, load is counted.

    The default costs nothing, slows nothing and acts on everything: the world before part 2.5.
    """

    def read_time(self, person: PersonView, direct: bool, rng: Randomness) -> float: ...

    def slowing(self, person: PersonView, load: int) -> float: ...

    def acts(
        self,
        person: PersonView,
        load: int,
        recipients: int,
        direct: bool,
        about: str,
        rng: Randomness,
    ) -> bool: ...

    def window(self) -> float: ...


@runtime_checkable
class WorkOrder(Protocol):
    """Which work goes ahead of the rest on someone's list, whatever rule orders the rest?
    (part 6, stage D)

    ``rank(step)`` — lower goes first; work of one rank is ordered as the unit's own rule says.
    The default gives all work one rank: the world before stage D.
    """

    def rank(self, step: ReadyStep) -> float: ...


@dataclass(frozen=True)
class ResultView:
    """A result, as the ``following_up`` plug-in sees it (part 6, stage D)."""

    id: str
    subject: str
    critical: bool = False
    flagged: bool = False
    #: Whether what it shows is something going wrong now: what a doctor who looks would find.
    trouble: bool = False
    #: How many times whoever is responsible has been told of it already.
    told: int = 0


@runtime_checkable
class FollowingUp(Protocol):
    """What people do about a result (part 6, stage D). Seconds, or yes or no; each draw is named
    for the result, so the same patient has the same luck in two runs.

    * ``telephoned_after(result, rng)`` — until those caring for the patient hear of a critical
      one; ``None``: never.
    * ``passed_on_after(result, rng)`` — until the one told tells whoever is responsible.
    * ``directly(result)`` — whether they are spoken to, rather than sent a message.
    * ``answered_after(result, rng)`` — until the one told gets to it.
    * ``heeds(person, result, direct, rng)`` — whether they then take it on.
    * ``again_after(result, rng)`` — until they are told once more, if they did not; ``None``: no
      more.
    * ``looked_at_after(result, rng)`` — until a result nobody telephoned is looked at, in the
      hours results are looked at; ``None``: not before the next day's look.
    * ``found(result, day, rng)`` — whether a day's look finds one still unseen.
    * ``acts(result, rng)`` — whether whoever sees it orders something.
    * ``answers_instead(subject, moment, rng)`` — whether someone asked to come to a patient they
      saw a short while ago, and who is no worse, answers without coming; ``seen_within()`` is how
      short a while.

    The default does everything at once and misses nothing.
    """

    def telephoned_after(self, result: ResultView, rng: Randomness) -> float | None: ...

    def passed_on_after(self, result: ResultView, rng: Randomness) -> float: ...

    def directly(self, result: ResultView) -> bool: ...

    def answered_after(self, result: ResultView, rng: Randomness) -> float: ...

    def heeds(
        self, person: PersonView, result: ResultView, direct: bool, rng: Randomness
    ) -> bool: ...

    def again_after(self, result: ResultView, rng: Randomness) -> float | None: ...

    def looked_at_after(self, result: ResultView, rng: Randomness) -> float | None: ...

    def found(self, result: ResultView, day: int, rng: Randomness) -> bool: ...

    def acts(self, result: ResultView, rng: Randomness) -> bool: ...

    def answers_instead(self, subject: str, moment: int, rng: Randomness) -> bool: ...

    def seen_within(self) -> float: ...


#: The plug-ins by name, with the protocol each implementation must satisfy.
@dataclass(frozen=True)
class BackgroundRequest:
    """What a patient source is given to say who a patient is, beyond why they came (part 5,
    H91): the subject, their journey, and the population's tables, already read. Every table is
    content's; the engine names no condition.

    ``age_mix``: age band -> share, for this journey. ``class_shares``: age band -> (class ->
    share). ``tilts``: class -> multiplier for this journey. ``within``: class -> (condition ->
    chance). ``odds``: condition -> odds multiplier for this journey. ``forced``: conditions
    this journey brings. ``details``: condition -> (detail -> share), one drawn for a patient who
    has the condition."""

    subject: str
    journey: str
    age_mix: dict[str, float]
    class_shares: dict[str, dict[str, float]]
    tilts: dict[str, float]
    within: dict[str, dict[str, float]]
    odds: dict[str, float] = field(default_factory=dict)
    forced: tuple[str, ...] = ()
    details: dict[str, dict[str, float]] = field(default_factory=dict)


@dataclass(frozen=True)
class Background:
    """Who the patient is: an age band, and the long-term conditions and details they have, as
    codes content gave. Drawn together, never one by one."""

    age_band: str
    conditions: tuple[str, ...]


@runtime_checkable
class PatientSource(Protocol):
    """Who is this patient, beyond why they came? (part 5, H91)

    Asked once, when a patient arrives and the population has backgrounds. The same subject and
    seed always give the same answer. The seam where generated histories may later come in."""

    def background(self, request: BackgroundRequest, rng: Randomness) -> Background: ...


INTERFACES: dict[str, type] = {
    "arrivals": Arrivals,
    "clinical_course": ClinicalCourse,
    "staff_rules": StaffRules,
    "response": Response,
    "conversation": Conversation,
    "documentation": Documentation,
    "consequences": Consequences,
    "charting": Charting,
    "clock_pacing": ClockPacing,
    "access": Access,
    "identity": Identity,
    "shortfall": Shortfall,
    "staff_move": StaffMove,
    "lending": Lending,
    "placement": Placement,
    "deferral": Deferral,
    "knowing": Knowing,
    "closing": Closing,
    "upkeep": Upkeep,
    "calling": Calling,
    "attention": Attention,
    "patient_source": PatientSource,
    "place_choice": PlaceChoice,
    "work_order": WorkOrder,
    "following_up": FollowingUp,
}
