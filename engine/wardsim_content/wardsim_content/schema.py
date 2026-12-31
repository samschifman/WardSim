# SPDX-License-Identifier: Apache-2.0
"""The form content takes (ARCHITECTURE §7.2): vocabularies, packages, chains, the run manifest.

These models say what a content file may contain. They name no hospital, no kind of unit and no
service: every such name is a value in a content file, checked against a shared vocabulary.

Content files are YAML with snake_case keys. Unknown keys are refused, so a typo is an error
rather than a silently ignored line.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


# ---------------------------------------------------------------------- vocabularies


class VocabularyKind(StrEnum):
    SERVICES = "services"
    NEEDS = "needs"
    ROLES = "roles"
    POINTS = "points"
    #: Specialities, skills and registrations a person can hold (H31).
    QUALIFICATIONS = "qualifications"
    #: The kinds of device a hospital may have, each with its standard code (R1, Q5b).
    DEVICES = "devices"


class StandardCoding(Model):
    """A code of a standard system, verified on a terminology server before it is used."""

    system: str
    code: str
    display: str = ""


class VocabularyEntry(Model):
    code: str
    display: str = ""
    #: For a need: the values it can take. Empty for a need that carries a duration.
    values: tuple[str, ...] = ()
    #: For a need: ``code`` (one of ``values``), ``duration`` (a time drawn for the patient) or
    #: ``hazard`` (the patient's hourly chance of giving up a wait, by hours waited).
    type: Literal["code", "duration", "hazard"] = "code"
    #: For a qualification (H31): ``speciality``, ``skill`` or ``registration``. A speciality is
    #: written to ``PractitionerRole.specialty`` as well as ``Practitioner.qualification``.
    kind: Literal["speciality", "skill", "registration"] | None = None
    #: For a code need whose values are codes of a standard system (H30): its URL. Then
    #: ``wardsim content verify-codes`` looks every value up, as it does the codes in templates.
    system: str | None = None
    #: For a device kind (R1, Q5b): what it is in a standard system, such as SNOMED CT. The
    #: record says it in the kind's ``DeviceDefinition``.
    standard: StandardCoding | None = None


class Vocabulary(Model):
    """One shared vocabulary: versioned, and owned by no package."""

    vocabulary: VocabularyKind
    version: str
    entries: tuple[VocabularyEntry, ...]

    def codes(self) -> set[str]:
        return {e.code for e in self.entries}

    def entry(self, code: str) -> VocabularyEntry | None:
        return next((e for e in self.entries if e.code == code), None)


# ------------------------------------------------------------------------ parameters


class PackageKind(StrEnum):
    HOSPITAL = "hospital"
    POPULATION = "population"
    BEHAVIOUR = "behaviour"


class ParameterKind(StrEnum):
    # carried by a hospital package
    STEP_DURATION = "step_duration"
    STAND_IN_TIME = "stand_in_time"
    TRAVEL_TIME = "travel_time"
    DEADLINE = "deadline"
    HOURS = "hours"
    EVENT_RATE = "event_rate"
    #: How many patients one person of a role may be responsible for at once (H31).
    STAFFING_LIMIT = "staffing_limit"
    #: How many people of a role a unit has on a shift (part 3, H64): a unit's staffing made
    #: reachable by an address. Physical capacity — places, equipment — is never a parameter.
    STAFF_COUNT = "staff_count"
    #: How a unit fills its sessions (part 3, H63): the share of cases a booking is to cover.
    BOOKING_SETTING = "booking_setting"
    # carried by a population package
    RATE_CURVE = "rate_curve"
    VOLUME = "volume"
    SHARE = "share"
    CLINICAL_DURATION = "clinical_duration"
    HAZARD_CURVE = "hazard_curve"
    #: A number about a patient's hidden state (part 5): an episode's size, pace or chance, a
    #: hazard of an exposure, a reading's resting value, weight or noise, a background's share.
    CLINICAL_STATE = "clinical_state"
    #: A number about how patients are described in the record, such as how many years an
    #: open-ended age band spans (E11).
    IDENTITY_SETTING = "identity_setting"
    # carried by a behaviour package
    RESPONSE_DELAY = "response_delay"
    INTERRUPTION_RATE = "interruption_rate"
    DIVERGENCE_RATE = "divergence_rate"
    CHARTING_FREQUENCY = "charting_frequency"
    SETTING = "setting"
    #: How long a person's own routines take: a break, a handover (H33).
    STAFF_TIME = "staff_time"


#: The kind of a parameter fixes which package may carry it (DEVELOPMENT_PLAN §5.3), so two
#: packages can never set the same parameter.
OWNERSHIP: dict[PackageKind, frozenset[ParameterKind]] = {
    PackageKind.HOSPITAL: frozenset(
        {
            ParameterKind.STEP_DURATION,
            ParameterKind.STAND_IN_TIME,
            ParameterKind.TRAVEL_TIME,
            ParameterKind.DEADLINE,
            ParameterKind.STAFFING_LIMIT,
            ParameterKind.STAFF_COUNT,
            ParameterKind.BOOKING_SETTING,
            ParameterKind.HOURS,
            ParameterKind.EVENT_RATE,
        }
    ),
    PackageKind.POPULATION: frozenset(
        {
            ParameterKind.RATE_CURVE,
            ParameterKind.VOLUME,
            ParameterKind.SHARE,
            ParameterKind.CLINICAL_DURATION,
            ParameterKind.HAZARD_CURVE,
            ParameterKind.IDENTITY_SETTING,
            ParameterKind.CLINICAL_STATE,
        }
    ),
    PackageKind.BEHAVIOUR: frozenset(
        {
            ParameterKind.STAFF_TIME,
            ParameterKind.RESPONSE_DELAY,
            ParameterKind.INTERRUPTION_RATE,
            ParameterKind.DIVERGENCE_RATE,
            ParameterKind.CHARTING_FREQUENCY,
            ParameterKind.SETTING,
        }
    ),
}


class Value(Model):
    """A number, or a distribution to draw one from. Times are in ``unit``."""

    dist: Literal[
        "fixed", "lognormal", "exponential", "uniform", "table", "curve", "hours", "normal"
    ] = "fixed"
    unit: Literal[
        "seconds", "minutes", "hours", "days", "per_day", "per_hour", "per_year", "share", "none"
    ] = "none"
    value: float | str | None = None
    median: float | None = None
    sigma: float | None = None
    #: For ``lognormal``: subtracted after the draw, never below zero — for a fit published on
    #: the value plus a constant, such as length of stay + 0.5 days (C4).
    shift: float | None = None
    mean: float | None = None
    low: float | None = None
    high: float | None = None
    #: For ``table``: a share (or a value) per key.
    table: dict[str, float] | None = None
    #: For ``curve``: a list of numbers — 24 for hours of the day, 7 for weekdays from Monday.
    curve: tuple[float, ...] | None = None
    #: For ``hours``: days (``mon`` … ``sun``) and a start and end time of day.
    days: tuple[str, ...] | None = None
    start: str | None = None
    end: str | None = None

    @model_validator(mode="after")
    def _has_what_its_distribution_needs(self) -> Value:
        need: dict[str, tuple[str, ...]] = {
            "fixed": ("value",),
            "lognormal": ("median", "sigma"),
            "exponential": ("mean",),
            "uniform": ("low", "high"),
            "table": ("table",),
            "curve": ("curve",),
            "hours": ("start", "end"),
            "normal": ("mean", "sigma"),
        }
        missing = [f for f in need[self.dist] if getattr(self, f) is None]
        if missing:
            raise ValueError(f"a '{self.dist}' value needs {', '.join(missing)}")
        return self


class Calibrated(Model):
    """Where a value set by a calibration came from (part 3, H64): beside ``traces_to``, never in
    place of it. Names the calibration by name only; whether its record exists and matches is for
    the calibrator to say, never for content."""

    replaced: Any
    standard: str
    calibration: str
    digest: str


class Parameter(Model):
    """One model parameter: something the engine draws from.

    It is **not** a register row. It records the register rows it traces to, and their confidence.
    """

    name: str
    kind: ParameterKind
    value: Value | None = None
    #: A value per key — per role, or per value of a patient need named by ``keyed_by``.
    by_key: dict[str, Value] | None = None
    keyed_by: str | None = None
    traces_to: tuple[str, ...]
    confidence: Literal["High", "Medium", "Low", "Assumed"]
    note: str = ""
    #: The range each tunable number of this parameter may take (part 3, H64, decision A1), by
    #: the field part of its address: ``value``, ``median``, ``table/<entry>``, ``curve/<i>``,
    #: optionally after ``@<key>/``. ``*`` stands for every field. Written by hand from the
    #: register's Range column; an Assumed value without one may move from half to twice itself.
    range: dict[str, tuple[float, float]] | None = None
    #: Set by a calibration (part 3): the value it replaced and where it came from.
    calibrated: Calibrated | None = None

    @model_validator(mode="after")
    def _has_a_value(self) -> Parameter:
        if self.value is None and not self.by_key:
            raise ValueError(f"parameter '{self.name}' has neither a value nor values by key")
        if self.by_key and not self.keyed_by:
            raise ValueError(f"parameter '{self.name}' has values by key but no 'keyed_by'")
        return self


class ParameterSet(Model):
    parameters: tuple[Parameter, ...] = ()

    def by_name(self) -> dict[str, Parameter]:
        return {p.name: p for p in self.parameters}


# ---------------------------------------------------------------------------- chains

#: A reference from content to a number: ``param:<name>`` (this package's parameter),
#: ``need:<code>`` (a duration the population drew for this patient), or ``zero``.
Ref = Annotated[str, Field(pattern=r"^(param:[\w.\-]+|need:[\w.\-]+|zero)$")]
ParamRef = Annotated[str, Field(pattern=r"^param:[\w.\-]+$")]


class Requirement(Model):
    """A kind of place or equipment a step needs, optionally in a given state."""

    kind: str
    state: str | None = None


class Reservation(Model):
    """A place a step holds for its subject in another unit (H41): one of ``kind`` (in ``state``)
    in a unit that offers ``service`` and takes this patient. The step waits until one is free and
    someone there has room for them; when the subject's journey asks for that service, that unit
    answers it and the place is theirs."""

    service: str
    kind: str
    state: str | None = None
    #: One a patient (part 6, stage C): asked for someone who has such a place already, or one kept
    #: for them, it is refused and the asker told.
    one_each: bool = False
    #: The longest a place is kept for someone who has not come (stage C). It is then let go, and
    #: one is looked for again. None: until they come or leave, as before.
    kept_for: ParamRef | None = None
    #: Templates of this step's unit written when a place is kept, and when that is over: it was
    #: taken up, let go or given back (stage C). The second is given ``outcome``.
    documents_as: str | None = None
    closes_as: str | None = None
    #: Written when the search begins, with ``from_unit`` who asked; and if it ends with no place
    #: found, because the patient left (stage C).
    asked_as: str | None = None
    ended_as: str | None = None


class Placing(Model):
    """What a step does to the open search for a place for its subject (part 6, stage C), as its
    request says: ``names`` a unit or a place, now free, to be looked at; ``keeps`` a place that
    is not free yet for them until a time; puts them ``first``. Refused, with the reason, when
    there is no such search or it cannot be done."""

    act: Literal["names", "keeps", "first"]
    #: The services whose open requests it acts on.
    services: tuple[str, ...]
    #: The longest a search waits for what was named. The request may say sooner.
    longest: ParamRef | None = None
    #: Templates of this step's unit (0.13.1): written when a place is named or kept and it is so,
    #: with ``place`` and ``kept_until``; and when that is over, with ``outcome`` (``fulfilled``,
    #: the place was found for them, or ``cancelled``) and ``why``.
    documents_as: str | None = None
    ended_as: str | None = None

    @model_validator(mode="after")
    def _ends(self) -> Placing:
        if self.act != "first" and self.longest is None:
            raise ValueError(f"a step that '{self.act}' a place says for how long ('longest')")
        return self


class Moves(Model):
    """A step that ends with its patient lying in the place kept for them, in another unit of the
    same service (part 6, stage C). Their stay goes on there; what those who looked after them
    knew passes on, or is lost, as at any handover. ``leaves``: the state of the place they left."""

    leaves: str | None = None
    #: How long a place is looked for before the move is called off, and whoever asked told so.
    #: Without it, for as long as it takes.
    longest: ParamRef | None = None
    #: Asked for the place they left, and for the patient where they now lie.
    asks_for_place: str | None = None
    asks_for_patient: str | None = None
    #: A template of the unit they came to, written for their stay.
    documents_as: str | None = None


class GivesUp(Model):
    """A patient seen elsewhere gives up the place their stay held, after a time (part 6, stage
    C). They need another to come back to."""

    after: ParamRef
    move: Moves = Moves()


#: What a deadline can be measured from: one of the fixed anchors, or ``point:<code>`` — the
#: moment the subject first reached a named point from the shared vocabulary (H27), so a wait
#: can carry across steps.
Anchor = Annotated[
    str, Field(pattern=r"^(ready|booked_start|time_of_day|staffed_hours_end|point:[\w.\-]+)$")
]
#: A named point a wait is counted from: ``point:<code>``.
PointRef = Annotated[str, Field(pattern=r"^point:[\w.\-]+$")]


class Deadline(Model):
    """When a time limit falls. ``anchor`` says what it is measured from (H1 check 3, gap 4)."""

    anchor: Anchor = "ready"
    offset: Ref = "zero"


class TimeLimit(Model):
    """How a wait for a step can end other than by the step starting.

    Either a ``deadline``: a moment after which the alternative path is taken. Or a ``hazard``:
    a need of the patient's (``need:<code>``) giving their chance, hour by hour, of taking it —
    which is the patient's behaviour, so the population supplies it and the chain only names it.
    """

    deadline: Deadline | None = None
    hazard: str | None = None
    #: For a hazard: count the hours waited from a named point the subject reached
    #: (``point:<code>``), not from when this step became ready (H27). Unset, they start here.
    hazard_from: PointRef | None = None
    #: The alternative path taken.
    otherwise: str

    @model_validator(mode="after")
    def _one_kind(self) -> TimeLimit:
        if (self.deadline is None) == (self.hazard is None):
            raise ValueError("a time limit has a deadline or a hazard, and not both")
        if self.hazard is not None and not self.hazard.startswith("need:"):
            raise ValueError("a hazard is a need of the patient's: 'need:<code>'")
        if self.hazard_from is not None and self.hazard is None:
            raise ValueError("'hazard_from' counts a hazard's hours; this time limit has none")
        return self

    def anchor_point(self) -> str | None:
        """The named point this time limit is measured from, if it is measured from one."""
        if self.hazard_from is not None:
            return self.hazard_from[6:]
        if self.deadline is not None and self.deadline.anchor.startswith("point:"):
            return self.deadline.anchor[6:]
        return None

    def reads_need(self) -> str | None:
        """The need this time limit reads from the patient, if it reads one."""
        if self.hazard is not None:
            return self.hazard[5:]
        if self.deadline is not None and self.deadline.offset.startswith("need:"):
            return self.deadline.offset[5:]
        return None


class Holds(Model):
    """Places, equipment and people kept across steps (H1 check 3, gap 1).

    Each item is ``place:<kind>``, ``equipment:<kind>`` or ``role:<code>``.
    """

    acquire: tuple[str, ...] = ()
    release: tuple[str, ...] = ()

    @field_validator("acquire", "release")
    @classmethod
    def _well_formed(cls, items: tuple[str, ...]) -> tuple[str, ...]:
        for item in items:
            head, _, name = item.partition(":")
            if head not in {"place", "equipment", "role"} or not name:
                raise ValueError(f"a hold names 'place:x', 'equipment:x' or 'role:x', not '{item}'")
        return items


class SetState(Model):
    """A change of state a step makes when it finishes (H1 check 3, gap 2)."""

    place: str | None = None
    equipment: str | None = None
    state: str

    @model_validator(mode="after")
    def _one_target(self) -> SetState:
        if (self.place is None) == (self.equipment is None):
            raise ValueError("a state change names a place or a piece of equipment, not both")
        return self


class Intention(Model):
    """Something meant to happen later (part 2.5, M6): to be booked, looked at, done by another
    team, or done after the patient has left. Content says what it becomes: a ``task`` with one
    owner (a request for ``service``, which is worked), a ``message`` to whoever holds ``role``,
    or only a ``line`` in the record. Only a task is worked; the others close if and when someone
    who knows of them acts. None has a due time: an unowned intention can stay open for ever."""

    intention: str
    becomes: Literal["task", "message", "line"] = "line"
    role: str | None = None
    service: str | None = None
    #: For a message: sent as a ``message`` or by ``direct`` contact (part 2.5, M11).
    by: Literal["message", "direct"] = "message"
    #: Templates written when it is made (the record shows it open) and when it is closed.
    documents_as: str | None = None
    closes_as: str | None = None

    @model_validator(mode="after")
    def _says_enough(self) -> Intention:
        if self.becomes == "task" and not self.service:
            raise ValueError(f"intention '{self.intention}' becomes a task: it names a service")
        if self.becomes == "message" and not self.role:
            raise ValueError(f"intention '{self.intention}' becomes a message: it names a role")
        return self


class AsksFor(Model):
    """A service asked of elsewhere in the hospital, which starts another chain."""

    service: str
    #: ``request`` starts work; ``placement`` asks for a place; ``rebooking`` books the case again.
    as_: Literal["request", "placement", "rebooking"] = Field(default="request", alias="as")
    #: What its answer becomes when it comes back (part 2.5, M6): an intention to look at it.
    result: Intention | None = None
    #: Not asked again if it has been asked for the patient this stay and is open or done (part
    #: 6): by someone who saw it coming, say.
    unless_asked: bool = False
    #: Not asked if the patient has a place to go to: their open stay holds one, or one is kept for
    #: them (part 6, stage C). A step that waits for the service then need not.
    unless_placed: bool = False
    #: Templates written when it is asked and when it is answered (part 6), in the asking unit's
    #: words: the record then shows what the patient is waiting for.
    documents_as: str | None = None
    closes_as: str | None = None


class Need(Model):
    """Something a step needs before it can start (part 2.5, M6): every request of ``service``
    for the subject answered, or ``document`` complete (or received, if it was sent). With
    ``later`` it does not hold the step: unmet when the step starts, it becomes ``then``."""

    service: str | None = None
    document: str | None = None
    later: bool = False
    then: Intention | None = None

    @model_validator(mode="after")
    def _one_thing(self) -> Need:
        if (self.service is None) == (self.document is None):
            raise ValueError("a need names a service or a document, not both")
        if self.later and self.then is None:
            raise ValueError("a need that can be done later says what it becomes ('then')")
        return self


class DocumentAct(Model):
    """What a step does to a document about its subject (part 2.5, M6): ``start`` it,
    ``complete`` it, or ``send`` it (received or not, by the knowing behaviour)."""

    document: str
    does: Literal["start", "complete", "send"]
    documents_as: str | None = None


class StepPoints(Model):
    start: str | None = None
    finish: str | None = None


class Tell(Model):
    """A fact a step passes on when it finishes (part 2.5, M5): addressed to whoever the sender
    believes holds each role for the patient. Two or more roles: sent to several, owned by none."""

    fact: str
    to: tuple[str, ...]
    #: A ``message``, or a ``direct`` contact: both free at once, costlier, acted on more (M11).
    by: Literal["message", "direct"] = "message"

    @field_validator("to", mode="before")
    @classmethod
    def _one_or_many(cls, value: Any) -> Any:
        return [value] if isinstance(value, str) else value


class Timetable(Model):
    """Named recurring times of a unit (part 2.5, M7): rounds, deliveries, collections. Each of
    ``at`` is an ``hours`` parameter whose days and start time are one recurring moment."""

    timetable: str
    at: tuple[ParamRef, ...]


class Window(Model):
    """When a step may start, relative to another event (part 2.5, M7).

    ``of`` is ``timetable:<name>`` (one of the unit's timetables) or ``step:<name>`` (another step
    of the same case: its finish). The step may start from ``before`` before the event to ``after``
    after it. Out of window: ``wait`` for the next one; do it ``anyway``, logged ``out_of_step``
    and, if ``consequence`` names a share parameter, a consequence drawn at that rate; or ``skip``
    it, logged."""

    of: Annotated[str, Field(pattern=r"^(timetable|step):[\w.\-]+$")]
    before: Ref = "zero"
    after: Ref = "zero"
    otherwise: Literal["wait", "anyway", "skip"] = "wait"
    consequence: ParamRef | None = None
    #: What the consequence is called in the log, such as a harm content names.
    consequence_is: str = "consequence"


class Together(Model):
    """What happens when the people a step needs at once are not all free within a time (part
    2.5, M7): it is done by those there (``alone``), put off for the same time again, or dropped."""

    within: Ref
    otherwise: Literal["alone", "put_off", "drop"]


class ExposureAct(Model):
    """What a step does to one of the patient's exposures (part 5). ``begins``: from now the
    patient is exposed, for ``lasts`` if given, until a step ``ends`` it, or until they leave.
    ``adds``: one occurrence, of ``amount``."""

    exposure: str
    act: Literal["begins", "ends", "adds"] = "begins"
    lasts: ParamRef | None = None
    amount: float = 1.0


class Judged(Model):
    """The care a patient came for may be called done before it is (part 6): at the start of
    each of ``hours``, or when someone comes to see, if no more than ``within`` of it is left and
    no sign is out of its limits, with ``share``: one draw for the patient and the day."""

    hours: ParamRef
    within: ParamRef
    share: ParamRef
    #: The share when someone has come because they were asked to (default: ``share``). The same
    #: draw is held against it, so being asked can only add to who is let go early.
    share_asked: ParamRef | None = None


class Step(Model):
    """One piece of work: everything a step can say (ARCHITECTURE §6.1, plus H1 check 3)."""

    step: str
    who: tuple[str, ...] = ()
    #: Roles filled by the person a booking reserved, not by anyone of the role (gap 3).
    who_binding: dict[str, Literal["booked"]] = Field(default_factory=dict)
    where: Requirement | None = None
    with_what: tuple[Requirement, ...] = ()
    after: tuple[str, ...] = ()
    how_long: Ref = "zero"
    when_allowed: ParamRef | None = None
    time_limit: TimeLimit | None = None
    interruptible: bool = True
    asks_for: tuple[AsksFor, ...] = ()
    #: A service whose placement must be answered before this step can start.
    waits_for: str | None = None
    documents_as: str | None = None
    #: A template written when the step starts, as ``documents_as`` is when it finishes.
    documents_at_start: str | None = None
    #: need -> value -> the alternative path taken. A chain reads what the population drew.
    branches_on: dict[str, dict[str, str]] = Field(default_factory=dict)
    #: need -> the values for which this step is done at all. For any other value it is skipped.
    #: A chain reads what the population drew; it never decides a clinical fact itself.
    only_if: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    holds: Holds = Holds()
    sets: tuple[SetState, ...] = ()
    #: The named point reached when the step finishes, or one each for its start and finish.
    point: str | None = None
    points: StepPoints = StepPoints()
    #: Its timing is written to the run log: when it was ready, started and finished. Nothing
    #: is compared with anything; that is for whoever reads the log.
    time_critical: bool = False
    #: The ordering rule for this step's queue, if not the unit's (H27): the first look at a
    #: patient, say, first come, first served, in a unit that otherwise sees the sickest first.
    ordering: str | None = None
    #: ``booked_start``: the step does not start before its case's booking does (H43), however
    #: early the patient came.
    not_before: Literal["booked_start"] | None = None
    #: A place to hold for the subject in another unit (H41).
    reserves: Reservation | None = None
    #: What it does to the search for a place for its subject (part 6, stage C).
    placing: Placing | None = None
    #: It ends with the patient in the place kept for them elsewhere (part 6, stage C).
    moves: Moves | None = None
    #: A sign-off this step waits for (H39): someone the unit's conversation catalogue says can
    #: sign it off must have said yes, for this case's subject — asked by an agent, say.
    needs_sign_off: str | None = None
    #: Qualifications the person filling a role must hold, beyond the role (H31): role -> codes
    #: from the qualifications vocabulary. The step waits for such a person, and says so.
    requires: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    #: Where the person filling a role comes from (part 2.5, M3): ``unit`` (the case's unit, as
    #: before), ``team`` (the patient's responsible team, wherever the patient lies), or
    #: ``team_or_unit`` (their team if one is free there, otherwise the unit's staff).
    who_from: dict[str, Literal["unit", "team", "team_or_unit"]] = Field(default_factory=dict)
    #: Facts someone must know before this step starts (part 2.5, M5): fact -> the role whose
    #: holder must know it. The step waits for a person of that role who knows.
    needs_known: dict[str, str] = Field(default_factory=dict)
    #: Facts this step records when it finishes (M5): they become recorded then, if true.
    records: tuple[str, ...] = ()
    #: Facts this step passes on when it finishes (M5).
    tells: tuple[Tell, ...] = ()
    #: Intentions this step leaves when it finishes (part 2.5, M6).
    intends: tuple[Intention, ...] = ()
    #: Things needed before it starts, together (M6).
    needs: tuple[Need, ...] = ()
    #: What it does to a document when it finishes (M6).
    document: DocumentAct | None = None
    #: When it may start relative to another event (part 2.5, M7).
    window: Window | None = None
    #: What happens when its people are not all free at once in time (M7).
    together: Together | None = None
    #: Held things whose need ends when this step finishes, though they stay held until a step
    #: releases them (part 2.5, M8): ``place:<kind>`` or ``equipment:<kind>``.
    need_ends: tuple[str, ...] = ()
    #: Things the patient gives into the unit's keeping, which travel with them (M8).
    gives: tuple[str, ...] = ()
    #: Things of the patient's that must be where the step is done (M8).
    needs_things: tuple[str, ...] = ()
    #: A decision that can wait for the regular team: someone covering may put it off (M10).
    can_wait: bool = False
    #: What the step does to the patient's course when it finishes (part 2.5, M9).
    treats: Literal["hold", "improve"] | None = None
    #: Effects it has on the patient's state when it finishes (part 5): names an episode kind
    #: may respond to (``EpisodeKind.responds``). An effect acts on an episode in progress only.
    effects: tuple[str, ...] = ()
    #: Exposures it begins, ends or adds to for the patient when it finishes (part 5).
    exposes: tuple[ExposureAct, ...] = ()
    #: It measures the patient when it finishes, as an observing due does (part 5): a panel of
    #: readings, written by ``documents_as``, and the unit's calling rule asked.
    observes: bool = False
    #: Services whose open request for the patient holds this step (part 6): a patient waiting
    #: for a place elsewhere, or away in it, is not sent home meanwhile.
    not_while_asked: tuple[str, ...] = ()
    #: Services whose open work for the patient goes to the front when this step finishes (part
    #: 6): someone has rung about it. The answering unit's rule decides what the front means
    #: (``urgency_first`` heeds it); an outside party is not hurried.
    hastens: tuple[str, ...] = ()
    #: Time on a list behind work the model does not hold (part 6): over at once if the work is
    #: hastened.
    until_hastened: bool = False
    #: This step is the care the patient came for (part 6): when it has run its time that is
    #: done, and it may be called done sooner.
    judged: Judged | None = None
    #: It says the patient is fit to go (part 6), so it waits until no sign has been out of its
    #: limits within the window (``ClinicalModel.leaving``). The parameter is the share of
    #: patient-days on which signs that are out are overlooked, keyed by how many: ``1``, ``2``...
    when_fit: ParamRef | None = None
    #: Steps of the patient's stay in this unit that, once this one has finished, need not wait
    #: for their ``when_allowed`` hours (part 6): someone came to see now.
    opens: tuple[str, ...] = ()
    #: Tests (part 6, stage D): it asks for this occasion of the unit's ``tests``; it takes the
    #: specimen; whoever does it sees every result of the patient's that is back; it gives what
    #: was ordered on a result; it speaks to whoever is responsible for the patient.
    asks_tests: str | None = None
    collects: bool = False
    sees_results: bool = False
    treats_result: bool = False
    speaks: bool = False
    #: Needs this step finds out (H27). A need some step finds is not known — and cannot order
    #: a queue — until that step is done for the subject; before that the subject is ordered by
    #: arrival. A need no step finds is known from the start.
    finds: tuple[str, ...] = ()

    @field_validator("only_if", mode="before")
    @classmethod
    def _one_value_or_many(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: [v] if isinstance(v, str) else v for k, v in value.items()}
        return value

    @field_validator("where", mode="before")
    @classmethod
    def _where_shorthand(cls, value: Any) -> Any:
        return {"kind": value} if isinstance(value, str) else value

    @field_validator("with_what", mode="before")
    @classmethod
    def _with_what_shorthand(cls, value: Any) -> Any:
        if isinstance(value, list | tuple):
            return [{"kind": v} if isinstance(v, str) else v for v in value]
        return value


class AlternativePath(Model):
    """What happens instead when a time limit passes or a branch is taken."""

    documents_as: str | None = None
    releases_booking: bool = False
    asks_for: tuple[AsksFor, ...] = ()
    point: str | None = None


class Chain(Model):
    """A set of steps with their dependencies: a graph, not a list."""

    chain: str
    #: What one case of this chain runs for (gap 6 adds ``place``).
    for_: Literal["patient", "equipment", "place"] = Field(default="patient", alias="for")
    #: The service a request for which starts a case of this chain.
    answers: str | None = None
    #: Whether the patient comes to this unit for the work (H41). False for work done about them
    #: elsewhere — finding them a place, testing a sample: no travel; they stay where they are.
    patient_comes: bool = True
    #: A template written when a place here is held for a patient still on their way (H36):
    #: where they will be, before they are there.
    documents_on_hold: str | None = None
    steps: tuple[Step, ...]
    paths: dict[str, AlternativePath] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _is_a_sound_graph(self) -> Chain:
        names = [s.step for s in self.steps]
        if len(names) != len(set(names)):
            raise ValueError(f"chain '{self.chain}' has two steps with the same name")
        known = set(names)
        for step in self.steps:
            for earlier in step.after:
                if earlier not in known:
                    raise ValueError(f"step '{step.step}' comes after unknown step '{earlier}'")
            targets = [step.time_limit.otherwise] if step.time_limit else []
            for branch in step.branches_on.values():
                targets.extend(branch.values())
            for path in targets:
                if path not in self.paths:
                    raise ValueError(f"step '{step.step}' names unknown path '{path}'")
        # No cycles: every step must be reachable by repeatedly taking steps whose
        # predecessors are done.
        done: set[str] = set()
        remaining = {s.step: set(s.after) for s in self.steps}
        while remaining:
            ready = [name for name, after in remaining.items() if after <= done]
            if not ready:
                raise ValueError(f"chain '{self.chain}' has a cycle among {sorted(remaining)}")
            for name in ready:
                done.add(name)
                del remaining[name]
        return self


# ------------------------------------------------------------------ unit definitions


class PlaceKind(Model):
    kind: str
    states: tuple[str, ...] = ()
    bookable: bool = False
    staffed_hours: ParamRef | None = None
    #: A waiting area (H36): one place is one seat, held by a patient while they wait for a step
    #: and given up when their step takes them somewhere else.
    waiting: bool = False
    #: What a person would call one of these, with ``{n}`` for its number: ``Bay {n}`` (H29).
    #: Written to the record as the place's name; the engine keeps only the id.
    name: str | None = None


class EquipmentKind(Model):
    kind: str
    states: tuple[str, ...] = ()
    #: A patient need that says which item a case calls for.
    keyed_by: str | None = None
    #: ``mobile``: it goes to the patient. ``fixed``: the patient goes to it — it stands at a
    #: place of kind ``at``, and a step that needs it is done there, queueing for it (H34).
    mobility: Literal["mobile", "fixed"] = "mobile"
    #: For a fixed kind: the kind of place each one stands at, one per place, in number order.
    at: str | None = None
    #: For a mobile kind: where it is when nobody holds it — the unit's store, or the place it
    #: was last used (H34).
    rests: Literal["store", "where_used"] = "store"
    #: Other units that may borrow one, by unit id or unit definition (H34). The lending
    #: plug-in decides whether they do.
    lend_to: tuple[str, ...] = ()
    #: A parameter: time to clean one between patients, if it is cleaned (H35).
    cleaned: ParamRef | None = None
    #: Parameters (H35): faults per device per year, and how long a repair takes.
    faults: ParamRef | None = None
    repair: ParamRef | None = None
    #: Parameters (H35): planned maintenance — how often, and how long it takes.
    maintenance_every: ParamRef | None = None
    maintenance_takes: ParamRef | None = None
    #: What staff call one, with ``{n}`` for its number: ``Pump {n}`` (H35). Written to the record.
    name: str | None = None

    @model_validator(mode="after")
    def _fixed_stands_somewhere(self) -> EquipmentKind:
        if (self.mobility == "fixed") != (self.at is not None):
            raise ValueError(
                f"equipment kind '{self.kind}': a fixed kind says where it stands (at)"
            )
        return self


class SlotOwnership(Model):
    """Bookable time that belongs to a role's holder until released (H1 check 3, gap 5)."""

    owner: str
    release_before_start: ParamRef


class SlotCondition(Model):
    """One thing a booked slot needs at its start (part 2.5, M7)."""

    fact: str | None = None
    document: str | None = None

    @model_validator(mode="after")
    def _one(self) -> SlotCondition:
        if (self.fact is None) == (self.document is None):
            raise ValueError("a slot condition names a fact or a document")
        return self


class Books(Model):
    place: str
    people: tuple[str, ...] = ()
    duration: Ref
    #: The sessions (H43) — each days of the week with a start and end — into which each of the
    #: unit's bookable places is filled for a booking source of this service, slot after slot,
    #: a day ahead. None: the unit is booked by hand only.
    sessions: tuple[ParamRef, ...] = ()
    #: How long before their slot a booked patient is asked to come.
    arrive_before: ParamRef | None = None
    #: What must be true when the slot comes (part 2.5, M7): facts about the patient (true) or
    #: documents (complete or received). Unmet, the slot is lost and booked again a day later.
    conditions: tuple[SlotCondition, ...] = ()
    #: Book each slot by its own case's expected length (part 3, H63): the need of the booked
    #: patient's journey whose drawn duration the step takes. Its patient is known at booking,
    #: so the slot is the quantile ``expected_quantile`` of that need's distribution for this
    #: patient, plus ``expected_plus``. A patient whose journey has no such need gets a slot of
    #: ``duration``. Unset: every slot is ``duration`` long, as before.
    expected_from: str | None = None
    expected_quantile: ParamRef | None = None
    expected_plus: ParamRef | None = None

    @model_validator(mode="after")
    def _slots_have_a_length(self) -> Books:
        if self.sessions and not self.duration.startswith("param:"):
            raise ValueError("booking into sessions needs a planned length: duration is a param")
        if self.expected_from and self.expected_quantile is None:
            raise ValueError("booking by expected length needs expected_quantile")
        return self


class Demand(Model):
    """How work reaches a unit: one of the three demand sources (ARCHITECTURE §6.5)."""

    source: Literal["arrival", "booking", "request"]
    service: str
    chain: str
    #: Further services of a patient's journey that this chain also delivers. A hospital that
    #: divides the work differently says so here, and the journey does not ask for them again.
    covers: tuple[str, ...] = ()
    #: need -> the values this unit takes this service for. A unit may take only some patients;
    #: another unit offering the same service takes the rest.
    only_if: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    #: Answered only for a patient lying in this unit (part 5): a look at a patient, asked of
    #: their own ward, never of the least busy one.
    here_only: bool = False
    #: Work asked for here ends, refused, once everyone on shift who could do it has declined it
    #: (part 6): the asker is told, rather than left waiting on it.
    ends_when_declined: bool = False
    #: Asked again while it is open for the patient, it is refused and the asker told (part 6).
    once: bool = False
    #: Whoever asked for it in the record may end it before it has begun (part 6, stage D).
    withdrawable: bool = False
    #: Asked from outside, whoever it is asked of may answer without coming (part 6, stage D).
    may_answer: bool = False
    #: The patient sets off only when the place their first work here needs is free (part 6);
    #: until then they stay, and are cared for, where they are.
    waits_for_place: bool = False
    #: When this work is over the patient goes back to the unit that asked, if their stay there is
    #: still open (part 6).
    returns: bool = False
    #: The service that finds a place for a patient before they set off for this one (part 6, stage
    #: C): asked for them unless a place is kept already. Until it is answered they stay, and are
    #: cared for, where they are.
    placed_by: str | None = None
    #: With ``returns``: when the place they came from is given up (part 6, stage C).
    gives_up: GivesUp | None = None

    @field_validator("only_if", mode="before")
    @classmethod
    def _one_value_or_many(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: [v] if isinstance(v, str) else v for k, v in value.items()}
        return value

    books: Books | None = None
    slot_ownership: SlotOwnership | None = None


class Measure(Model):
    """A neutral fact to record. No thresholds, no judgement (ARCHITECTURE §12)."""

    name: str
    form: Literal[
        "count", "duration", "occupancy", "queue", "count_by_hour", "gap_between_uses", "staffing"
    ]
    point: str | None = None
    path: str | None = None
    from_: str | None = Field(default=None, alias="from")
    to: str | None = None
    place: str | None = None
    role: str | None = None
    #: A filter: ``first_of_day_in_place``, or ``need:<code>=<value>`` (gap 7).
    where: str | None = None

    @model_validator(mode="after")
    def _has_what_its_form_needs(self) -> Measure:
        need = {
            "count": ("point", "path"),
            "duration": ("from_", "to"),
            "occupancy": ("place",),
            "queue": ("role", "place"),
            "count_by_hour": ("point",),
            "gap_between_uses": ("place", "from_", "to"),
            "staffing": ("role",),
        }[self.form]
        present = [f for f in need if getattr(self, f) is not None]
        all_needed = self.form in {"duration", "gap_between_uses", "occupancy", "count_by_hour"}
        if (all_needed and len(present) != len(need)) or not present:
            raise ValueError(f"measure '{self.name}' of form '{self.form}' needs {need}")
        return self


class ConversationEntry(Model):
    """Something staff of this unit can be asked."""

    ask: Literal["availability", "fact", "sign_off", "check"]
    of: tuple[str, ...] = ()
    about: dict[str, str] = Field(default_factory=dict)
    for_: str | None = Field(default=None, alias="for")
    patterns: tuple[str, ...] = ()

    @field_validator("of", mode="before")
    @classmethod
    def _one_or_many(cls, value: Any) -> Any:
        return [value] if isinstance(value, str) else value


class Caseload(Model):
    """Patients a person of a role is responsible for at once, while they hold a place (H31).

    Responsibility is not being busy: a person responsible for four patients is busy with one
    of them at a time. A patient may take one of ``places`` only if someone of ``role`` on shift
    has room for them; a free place nobody has room for is *not staffed*.
    """

    role: str
    #: A ``staffing_limit`` parameter: the most patients one person may be responsible for.
    limit: ParamRef
    #: The kinds of place whose occupants need someone responsible for them.
    places: tuple[str, ...]
    #: For the ``call_in`` shortfall rule: the service asked for cover when staff fall short.
    cover_service: str | None = None
    #: Whether a place kept for someone who has not come counts against the room there is.
    counts_kept: bool = True


class ScoreInterval(Model):
    at_least: float
    every: Ref
    #: Reached by a single part's points instead of the total, at or above this (a "red" part).
    part_at_least: float | None = None


class Due(Model):
    """Work a patient carries while in a unit, due again and again (part 2.5, M8).

    Due ``every`` so long (from ``first`` after the patient's work here begins), or raised by the
    patient at ``rate`` an hour (help asked for). Done by someone of ``who`` for ``how_long``. A
    due not begun within ``lapses_after`` (default: its interval) may lapse — by the upkeep
    behaviour, which drops the least visible first and by default nothing — and a lapse raises
    nothing for staff; the log says ``due_lapsed``. Help asked for and not given within
    ``lapses_after`` is done alone by the patient, logged ``acted_alone``. Either may draw
    ``consequence`` (a share) and log it as ``consequence_is``."""

    due: str
    who: str
    how_long: Ref = "zero"
    every: Ref | None = None
    first: Ref | None = None
    rate: ParamRef | None = None
    lapses_after: Ref | None = None
    #: Higher is more visible: it goes first, and is dropped last.
    visibility: float = 1.0
    only_if: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    consequence: ParamRef | None = None
    consequence_is: str = "consequence"
    #: A named point reached each time it is done.
    point: str | None = None
    #: It observes the patient's level (part 2.5, M9): written by ``documents_as``, and a level
    #: the unit's ``calls`` names calls for a response.
    observes: bool = False
    documents_as: str | None = None
    #: The score its readings are added up into (part 5, H90): written with them, and what the
    #: unit's ``calls`` reads when it names the same score.
    score: str | None = None
    #: Shorter intervals as the last score rises (part 5, H93): each band's ``every`` applies
    #: from the first score at or above its ``at_least``. The highest band reached wins.
    every_by_score: tuple[ScoreInterval, ...] = ()
    #: An exposure one occurrence of which a lapse of this due adds for the patient (part 5):
    #: care missed, which an episode kind may follow.
    exposes_on_lapse: str | None = None

    @model_validator(mode="after")
    def _one_kind(self) -> Due:
        if (self.every is None) == (self.rate is None):
            raise ValueError(f"due '{self.due}' is due every so long or raised at a rate")
        return self

    @field_validator("only_if", mode="before")
    @classmethod
    def _one_value_or_many(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: [v] if isinstance(v, str) else v for k, v in value.items()}
        return value


class PhraseSet(Model):
    """Words of one kind for a concern (part 6, H106). ``weight``: how often this kind is what a
    concern is about; times ``when_it_stands`` while the hidden ``dimension`` named stands at the
    concern's level. With ``needs_background``, only for a patient who has it."""

    phrases: tuple[str, ...] = Field(min_length=1)
    weight: float = Field(1.0, gt=0)
    dimension: str | None = None
    when_it_stands: float = Field(1.0, gt=0)
    needs_background: str | None = None


class Concern(Model):
    """A concern felt short of the calling rule (part 5, H93): at a measurement, with ``share``
    when any hidden dimension stands at or past ``level``, and ``otherwise`` when none does;
    written by ``documents_as`` with one of ``phrases`` (``{phrase}``).

    ``per`` says what a draw belongs to: each ``look``, or the patient's ``shift`` (part 6,
    H106): one judgement a shift, that looking again does not draw again. The two shares are then
    of shifts; ``begins_in_shift`` is the share of concerns that come at some moment of the shift,
    the rest being there as it starts; and a concern is acted on, and written, once a shift."""

    level: float
    share: ParamRef
    otherwise: ParamRef
    phrases: tuple[str, ...] = ()
    documents_as: str | None = None
    per: Literal["look", "shift"] = "look"
    begins_in_shift: ParamRef | None = None
    #: The share of concerns that are written down; none given: every one.
    written: ParamRef | None = None
    #: The share of concerns that ask for the unit's ``review`` (where it has one).
    asks_review: ParamRef | None = None
    #: In place of ``phrases``: words by what the concern is about.
    about: tuple[PhraseSet, ...] = ()

    @model_validator(mode="after")
    def _shift_only(self) -> Concern:
        if self.per == "look" and (self.begins_in_shift or self.written or self.asks_review):
            raise ValueError(
                "begins_in_shift, written and asks_review are for a concern drawn per shift"
            )
        return self


class Review(Model):
    level: float
    service: str
    part_level: float | None = None
    documents_as: str | None = None
    #: As ``Calls.closes_as``.
    closes_as: str | None = None


class Calls(Model):
    """The recorded level that calls for a response in this unit, and who responds (part 2.5,
    M9). Whether the call is made, how soon, and whether a worry without the number counts are the
    calling behaviour's. Unanswered, a consequence is drawn each hour at ``consequence`` times the
    hours waited, logged as ``consequence_is``."""

    level: float
    service: str
    #: A level below ``level`` at which a member of staff may be worried.
    worry_level: float | None = None
    #: The day's hours: outside them it is night, for the calling behaviour.
    day: ParamRef | None = None
    consequence: ParamRef | None = None
    consequence_is: str = "consequence"
    #: The level is a score's total (part 5, H93), not part 2.5's abstract level: the score an
    #: observing due adds up. ``part_level``: a single part's points that call as the total does.
    score: str | None = None
    part_level: float | None = None
    #: A member of staff concerned short of the rule (part 5, H93), which counts as a worry.
    concern: Concern | None = None
    #: A template written when a call is made (part 5, H93): the record shows it at once.
    documents_as: str | None = None
    #: A template written when what was called for is over (part 6), for the case the call was
    #: written about: ``{outcome}`` is ``completed``, ``cancelled`` or ``rejected``, and
    #: ``{answered_case}`` the case that answered.
    closes_as: str | None = None
    #: A lower rung (part 5, H88): a score at or above ``review.level`` (or one part at or above
    #: ``review.part_level``), short of a call, asks for ``review.service`` — the ward's own
    #: doctors, say. Whether and how soon is the calling behaviour's, asked with ``review``.
    review: Review | None = None


class Fact(Model):
    """Something about a patient that becomes true, is recorded, and is known (part 2.5, M5).

    It becomes true when the subject reaches ``becomes_true`` in this unit. It is recorded by a
    step that names it in ``records``, or else by the knowing behaviour, which may delay or omit
    it. Each person knows it only once present when it became true, told, or having read it."""

    fact: str
    becomes_true: PointRef
    #: A template written when it is recorded: what the record then shows.
    documents_as: str | None = None
    #: Whether those doing the step at which it became true know it at once.
    known_by_present: bool = True


class Foretells(Model):
    """A date written each day for when a patient here is expected to leave (part 6, stage C), as
    right as content says it is. It is a guess about the care they came for, not about whether they
    are fit, and nothing in the hospital acts on it."""

    #: An ``hours`` parameter: the time of day it is written is its start.
    at: ParamRef
    #: The share of patients it is written for on a day.
    share: ParamRef
    #: By days still to go, each a table (``0``, ``1``, ``4``: each key stands for that many up to
    #: the next): the share whose date is right; right or a day out.
    exact: ParamRef
    within_a_day: ParamRef
    #: The same: how far beyond two days the rest are out, on average, in days; and the share of
    #: all that are out whose date is too early.
    beyond: ParamRef
    early: ParamRef
    #: Given ``expected_date``.
    documents_as: str


class ResultLimit(Model):
    """The limits a reading of a test is reported against (part 6, stage D): outside ``low`` to
    ``high`` it is flagged, outside the critical pair it is critical."""

    reading: str
    low: float | None = None
    high: float | None = None
    critical_low: float | None = None
    critical_high: float | None = None

    def flag(self, value: float | str) -> str:
        """``LL``, ``L``, ``H``, ``HH``, or nothing, as they are usually written."""
        if isinstance(value, str):
            return ""
        if self.critical_low is not None and value < self.critical_low:
            return "LL"
        if self.critical_high is not None and value > self.critical_high:
            return "HH"
        if self.low is not None and value < self.low:
            return "L"
        if self.high is not None and value > self.high:
            return "H"
        return ""


class TestOccasion(Model):
    """When a set of tests is taken from a patient lying here (part 6, stage D): as a step that
    names it finishes (``Step.asks_tests``), or, with ``at``, each day at a moment within those
    hours."""

    __test__ = False  # not a test of ours, whatever its name begins with

    occasion: str
    #: The readings it gives.
    readings: tuple[str, ...]
    #: The share of patients (each day, for a daily one) it is taken from.
    share: ParamRef
    #: An ``hours`` parameter.
    at: ParamRef | None = None
    #: How long after the step it is asked for.
    after: ParamRef | None = None
    #: It is something to do at a time, held by whoever looks after the patient, and may be lost
    #: when they pass to someone else.
    remembered: bool = False
    asked_as: str | None = None
    back_as: str | None = None


class Tests(Model):
    """Tests taken from the patients of this unit, and who hears of the results (part 6, stage
    D). Off unless a unit has it. What each person does, and how soon, is the ``following_up``
    plug-in's; what a result shows is the patient's state at the moment it was taken."""

    __test__ = False

    occasions: tuple[TestOccasion, ...]
    limits: tuple[ResultLimit, ...]
    #: Work of this unit that takes the specimen: its step has ``collects``.
    taken_by: str
    #: The service that examines it.
    examined_by: str
    #: The role that takes a telephoned result here and tells the one responsible.
    told: str
    #: The role responsible for acting on it.
    acts: str
    #: Work of this unit: seeing a patient's results (its step has ``sees_results``), and giving
    #: what was then ordered (its step has ``treats_result``).
    seen_by: str
    given_by: str
    #: The hours in which results nobody telephoned are looked at; its start is when whoever is
    #: responsible looks at all there are.
    looks: ParamRef
    #: Services someone outside may ask for here: a named person told; and the one a told person
    #: asks for when no result is waiting and the patient's last score calls for it.
    tell_service: str | None = None
    review_service: str | None = None
    #: Occasions a step asks for once a result was acted on.
    again: str | None = None
    #: Templates: telephoned; to be seen, and seen; what the one leaving wrote of a patient.
    telephoned_as: str | None = None
    to_see_as: str | None = None
    seen_as: str | None = None
    lapsed_as: str | None = None
    signed_out_as: str | None = None


class UnitDefinition(Model):
    """A kind of unit, described and not programmed."""

    unit_definition: str
    description: str = ""
    offers: tuple[str, ...] = ()
    places: tuple[PlaceKind, ...] = ()
    roles: tuple[str, ...] = ()
    equipment: tuple[EquipmentKind, ...] = ()
    demand: tuple[Demand, ...] = ()
    #: An ordering rule named from the behaviour vocabulary; staff rules supply it.
    ordering: str = "first_come"
    #: Where a patient waits for a step when they hold no place (H36): waiting-area kinds, in the
    #: order they are used. When all are full they wait where they are, holding nothing.
    waiting: tuple[str, ...] = ()
    #: Who is responsible for how many patients (H31). Without it, nobody is: off by default.
    caseload: tuple[Caseload, ...] = ()
    #: Facts about a patient that become true here (part 2.5, M5).
    facts: tuple[Fact, ...] = ()
    #: Named recurring times (part 2.5, M7).
    timetables: tuple[Timetable, ...] = ()
    #: When patients here are expected to leave, as written down (part 6, stage C).
    foretells: Foretells | None = None
    #: Tests taken from patients here, and who hears of the results (part 6, stage D).
    tests: Tests | None = None
    #: Recurring work each patient here carries (part 2.5, M8).
    dues: tuple[Due, ...] = ()
    #: The level that calls for a response here, and who responds (part 2.5, M9).
    calls: Calls | None = None
    chains: tuple[Chain, ...] = ()
    measures: tuple[Measure, ...] = ()
    conversation: tuple[ConversationEntry, ...] = ()
    #: Documentation templates by name: what is written to the record, as FHIR resources with
    #: placeholders. Each is one resource or a list of them (see ``wardsim_record.templates``).
    templates: dict[str, dict[str, Any] | list[dict[str, Any]]] = Field(default_factory=dict)


# ------------------------------------------------------------------------- hospital


class Shift(Model):
    start: str
    end: str
    #: The days of the week it runs, by the day it starts (part 2.5, M10): ``mon`` … ``sun``.
    #: Empty: every day, as before.
    days: tuple[str, ...] = ()


class UnitInstance(Model):
    """One unit of a hospital: which definition, how large, how staffed."""

    id: str
    definition: str
    #: What a person would call the unit (H29). Written to the record; the engine keeps the id.
    name: str | None = None
    places: dict[str, int] = Field(default_factory=dict)
    #: role -> shift name -> how many people: a number, or a ``staff_count`` parameter
    #: (``param:<name>``) so that a calibration can reach it (part 3, H64).
    staff: dict[str, dict[str, int | ParamRef]] = Field(default_factory=dict)
    equipment: dict[str, int] = Field(default_factory=dict)
    #: Other units this unit's staff of a role may be moved to work in (H32): role -> unit ids.
    may_work_in: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    #: Qualifications held by some of the staff beyond their role (H31): qualification -> role
    #: -> shift -> how many of them (the first that many, by number) hold it.
    qualified: dict[str, dict[str, dict[str, int]]] = Field(default_factory=dict)


class StandIn(Model):
    """A service answered after a drawn time with nothing behind it. Declared, never invented."""

    service: str
    time: ParamRef
    #: A stand-in is always marked not addressable: agents cannot act on a drawn delay.
    addressable: Literal[False] = False
    #: An outside party (part 2.5, M6): the hours it answers in (an ``hours`` parameter), the share
    #: of its answers that are "not yet" (it is asked again after another wait), and how many it
    #: works on at once (the rest wait their turn). Unset, it answers at any hour, at once.
    hours: ParamRef | None = None
    not_yet: ParamRef | None = None
    places: int | None = None


class Escort(Model):
    """Who moves a patient between units (H36): someone of a role from a unit."""

    unit: str
    role: str


class Travel(Model):
    default: ParamRef
    #: Overrides for particular pairs of units: "unit-a|unit-b" -> parameter.
    between: dict[str, ParamRef] = Field(default_factory=dict)
    #: Who goes with a patient moving between units (H36). Without it, nobody: they are simply
    #: on their way. With it, a patient waits for someone free to take them.
    escort: Escort | None = None


class NameLists(Model):
    """Names to draw and combine (H29): given names by administrative sex, and family names.

    Every full name is a given name and a family name put together at random, so none is a real
    person's. ``note`` says where the lists came from.
    """

    note: str
    #: A FHIR ``AdministrativeGender`` code -> given names.
    given: dict[str, tuple[str, ...]]
    family: tuple[str, ...]

    @model_validator(mode="after")
    def _not_empty(self) -> NameLists:
        if not self.family or not any(self.given.values()):
            raise ValueError("name lists need at least one given name and one family name")
        allowed = {"female", "male", "other", "unknown"}
        if set(self.given) - allowed:
            raise ValueError(f"given names are keyed by administrative sex: {sorted(allowed)}")
        return self


class PatientIdentitySpec(Model):
    """How a population's patients are told apart in the record (H29). Nothing of it is held in
    the truth: it is drawn when a patient's registration is written down."""

    names: NameLists
    #: A table parameter: age band (``18-24``, ``85+``) -> share of patients.
    age: ParamRef
    #: A table parameter: administrative sex -> share of patients.
    sex: ParamRef
    #: The record number, as a format string with ``{source}`` (the source's position) and
    #: ``{ordinal}``: unique together.
    record_number: str = "{source:02d}{ordinal:07d}"
    #: A setting parameter: how many years an open-ended age band (``85+``) spans (E11).
    open_band_years: ParamRef | None = None


class Team(Model):
    """A team responsible for patients wherever they lie (part 2.5, M3).

    The team is a unit of the hospital with staff and no places: its people are the team. A
    patient becomes the team's when a request for ``service`` is made for them (and their needs
    match ``only_if``), and stays the team's until ``until`` is delivered, or until they leave.
    Its people do the steps marked ``who_from: team`` for its patients in any unit, travelling
    there first.
    """

    team: str
    service: str
    only_if: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    until: str | None = None
    #: A chain of the team's unit, started for each patient who becomes the team's: when it ends,
    #: the team has taken them up. None: taken up at once.
    take_up: str | None = None
    #: Who acts for the team's patients before they are taken up: the team itself, the unit the
    #: patient is in (``sending``), or nobody — the team's steps wait.
    acting_before: Literal["team", "sending", "nobody"] = "team"
    #: Its people set off only for work that could begin (part 6): not for a step whose hours are
    #: shut, or that waits for the patient to be fit or for something asked for elsewhere. Without
    #: it they go, find it cannot begin, and go again.
    goes_only_to_begin: bool = False
    #: Whether a person who covers another's patients at a change of shift knows them (M5 reads
    #: this; here it is logged).
    cover_knows_patients: bool = True
    #: A template of the team's unit written when the team takes a patient up.
    documents_as: str | None = None
    #: A template of the team's unit written when the patient becomes the team's and nobody has
    #: taken them up yet (part 6, stage D).
    documents_assigned_as: str | None = None
    #: A template of the team's unit written when cover passes a taken-up patient to another of
    #: the team at a change of shift, with ``author`` the person who now has them.
    documents_cover_as: str | None = None
    #: A template of the team's unit written when the team lets a taken-up patient go.
    documents_release_as: str | None = None

    @field_validator("only_if", mode="before")
    @classmethod
    def _one_value_or_many(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: [v] if isinstance(v, str) else v for k, v in value.items()}
        return value


class ScoreBand(Model):
    """Points a part of a score gives (part 5, H90): for a number, the first band it is under
    (``below``; the last band has none); for a reading read as a value, the band naming it."""

    below: float | None = None
    value: str | None = None
    points: float


class ScorePart(Model):
    """One part of a score. Several parts may read the same reading: the first whose conditions
    hold scores it — a patient with ``background``, a panel where each reading in ``when`` reads
    as the value given (a second scale for patients who retain carbon dioxide, on oxygen, say).
    A part with no conditions should come last."""

    reading: str
    bands: tuple[ScoreBand, ...]
    background: str | None = None
    when: dict[str, str] = Field(default_factory=dict)


class Score(Model):
    """A score: a table over readings, added up (part 5, H90). Defined in content as its source
    publishes it, and published with it; the engine only adds."""

    score: str
    description: str = ""
    #: Where the table comes from, and on what terms it is reproduced.
    source: str
    parts: tuple[ScorePart, ...]


class HospitalDefinition(Model):
    hospital: str
    description: str = ""
    #: What a person would call the hospital (H29).
    name: str | None = None
    #: Names for the hospital's staff, drawn per person (H29). Without it the record has none.
    staff_names: NameLists | None = None
    #: Qualifications every holder of a role has (H31): role -> codes.
    role_qualifications: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    #: The service that moves a member of staff to another unit when it is answered (H32). A
    #: request for it names a person and where they are to go, or a unit that needs cover.
    staff_move_service: str | None = None
    #: Why someone may be absent (H32): code -> what the record says.
    absence_reasons: dict[str, str] = Field(default_factory=dict)
    #: Kinds of device this hospital has beyond the shared device library (R1, Q5b), in the same
    #: form as the library's entries.
    device_kinds: tuple[VocabularyEntry, ...] = ()
    shifts: dict[str, Shift] = Field(default_factory=dict)
    units: tuple[UnitInstance, ...]
    stand_ins: tuple[StandIn, ...] = ()
    travel: Travel | None = None
    #: Teams responsible for patients apart from where they lie (part 2.5, M3).
    teams: tuple[Team, ...] = ()
    #: Scores the hospital adds up from readings (part 5, H90).
    scores: tuple[Score, ...] = ()
    #: The states of a free place that the record shows as being got ready (part 6, stage C). With
    #: any named, the record also shows a place kept for someone as empty, which it is.
    getting_ready_states: tuple[str, ...] = ()
    #: By need, the code system its values are written in when the record says which patients a unit
    #: gives a service to (``only_if``), as the service's specialty (0.13.1). A need not here is not
    #: said.
    services_say_who_they_are_for: dict[str, str] = Field(default_factory=dict)


# ----------------------------------------------------------------------- population


class Branch(Model):
    """Services needed only by patients whose need has a given value."""

    need: str
    value: str
    then: tuple[str, ...]


class CourseOverTime(Model):
    """A patient's condition over time, as an abstract level (part 2.5, M9). No physiology: a
    number that holds, or for a ``worsen`` share of patients rises at ``rate`` an hour from
    ``onset`` after they arrive. Held in the truth only; seen only when someone observes it."""

    worsen: ParamRef
    onset: ParamRef
    rate: ParamRef
    start: float = 0.0
    #: Level lost an hour once a response improves it.
    improve_rate: ParamRef | None = None


class ShapeDef(Model):
    """How an episode moves a dimension over its own time (part 5): points of (hours, share of
    its size), straight lines between them. Before the first, nothing; after the last it holds,
    or with ``continues`` goes on at the last piece's slope."""

    shape: str
    description: str = ""
    points: tuple[tuple[float, float], ...]
    continues: bool = False


class Response(Model):
    """How an episode kind responds to an effect (part 5): ``hold`` stands its own time still for
    ``lasts``, then it goes on; ``end`` ends it, its contribution fading over ``fades``."""

    how: Literal["hold", "end"]
    lasts: ParamRef | None = None
    fades: ParamRef | None = None
    #: An ``end`` that may not take (part 5, H88): its chance is ``chance_at_onset`` less
    #: ``chance_lost`` times how far along its shape the episode's own time has run (to the
    #: shape's last point, at most 1), one draw for the patient and the episode. When it does
    #: not take, the episode is held for ``otherwise_lasts`` if given.
    chance_at_onset: ParamRef | None = None
    chance_lost: ParamRef | None = None
    otherwise_lasts: ParamRef | None = None

    @model_validator(mode="after")
    def _says_how_long(self) -> Response:
        if self.how == "hold" and self.lasts is None:
            raise ValueError("a hold says how long it lasts")
        return self


class EpisodeKind(Model):
    """A kind of episode (part 5): what it does to which dimensions, and how it begins.

    ``begins: arrival``: drawn when the patient arrives, for a ``chance`` share of patients on
    ``journeys`` (all, if none are named), from ``onset`` after arrival. ``begins: exposure``: each
    patient has a threshold for it, drawn once by name; the exposure they take (hours while
    exposed, or occurrences added) is reckoned against it at ``hazard`` per unit, and the episode
    begins when it is passed. Either way the same patient has the same luck in two runs, and what
    is done or missed decides whether and when."""

    episode: str
    description: str = ""
    shape: str
    #: dimension -> its size (a drawn number).
    sizes: dict[str, ParamRef]
    #: Hours of real time to one hour of the shape (drawn); 1 if not given.
    pace: ParamRef | None = None
    begins: Literal["arrival", "exposure"] = "arrival"
    journeys: tuple[str, ...] = ()
    chance: ParamRef | None = None
    onset: ParamRef | None = None
    exposure: str | None = None
    hazard: ParamRef | None = None
    #: Background conditions a patient must all have for it to begin at all (part 5, H91).
    needs_background: tuple[str, ...] = ()
    #: ... and of which they must have at least one, if any are named.
    needs_any_background: tuple[str, ...] = ()
    #: need -> the values for which it may begin at all (a disposition, say): what the
    #: population drew; the engine reads it, never decides it. A patient whose journey draws no
    #: value for the need is not held back by it.
    only_if: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    #: background -> a multiplier of its chance or hazard (H91).
    more_likely_with: dict[str, ParamRef] = Field(default_factory=dict)
    #: effect -> how it responds.
    responds: dict[str, Response] = Field(default_factory=dict)

    @field_validator("only_if", mode="before")
    @classmethod
    def _one_value_or_many(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: [v] if isinstance(v, str) else v for k, v in value.items()}
        return value

    @model_validator(mode="after")
    def _begins_somehow(self) -> EpisodeKind:
        if self.begins == "arrival" and (self.chance is None or self.onset is None):
            raise ValueError(f"episode '{self.episode}' begins at arrival: give chance and onset")
        if self.begins == "exposure" and (self.exposure is None or self.hazard is None):
            raise ValueError(f"episode '{self.episode}' begins on exposure: give exposure, hazard")
        return self


class StateConsequence(Model):
    """A dimension left at or beyond ``level`` for ``after`` (part 5, H92): logged as
    ``consequence_is``, and ``asks_for`` asked for the patient — an unplanned move, say. Once per
    stay in each unit it is reckoned in."""

    consequence: str
    dimension: str
    level: float
    after: ParamRef
    asks_for: str | None = None
    consequence_is: str = "consequence"
    #: Other events logged at the same moment, as their own kinds (part 5, decision 423): the
    #: harm assumed beside an unplanned move, say. Each is its own event, not a second move.
    also_is: tuple[str, ...] = ()
    #: need -> a duration parameter drawn when it happens (part 5): what the service asked for
    #: needs to know and the journey never drew — how long an unplanned stay lasts, say.
    draws: dict[str, ParamRef] = Field(default_factory=dict)
    #: background -> the share for whom ``asks_for`` is still asked (part 6): a limit on
    #: treatment, say. For the rest the patient stays, and ``instead`` acts on their state.
    asked_with: dict[str, ParamRef] = Field(default_factory=dict)
    instead: tuple[str, ...] = ()


class ReadingBand(Model):
    """A value a reading may be read as (part 5): the first band whose ``below`` the number is
    under gives ``value``; the last band has no ``below``."""

    below: float | None = None
    value: str


class ReadingDef(Model):
    """What a measurement shows (part 5, H90): the patient's own resting value, drawn once, plus
    a weight times each hidden dimension, plus noise drawn for each measurement, with an
    occasional artefact; kept within ``low`` and ``high`` and rounded to ``precision``. With
    ``bands`` it is read as one of their values (a level of awareness, say) instead of a
    number."""

    reading: str
    description: str = ""
    resting: ParamRef
    #: background -> a shift of the resting value (H91).
    shifts: dict[str, ParamRef] = Field(default_factory=dict)
    #: dimension -> how far one unit of it moves the reading.
    per_dimension: dict[str, ParamRef] = Field(default_factory=dict)
    noise: ParamRef | None = None
    artefact: ParamRef | None = None
    artefact_size: ParamRef | None = None
    low: float | None = None
    high: float | None = None
    precision: float = 1.0
    bands: tuple[ReadingBand, ...] = ()
    #: Shown only by a test (part 6, stage D): never part of what someone at the bedside measures.
    by_test: bool = False


class BackgroundDetail(Model):
    condition: str
    #: A table parameter: detail code -> share, one drawn for a patient with the condition.
    details: ParamRef


class BackgroundMark(Model):
    """Something more that is so of a patient (part 6): a limit on treatment, a target written for
    them. ``share`` may be keyed by age band; ``given`` names a condition they must have. Drawn
    on its own, so it changes nothing else about who the patient is."""

    mark: str
    share: ParamRef
    given: str | None = None


class Backgrounds(Model):
    """Long-term conditions, drawn together by the patient source (part 5, H91). Every number is
    a parameter: ``age_mix`` keyed by journey (``default`` for the rest), a table of age band ->
    share; ``class_shares`` keyed by age band, class -> share; ``tilts`` keyed by journey, class
    -> multiplier; ``within`` keyed by class, condition -> chance; ``odds`` keyed by journey,
    condition -> odds multiplier. ``forced``: journey -> conditions it brings."""

    conditions: tuple[str, ...]
    age_mix: ParamRef
    class_shares: ParamRef
    within: ParamRef
    tilts: ParamRef | None = None
    odds: ParamRef | None = None
    forced: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    then: tuple[BackgroundDetail, ...] = ()
    marks: tuple[BackgroundMark, ...] = ()


class Sign(Model):
    """The limits outside which one reading counts against leaving (part 6)."""

    reading: str
    out_below: float | None = None
    out_from: float | None = None
    #: For a banded reading: any other value is out.
    usual: tuple[str, ...] = ()
    #: background -> a lower limit of its own, for those whose usual reading is lower.
    out_below_with: dict[str, float] = Field(default_factory=dict)

    def out(self, value: float | str, background: tuple[str, ...] = ()) -> bool:
        if isinstance(value, str):
            return bool(self.usual) and value not in self.usual
        own = [v for k, v in self.out_below_with.items() if k in background]
        below = min(own) if own else self.out_below
        return (below is not None and value < below) or (
            self.out_from is not None and value >= self.out_from
        )


class Returns(Model):
    """Who comes back after a stay, beyond those who would have come anyway (part 6)."""

    #: What they ask for when they do, in order.
    services: tuple[str, ...]
    #: ... and for the patients of these journeys, whose own services those are not.
    services_for: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    #: The share who come back by the number of signs out as they left, keyed ``0`` to ``3``.
    by_signs: ParamRef
    after: ParamRef
    #: ... and for each day of the care they came for still to do.
    per_day_of_care_left: ParamRef
    after_care_left: ParamRef
    #: An episode nobody ended brings them back when a dimension reaches this.
    at_level: float
    #: need -> a duration drawn again for the new stay.
    draws: dict[str, ParamRef] = Field(default_factory=dict)


class Leaving(Model):
    """When a patient is fit to go, and who comes back (part 6). None: a stay is over when its
    time is, as before, and nobody comes back."""

    signs: tuple[Sign, ...]
    window: ParamRef
    returns: Returns | None = None


class ClinicalModel(Model):
    """A patient's hidden state and what moves it (part 5). Off unless a population names one."""

    dimensions: tuple[str, ...]
    shapes: tuple[ShapeDef, ...]
    episodes: tuple[EpisodeKind, ...] = ()
    consequences: tuple[StateConsequence, ...] = ()
    readings: tuple[ReadingDef, ...] = ()
    backgrounds: Backgrounds | None = None
    leaving: Leaving | None = None

    @model_validator(mode="after")
    def _names_agree(self) -> ClinicalModel:
        shapes = {s.shape for s in self.shapes}
        for kind in self.episodes:
            if kind.shape not in shapes:
                raise ValueError(f"episode '{kind.episode}' has an unknown shape '{kind.shape}'")
            for dimension in kind.sizes:
                if dimension not in self.dimensions:
                    raise ValueError(f"episode '{kind.episode}' moves unknown '{dimension}'")
        for consequence in self.consequences:
            if consequence.dimension not in self.dimensions:
                raise ValueError(f"consequence '{consequence.consequence}': unknown dimension")
        for reading in self.readings:
            for dimension in reading.per_dimension:
                if dimension not in self.dimensions:
                    raise ValueError(f"reading '{reading.reading}' reads unknown '{dimension}'")
        if self.leaving is not None:
            known = {r.reading for r in self.readings}
            for sign in self.leaving.signs:
                if sign.reading not in known:
                    raise ValueError(f"leaving names unknown reading '{sign.reading}'")
        return self


class Journey(Model):
    """A patient's path as a sequence of services needed. Journeys ask for services, not units."""

    journey: str
    description: str = ""
    #: The share of a source's patients on this journey: a population parameter.
    share: ParamRef
    #: The need that carries acuity, and the parameter with its shares.
    acuity: str | None = None
    acuity_shares: ParamRef | None = None
    #: need -> the parameter holding its shares (for a code) or its distribution (for a duration).
    needs: dict[str, ParamRef] = Field(default_factory=dict)
    services: tuple[str, ...]
    branches: tuple[Branch, ...] = ()
    #: Named points this journey carries, for measures that must mean the same in any hospital.
    points: dict[str, str] = Field(default_factory=dict)
    #: The course of the patient's condition (part 2.5, M9). None: it holds, as before.
    course: CourseOverTime | None = None


class DemandSource(Model):
    """Where patients come from: shape and absolute level. Volume belongs to the population."""

    source: str
    kind: Literal["arrival", "booking"] = "arrival"
    #: The service a patient from this source asks for first.
    service: str
    #: The day's level, for an ``arrival`` source; a booking source fills its sessions instead.
    per_day: ParamRef | None = None
    by_hour: ParamRef | None = None
    by_weekday: ParamRef | None = None
    #: Twelve numbers, January first: each month's volume against the year's monthly mean (H39).
    by_month: ParamRef | None = None
    journeys: tuple[str, ...]
    #: For a ``booking`` source (H43), whose patients fill the sessions of the units that take
    #: bookings for ``service``: how they keep them. A table of minutes early (negative) or late
    #: (positive) against when they were asked to come -> share of patients.
    punctuality: ParamRef | None = None
    #: Shares of booked patients who do not come, and of bookings cancelled on the day.
    no_show: ParamRef | None = None
    cancelled: ParamRef | None = None

    @model_validator(mode="after")
    def _booking_has_sessions(self) -> DemandSource:
        if self.kind == "arrival" and self.per_day is None:
            raise ValueError(f"arrival source '{self.source}' says how many come a day")
        return self


class PopulationDefinition(Model):
    population: str
    description: str = ""
    #: What size of catchment the volumes are written for.
    catchment: str
    sources: tuple[DemandSource, ...]
    journeys: tuple[Journey, ...]
    #: Who the patients are, for the record (H29). Without it the record names nobody.
    identity: PatientIdentitySpec | None = None
    #: A patient's hidden state, its episodes and what follows (part 5). None: off.
    clinical: ClinicalModel | None = None


# ------------------------------------------------------------------ package manifest


class PluginSection(Model):
    #: Registration functions this package's own code offers, as ``module:function``.
    contributes: tuple[str, ...] = ()
    #: plug-in -> the implementation this package binds for a run.
    binds: dict[str, str] = Field(default_factory=dict)


class PackageManifest(Model):
    """What every package declares about itself."""

    id: str
    kind: PackageKind
    #: A human label. The package's identity is its content hash.
    version: str
    description: str = ""
    #: The version of each shared vocabulary this package is written against.
    vocabularies: dict[VocabularyKind, str] = Field(default_factory=dict)
    #: Another package of the same kind this one extends: it states only what differs.
    extends: str | None = None
    plugins: PluginSection = PluginSection()
    #: Made to show something in a short run, busier or sicker than any hospital it was
    #: calibrated to (part 5, H95). A run that uses it says so among its mechanisms, and a judge
    #: takes nothing from it about a real hospital.
    demonstration: bool = False


#: Which plug-ins each kind of package may bind (DEVELOPMENT_PLAN §5.1).
MAY_BIND: dict[PackageKind, frozenset[str]] = {
    PackageKind.BEHAVIOUR: frozenset(
        {
            "staff_rules",
            "response",
            "conversation",
            "documentation",
            "charting",
            "consequences",
            "placement",
            "deferral",
            "knowing",
            "closing",
            "upkeep",
            "calling",
            "attention",
            "work_order",
            "following_up",
        }
    ),
    PackageKind.POPULATION: frozenset(
        {"arrivals", "clinical_course", "identity", "patient_source"}
    ),
    PackageKind.HOSPITAL: frozenset(),
}
#: Bound by the run manifest.
RUN_BINDS = frozenset({"clock_pacing", "access"})


# ---------------------------------------------------------------------- disruptions


class DisruptionEvent(Model):
    #: ``T+3d``, ``T+3d3h``, ``T+{param}h`` from the start of the run, or an ISO date-time.
    at: str
    #: What this event is, in a few words, and more if wanted (H37): the timeline shows them.
    #: Without them the script's own name and description are used.
    name: str | None = None
    description: str | None = None
    #: Changes to the world. Their forms arrive with the disruptions module (H12).
    changes: tuple[dict[str, Any], ...]


class DisruptionScript(Model):
    """Timed changes laid over one run."""

    disruption: str
    description: str = ""
    parameters: dict[str, float] = Field(default_factory=dict)
    events: tuple[DisruptionEvent, ...]


# ------------------------------------------------------------------------ layout (H40)


class GridAt(Model):
    """Where a unit sits on the viewer's board: a cell of a grid, and how many it spans."""

    col: int = Field(ge=1)
    row: int = Field(ge=1)
    width: int = Field(default=1, ge=1)
    height: int = Field(default=1, ge=1)


class LayoutWords(Model):
    """What to call a kind of thing: as a heading, and one of them in a sentence."""

    kind: str
    label: str
    one: str


class LayoutUnit(Model):
    unit: str
    at: GridAt
    #: The words for each kind of place this unit has, in the order to show them.
    places: tuple[LayoutWords, ...] = ()


class LayoutStrip(Model):
    """An overview strip on the viewer's timeline: a level over time for one unit, as a measure
    form computes it."""

    label: str
    unit: str
    form: Literal["occupancy", "queue", "count"]
    place: str | None = None
    role: str | None = None
    point: str | None = None


class ChartSection(Model):
    """A section of a patient's chart, and the FHIR resource types that fall in it."""

    section: str
    label: str
    resources: tuple[str, ...]


class CodeWords(Model):
    """A short name for a code the record writes, for the viewer's labels (0.10.1, decision 439):
    "Respiratory rate" for LOINC 9279-1. Nothing but the viewer reads it, so a run's log and record
    are the same with or without it. The code is one content's templates already write."""

    system: str | None = None
    code: str
    label: str


class Layout(Model):
    """How the viewer draws a hospital (H40; ``VIEWER_DESIGN.md`` §6). Nothing but the viewer
    reads it, and it names nothing the record holds: what a unit or a place is called is in the
    record; this says only how to lay things out and what to call kinds of things."""

    board: tuple[LayoutUnit, ...] = ()
    #: The need whose value colours a patient's token: most urgent first, as the vocabulary has it.
    acuity: str | None = None
    strips: tuple[LayoutStrip, ...] = ()
    chart: tuple[ChartSection, ...] = ()
    #: What to call each kind of device.
    devices: tuple[LayoutWords, ...] = ()
    #: Short names for codes the record writes, for the viewer's labels (0.10.1).
    codes: tuple[CodeWords, ...] = ()


# --------------------------------------------------------------------- run manifest


class PackageSelection(Model):
    id: str
    #: If given, the package's content hash must match it.
    hash: str | None = None


class WarmUp(Model):
    """Start empty and run this long first. A length, never a level of occupancy."""

    length: str


class ClockSection(Model):
    tail_seconds: float = 1.5
    max_hold_seconds: float = 600.0
    quiet_speed: float | None = None
    tail_after_publish: bool = True
    #: Bindings for the two plug-ins a run manifest owns.
    pacing: str = "default"


class MemorySection(Model):
    """How long the engine keeps things it no longer needs in memory (E11). Housekeeping, not
    something the hospital does: nothing in the simulated world changes with it."""

    #: An answered message leaves memory this long after it is answered, such as ``6h``: long
    #: enough for anything reading the live world about it to have done so.
    answered_messages_kept: str = "6h"


class Override(Model):
    """A run manifest's replacement for one parameter's value. Recorded with what it replaced."""

    value: Value | None = None
    by_key: dict[str, Value] | None = None

    @model_validator(mode="after")
    def _says_something(self) -> Override:
        if self.value is None and not self.by_key:
            raise ValueError("an override gives a value or values by key")
        return self


class RunManifest(Model):
    """What you point the simulator at: one of each package, with what luck, for how long."""

    run: str
    description: str = ""
    hospital: PackageSelection
    population: PackageSelection
    behaviour: PackageSelection
    #: Leave out to have a seed drawn and recorded.
    seed: int | None = Field(default=None, ge=0)
    #: How long the run lasts, such as ``28d`` or ``36h``.
    length: str
    #: The calendar moment the run starts at. It sets the weekday phase; it is not cosmetic.
    start: datetime
    disruptions: tuple[str, ...] = ()
    #: A snapshot to start from, or a warm-up to do first. Not both.
    snapshot: str | None = None
    warm_up: WarmUp | None = None
    clock: ClockSection = ClockSection()
    memory: MemorySection = MemorySection()
    access: str = "default"
    #: Parameter overrides by parameter name, recorded with the values they replace.
    overrides: dict[str, Override] = Field(default_factory=dict)
    #: Measures wanted beyond those the unit definitions name.
    measures: tuple[Measure, ...] = ()

    @model_validator(mode="after")
    def _one_way_to_start(self) -> RunManifest:
        if self.snapshot and self.warm_up:
            raise ValueError("a run starts from a snapshot or after a warm-up, not both")
        if self.start.tzinfo is None:
            raise ValueError("the start date-time needs a time zone")
        return self


#: Every model written out as JSON Schema by ``make schema``.
SCHEMA_MODELS: dict[str, type[BaseModel]] = {
    "ContentVocabulary": Vocabulary,
    "ContentPackageManifest": PackageManifest,
    "ContentParameterSet": ParameterSet,
    "ContentUnitDefinition": UnitDefinition,
    "ContentHospitalDefinition": HospitalDefinition,
    "ContentPopulationDefinition": PopulationDefinition,
    "ContentDisruptionScript": DisruptionScript,
    "ContentRunManifest": RunManifest,
    "ContentLayout": Layout,
}
