# SPDX-License-Identifier: Apache-2.0
"""The simplest possible implementation of each plug-in (ARCHITECTURE §8, the "Default" column).

With every plug-in at its default the whole simulator runs. Richer behaviour — human limits, a
record that lags — arrives as further implementations registered beside these, never as edits to
them, so a run can always be configured either way and the difference measured.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date, timedelta

from wardsim_kernel import Randomness
from wardsim_plugins.interfaces import (
    Arrival,
    Ask,
    Background,
    BackgroundRequest,
    CallerView,
    CallView,
    CaseloadAnswer,
    CaseloadView,
    Consequence,
    Course,
    CoverCandidate,
    DeferralAnswer,
    DueView,
    IdentityRequest,
    JourneyOption,
    LendCandidate,
    MessageView,
    MoveAnswer,
    MoveView,
    NameLists,
    ParameterReader,
    PatientIdentity,
    PersonName,
    PersonView,
    PlaceChoiceView,
    PlacementAnswer,
    PlacementOption,
    PlacementView,
    RateCurve,
    Reading,
    ReadyStep,
    RecordReader,
    RecordWrite,
    Reply,
    RequestView,
    ResultView,
    TruthChange,
    WaitContext,
)
from wardsim_plugins.registry import DEFAULT, PluginRegistry

DAY = 86400.0
HOUR = 3600.0


class RateCurveArrivals:
    """Arrivals at a rate that varies by hour and weekday.

    A non-homogeneous Poisson process, drawn by thinning: candidates arrive at the curve's peak
    rate and each is kept with probability (rate now / peak rate). Every candidate is a named
    draw, so the same source gives the same arrivals whatever else is happening.
    """

    def next_arrival(
        self, curve: RateCurve, after: float, ordinal: int, rng: Randomness
    ) -> Arrival | None:
        if curve.per_day <= 0:
            return None
        hour_total = sum(curve.by_hour) or 1.0
        day_total = sum(curve.by_weekday) or 1.0
        # Rate per second in a given hour of a given weekday.
        peak = (
            curve.per_day
            * (max(curve.by_weekday) * 7 / day_total)
            * (max(curve.by_hour) / hour_total)
            * max(curve.by_month or (1.0,))
            / HOUR
        )
        if peak <= 0:
            return None
        t = after
        for attempt in range(100_000):
            step = rng.named("arrivals", curve.source, ordinal, attempt)
            t += float(step.exponential(1.0 / peak))
            if float(step.random()) * peak <= self._rate(curve, t, hour_total, day_total):
                return Arrival(source=curve.source, ordinal=ordinal, at=t)
        return None

    @staticmethod
    def _rate(curve: RateCurve, t: float, hour_total: float, day_total: float) -> float:
        clock = t + curve.start_second_of_day
        day = (curve.start_weekday + int(clock // DAY)) % 7
        hour = int((clock % DAY) // HOUR)
        day_share = curve.by_weekday[day] * 7 / day_total
        month = 1.0
        if curve.start_ordinal > 0 and curve.by_month:
            when = date.fromordinal(curve.start_ordinal + int(clock // DAY))
            month = curve.by_month[when.month - 1]
        return curve.per_day * day_share * (curve.by_hour[hour] / hour_total) * month / HOUR


class ShareDrawnCourse:
    """Draw a journey, an acuity and the needs from the journeys' shares."""

    def draw(self, patient: str, options: list[JourneyOption], rng: Randomness) -> Course:
        if not options:
            raise ValueError("a population offers at least one journey")
        journey = rng.choice(options, [o.share for o in options], "patient", patient, "journey")
        acuity = ""
        if journey.acuity_shares:
            levels = sorted(journey.acuity_shares)
            acuity = rng.choice(
                levels, [journey.acuity_shares[k] for k in levels], "patient", patient, "acuity"
            )
        needs = {}
        for need in sorted(journey.need_shares):
            values = sorted(journey.need_shares[need])
            weights = [journey.need_shares[need][v] for v in values]
            needs[need] = rng.choice(values, weights, "patient", patient, "need", need)
        return Course(journey=journey.journey, acuity=acuity, needs=needs)


class FirstComeByRole:
    """First come, first served, by role — with the ordering rule a unit names honoured.

    A unit definition names an ordering rule from a vocabulary; this default supplies the three
    simplest: ``first_come``, ``urgency_first`` and ``schedule_order``.
    """

    #: A parameter for ``source_order``: the rank of each source (keyed by ``unit``), lowest
    #: first; a source it does not rank comes after those it does.
    SOURCES = "source-order"

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _source_rank(self, source: str) -> float:
        p = self._parameters
        if p is None or not p.has(self.SOURCES) or not _keyed(p, self.SOURCES, source):
            return math.inf
        return p.fixed(self.SOURCES, source)

    def choose(
        self,
        person: PersonView,
        ready: list[ReadyStep],
        now: float,
        record: RecordReader | None = None,
    ) -> str | None:
        if not person.on_shift or person.attention != "free":
            return None
        mine = [s for s in ready if s.role in person.roles]
        if not mine:
            return None

        # One shape of key for every rule, so work under different rules — a step may name its
        # own (H27) — can be weighed against each other: urgency first where the rule uses it,
        # then the rule's own order, then the id.
        def key(step: ReadyStep) -> tuple[float, float, float, str]:
            booked = step.booked_start if step.booked_start is not None else math.inf
            if step.ordering == "urgency_first":
                return (-step.urgency, step.ready_since, 0.0, step.id)
            if step.ordering == "schedule_order":
                return (0.0, booked, step.ready_since, step.id)
            if step.ordering == "urgency_then_schedule_order":
                return (-step.urgency, booked, 0.0, step.id)
            # Part 2.5, M4: whose work, where it came from, whether anyone waits on it.
            if step.ordering == "own_first":
                return (0.0 if step.relation != "other" else 1.0, step.ready_since, 0.0, step.id)
            if step.ordering == "source_order":
                return (self._source_rank(step.source), step.ready_since, 0.0, step.id)
            if step.ordering == "asked_first_then_source":
                # Part 6, stage C: whoever was asked to be put first, then by where they come from.
                asked = 0.0 if step.asked_first else 1.0
                return (asked, self._source_rank(step.source), step.ready_since, step.id)
            if step.ordering == "waited_on_first":
                return (0.0 if step.waited_on else 1.0, step.ready_since, 0.0, step.id)
            return (0.0, step.ready_since, 0.0, step.id)

        # What the work_order plug-in puts first goes first, whatever the rule (part 6).
        return min(mine, key=lambda step: (step.rank, *key(step))).id


def _own_phase(person: str, period: float) -> float:
    """A fixed point in every ``period`` that belongs to this person: when they look up."""
    digest = hashlib.sha256(person.encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64 * period


class HumanLimits:
    """Staff as people rather than ideal workers.

    * **They look at the board now and then**, each at moments of their own, instead of knowing
      the instant something is ready. Work that became ready since their last look waits for the
      next one, so it gathers and is taken in batches.
    * **They are interrupted while they work**: a background rate of interruptions, each costing
      a little time, stretches a step that can be interrupted.

    How often they look, how often they are interrupted and what an interruption costs are
    parameters of the behaviour package, keyed by role where the package says so. Which work is
    taken first, once seen, is the same ordering the simple rules use.
    """

    #: Parameter names, read from the run's parameters if present.
    CHECK = "board-check-interval"
    RATE = "interruptions-per-hour"
    COST = "interruption-cost"

    def __init__(self) -> None:
        self._order = FirstComeByRole()
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters
        self._order.configure(parameters)

    def _number(self, name: str, role: str, *, seconds: bool) -> float:
        parameters = self._parameters
        if parameters is None or not parameters.has(name):
            return 0.0
        read = parameters.fixed_seconds if seconds else parameters.fixed
        return max(0.0, read(name, role))

    def seen_at(self, person: PersonView, step: ReadyStep) -> float:
        """When this person first sees a piece of ready work: the world logs it (H33)."""
        return self._seen_at(person, step)

    def _seen_at(self, person: PersonView, step: ReadyStep) -> float:
        """The first of this person's looks at or after the step became ready."""
        period = self._number(self.CHECK, step.role, seconds=True)
        if period <= 0:
            return step.ready_since
        phase = _own_phase(person.id, period)
        return phase + math.ceil((step.ready_since - phase) / period) * period

    #: These staff go by the board: they do not set off for work the record says is not ready.
    heeds_record = True

    def choose(
        self,
        person: PersonView,
        ready: list[ReadyStep],
        now: float,
        record: RecordReader | None = None,
    ) -> str | None:
        seen = [
            s
            for s in ready
            if s.role in person.roles
            and self._seen_at(person, s) <= now
            and s.record_ready is not False
        ]
        return self._order.choose(person, seen, now, record)

    def next_look(self, person: PersonView, ready: list[ReadyStep], now: float) -> float | None:
        if not person.on_shift or person.attention != "free":
            return None
        later = [self._seen_at(person, s) for s in ready if s.role in person.roles]
        later = [at for at in later if at > now]
        return min(later) if later else None

    def time_taken(
        self, person: PersonView, step_id: str, seconds: float, interruptible: bool, rng: Randomness
    ) -> float:
        role = person.roles[0] if person.roles else ""
        rate = self._number(self.RATE, role, seconds=False)
        cost = self._number(self.COST, role, seconds=True)
        if not interruptible or seconds <= 0 or rate <= 0 or cost <= 0:
            return seconds
        expected = rate * seconds / HOUR
        count = int(rng.named("interruptions", person.id, step_id).poisson(expected))
        return seconds + count * cost


class DrawnResponse:
    """A delay drawn per person: exponential around a typical time, scaled by their variation."""

    def __init__(self, typical_seconds: float = 300.0) -> None:
        self.typical_seconds = typical_seconds

    def delay(self, person: PersonView, message: MessageView, rng: Randomness) -> float:
        draw = rng.named("response", person.id, message.id)
        return float(draw.exponential(self.typical_seconds)) * max(0.0, person.variation)


class InterruptingResponse(DrawnResponse):
    """A delay as the default draws it — and a message asking for a sign-off or a check stops
    the step in hand, if that step can be interrupted (H39). The step keeps its place and its
    progress, and is taken up again."""

    #: Purposes urgent enough to stop what someone is doing.
    URGENT = frozenset({"ask_sign_off", "ask_check"})

    def interrupts(self, person: PersonView, message: MessageView) -> bool:
        return person.attention == "busy" and message.purpose in self.URGENT


class VariableResponse:
    """A reply after a time drawn from the behaviour package's own distribution, scaled by the
    person's variation. Without that parameter it answers as the default does."""

    DELAY = "message-response"

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None
        self._fallback = DrawnResponse()

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def delay(self, person: PersonView, message: MessageView, rng: Randomness) -> float:
        parameters = self._parameters
        if parameters is None or not parameters.has(self.DELAY):
            return self._fallback.delay(person, message, rng)
        role = person.roles[0] if person.roles else None
        drawn = parameters.duration(self.DELAY, "response", person.id, message.id, key=role)
        return drawn * max(0.0, person.variation)


#: Fixed phrasings understood from anyone, whatever unit they work in. Data, not code: a unit
#: definition adds its own beside these.
BUILT_IN_PATTERNS: dict[str, tuple[str, ...]] = {
    "ask_availability": (
        "are you free",
        "are you available",
        "do you have a moment",
        "can you help",
    ),
}

_PLACEHOLDER = re.compile(r"\\\{(\w+)\\\}")


def pattern_regex(pattern: str) -> re.Pattern[str]:
    """A fixed phrasing as a regular expression: ``{subject}`` stands for one word."""
    escaped = re.escape(_normalise(pattern))
    return re.compile(_PLACEHOLDER.sub(lambda m: f"(?P<{m.group(1)}>\\S+)", escaped))


def _normalise(text: str) -> str:
    return " ".join(text.lower().strip().rstrip("?.!").split())


def describe(ask: Ask) -> str:
    """One catalogue entry in words, for the "I can answer" list."""
    if ask.purpose in ("ask_fact", "ask_check") and ask.subject_kind:
        about = f"{ask.subject_kind} {ask.fact}".strip()
        return f"{ask.purpose} about {about}"
    if ask.purpose == "ask_sign_off" and ask.signs_for:
        return f"{ask.purpose} for {ask.signs_for}"
    return ask.purpose


class ShallowConversation:
    """Deterministic, no model: a tree one or two levels deep, answered from the person's own
    state and first-hand knowledge.

    First the purpose: the one declared, or else the one a fixed phrasing matches. Then the
    answer, from what the person knows — which is not necessarily what the record says.
    """

    def can_answer(self, person: PersonView) -> tuple[str, ...]:
        listed = ["ask_availability", *(describe(a) for a in person.asks)]
        if person.knowledge and not any(a.purpose == "ask_fact" for a in person.asks):
            listed.append("ask_fact")
        return tuple(dict.fromkeys(listed))

    def reply(self, person: PersonView, message: MessageView) -> Reply:
        purpose, about = message.purpose, dict(message.about)
        if not purpose:
            purpose, found = self._match(person, message.text)
            about = {**found, **about}
        if purpose == "ask_availability":
            free = person.on_shift and person.attention == "free"
            return Reply(
                understood=True,
                text="I am free." if free else "I am not free at the moment.",
                facts={"available": "yes" if free else "no"},
            )
        mine = [a for a in person.asks if a.purpose == purpose]
        # A fact or a check is answered if the unit's catalogue says so, or if the person simply
        # holds something first-hand about what was asked.
        if purpose == "ask_fact" and (mine or person.knowledge):
            return self._fact(person, mine, about)
        if purpose == "ask_check" and (mine or person.knowledge):
            return self._check(person, about)
        if purpose == "ask_sign_off" and mine:
            wanted = about.get("for", "")
            if any(a.signs_for == wanted for a in mine):
                return Reply(True, f"Signed off: {wanted}.", facts={"signed": "yes", "for": wanted})
            return Reply(True, f"I cannot sign off {wanted or 'that'}.", facts={"signed": "no"})
        can = self.can_answer(person)
        return Reply(
            understood=False,
            text="I do not understand. I can answer: " + ", ".join(can) + ".",
            can_answer=can,
        )

    def _match(self, person: PersonView, text: str) -> tuple[str, dict[str, str]]:
        said = _normalise(text)
        if not said:
            return "", {}
        for purpose, patterns in BUILT_IN_PATTERNS.items():
            if any(pattern_regex(p).fullmatch(said) for p in patterns):
                return purpose, {}
        for ask in person.asks:
            for pattern in ask.patterns:
                found = pattern_regex(pattern).fullmatch(said)
                if found:
                    about = {k: v for k, v in found.groupdict().items() if v}
                    if ask.fact:
                        about.setdefault("fact", ask.fact)
                    if ask.signs_for:
                        about.setdefault("for", ask.signs_for)
                    return ask.purpose, about
        return "", {}

    @staticmethod
    def _subject(person: PersonView, about: dict[str, str]) -> str:
        """The subject as the person knows it: its full id, or the last part of it."""
        named = about.get("subject", "")
        if named in person.knowledge:
            return named
        ending = [s for s in sorted(person.knowledge) if s.lower().endswith("/" + named.lower())]
        return ending[0] if len(ending) == 1 else named

    def _fact(self, person: PersonView, mine: list[Ask], about: dict[str, str]) -> Reply:
        subject = self._subject(person, about)
        known = person.knowledge.get(subject, {})
        fact = about.get("fact") or next((a.fact for a in mine if a.fact in known), "")
        if fact in known:
            return Reply(True, f"{subject}: {fact} is {known[fact]}.", facts={fact: known[fact]})
        return Reply(True, f"I do not know that about {subject or 'it'}.", facts={})

    def _check(self, person: PersonView, about: dict[str, str]) -> Reply:
        subject = self._subject(person, about)
        known = person.knowledge.get(subject, {})
        if not known:
            return Reply(True, f"I cannot check {subject or 'that'}.", facts={})
        listed = ", ".join(f"{k} is {v}" for k, v in sorted(known.items()))
        return Reply(True, f"I checked {subject}: {listed}.", facts=dict(sorted(known.items())))


class AtOnceAndCorrect:
    """Write everything down at once and correctly: the record is always true."""

    def document(self, change: TruthChange, rng: Randomness) -> list[RecordWrite]:
        if not change.template or change.after is None:
            return []
        return [
            RecordWrite(
                template=change.template,
                subject=f"{change.entity_kind}/{change.entity_id}",
                content=dict(change.after),
                delay=0.0,
                author=change.actor,
            )
        ]


class WrittenLate:
    """What is written is correct, but some of it is written late.

    Delay is the first of the four ways a record diverges from the world; a wrong record,
    unrecorded facts and local practice are later work. A share of the changes to things already
    in the record are written after a drawn delay; the rest, and everything new, at once. With
    the share at zero the record is always true.
    """

    SHARE = "record-lag-share"
    LAG = "record-lag"

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None
        self._at_once = AtOnceAndCorrect()

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def document(self, change: TruthChange, rng: Randomness) -> list[RecordWrite]:
        writes = self._at_once.document(change, rng)
        parameters = self._parameters
        if not writes or parameters is None or change.change == "create":
            return writes  # something new is in the record at once; it is changes that lag
        if not parameters.has(self.SHARE) or not parameters.has(self.LAG):
            return writes
        share = parameters.fixed(self.SHARE)
        if share <= 0:
            return writes
        # Named by what changed and what it changed to, never by "the next number".
        said = json.dumps(change.after, sort_keys=True, default=str)
        digest = hashlib.sha256(said.encode()).hexdigest()[:16]
        key = ("documentation", change.entity_kind, change.entity_id, change.template, digest)
        if rng.uniform(*key, "late") >= share:
            return writes
        delay = parameters.duration(self.LAG, *key)
        return [
            RecordWrite(w.template, w.subject, w.content, delay=delay, author=w.author, kind="late")
            for w in writes
        ]


class ImperfectRecord(WrittenLate):
    """A record that is wrong, has gaps, and follows local habit, as well as lagging (H38).

    Only what the truth can check is touched: the simulator's own writes of places, devices,
    staff availability and whether a patient is in — never what a template writes, so who a
    patient is, and every name, is never altered or dropped (rule 4). Each is a scenario setting
    with no claim to realism:

    * ``record-gap-share`` — a change that is never written;
    * ``record-wrong-share`` — a change written with a plausible other value (in use for free,
      absent for present, and so on);
    * ``record-rounds-every`` (keyed by unit) — a unit that writes its changes only at its rounds,
      every so many minutes: a local habit.

    What is left over lags as :class:`WrittenLate` has it.
    """

    GAP = "record-gap-share"
    WRONG = "record-wrong-share"
    ROUNDS = "record-rounds-every"
    #: The fields a plausible wrong value is written into, and what the wrong value is.
    FLIPS = {
        "status": {"held": "free", "free": "held", "absent": "free", "in_care": "departed"},
    }

    def document(self, change: TruthChange, rng: Randomness) -> list[RecordWrite]:
        parameters = self._parameters
        checkable = change.template.startswith("base:") and change.change != "create"
        if parameters is None or not checkable or change.after is None:
            return super().document(change, rng)
        said = json.dumps(change.after, sort_keys=True, default=str)
        digest = hashlib.sha256(said.encode()).hexdigest()[:16]
        key = ("documentation", change.entity_kind, change.entity_id, digest)
        base = AtOnceAndCorrect().document(change, rng)
        if not base:
            return base
        write = base[0]
        if parameters.has(self.GAP) and rng.uniform(*key, "gap") < parameters.fixed(self.GAP):
            return [
                RecordWrite(
                    write.template, write.subject, write.content, author=write.author, kind="gap"
                )
            ]
        if parameters.has(self.WRONG) and rng.uniform(*key, "wrong") < parameters.fixed(self.WRONG):
            content = dict(write.content)
            for field_name, flips in self.FLIPS.items():
                if content.get(field_name) in flips:
                    content[field_name] = flips[content[field_name]]
            if content != write.content:
                return [
                    RecordWrite(
                        write.template, write.subject, content, author=write.author, kind="wrong"
                    )
                ]
        unit = str(change.after.get("unit") or "")
        if parameters.has(self.ROUNDS):
            period = parameters.fixed_seconds(self.ROUNDS, unit or None)
            if period > 0:
                due = math.ceil(change.at / period) * period
                return [
                    RecordWrite(
                        write.template,
                        write.subject,
                        write.content,
                        delay=max(0.0, due - change.at),
                        author=write.author,
                        kind="local-practice",
                    )
                ]
        return super().document(change, rng)


class OperationalOnly:
    """Level A+: a wait leads to its alternative path with the hazard content gives; nothing
    clinical."""

    def consequence(self, wait: WaitContext, rng: Randomness) -> Consequence | None:
        if not wait.alternative or wait.hazard_per_hour <= 0:
            return None
        # The chance of taking the path in the hour that has just been waited.
        chance = 1.0 - math.exp(-wait.hazard_per_hour)
        hour = int(wait.waited // HOUR)
        if rng.uniform("consequence", wait.subject, wait.step, hour) < chance:
            return Consequence(subject=wait.subject, step=wait.step, path=wait.alternative)
        return None


class ChartEverything:
    """Record every reading."""

    def chart(self, readings: list[Reading]) -> list[Reading]:
        return list(readings)


class Jump:
    """Jump between events unless a pace is asked for."""

    def quiet_speed(self, requested: float | None) -> float | None:
        return requested if requested and requested > 0 else None


class IdentityRequired:
    """Anyone with an identity may do anything; how much more is decided later."""

    def allowed(self, caller: CallerView | None, request: RequestView) -> bool:
        return caller is not None and bool(caller.id)


class DrawnIdentity:
    """Who someone is, drawn from what content offers (H29).

    Every value is a named draw keyed on the subject, so the same patient gets the same identity
    in every run of a seed, whenever it is first written down. A sex is drawn by the population's
    shares, a given name from those listed for it and a family name from the family list; an age
    band by its share, then a birth date evenly within the band, counted back from the day they
    arrived. The record number is the content's format filled with the patient's source and
    ordinal, which are unique together.
    """

    def patient(self, request: IdentityRequest, rng: Randomness) -> PatientIdentity:
        who = request.subject
        sexes = sorted(request.sex_shares) or sorted(request.names.given) or ["unknown"]
        weights = [request.sex_shares.get(s, 1.0) for s in sexes]
        sex = str(rng.choice(sexes, weights, "identity", who, "sex"))
        family, given = self._name(request.names, sex, rng, "identity", who)
        if not request.age_shares:
            raise ValueError("the population gives no age bands to draw a birth date from")
        bands = sorted(request.age_shares)
        band = str(
            rng.choice(bands, [request.age_shares[b] for b in bands], "identity", who, "age")
        )
        low, high = self._band(band, request.open_band_years)
        years = low + (high - low) * rng.uniform("identity", who, "age-within-band")
        arrived = date.fromisoformat(request.arrived_on)
        born = arrived - timedelta(days=int(years * 365.2425))
        number = request.record_number.format(source=request.source_index, ordinal=request.ordinal)
        return PatientIdentity(
            family=family, given=given, birth_date=born.isoformat(), sex=sex, record_number=number
        )

    def person(self, person: str, names: NameLists, rng: Randomness) -> PersonName:
        sexes = sorted(names.given) or ["unknown"]
        sex = str(rng.choice(sexes, [1.0] * len(sexes), "identity", person, "sex"))
        family, given = self._name(names, sex, rng, "identity", person)
        return PersonName(family=family, given=given)

    @staticmethod
    def _name(
        names: NameLists, sex: str, rng: Randomness, *key: str
    ) -> tuple[str, tuple[str, ...]]:
        pool = names.given.get(sex) or tuple(n for group in names.given.values() for n in group)
        given = str(rng.choice(list(pool), [1.0] * len(pool), *key, "given")) if pool else ""
        families = list(names.family)
        family = (
            str(rng.choice(families, [1.0] * len(families), *key, "family")) if families else ""
        )
        return family, (given,) if given else ()

    @staticmethod
    def _band(band: str, open_years: float | None) -> tuple[float, float]:
        """``18-24`` -> (18, 25); ``85+`` -> (85, 85 + the span the population gives)."""
        if band.endswith("+"):
            if open_years is None:
                raise ValueError(f"age band '{band}' is open: the population says how long")
            low = float(band[:-1])
            return low, low + open_years
        low_text, _, high_text = band.partition("-")
        return float(low_text), float(high_text) + 1.0


class SpreadCare:
    """When staff fall short, the patients are shared among those left (H31, the default).

    Everyone keeps a carer; people may go over their limit; the unit takes no new patient until
    it is back within it, because nobody has room. When room opens — someone comes on shift —
    patients held over a limit move to whoever has room, latest-placed first.
    """

    over_limit = True

    def assign(self, view: CaseloadView) -> CaseloadAnswer:
        carers = {p: list(cases) for p, cases in sorted(view.carers.items())}
        waiting = list(view.unassigned)
        if not carers:
            return CaseloadAnswer(carers={}, uncovered=tuple(waiting), ask_cover=self._short(view))
        # Rebalance: those over the limit hand their latest patients to anyone with room.
        for person in sorted(carers):
            while len(carers[person]) > view.limit:
                room = self._roomiest(carers, view.limit)
                if room is None:
                    break
                carers[room].append(carers[person].pop())
        uncovered = []
        for case in waiting:
            room = self._roomiest(carers, view.limit)
            if room is not None:
                carers[room].append(case)
            elif self.over_limit:
                least = min(sorted(carers), key=lambda p: len(carers[p]))
                carers[least].append(case)
            else:
                uncovered.append(case)
        return CaseloadAnswer(
            carers={p: tuple(c) for p, c in carers.items()},
            uncovered=tuple(uncovered),
            ask_cover=self._short(view),
        )

    @staticmethod
    def _roomiest(carers: dict[str, list[str]], limit: int) -> str | None:
        with_room = [p for p in sorted(carers) if len(carers[p]) < limit]
        return min(with_room, key=lambda p: len(carers[p])) if with_room else None

    def _short(self, view: CaseloadView) -> int:
        return 0


class LeaveUncovered(SpreadCare):
    """When staff fall short, patients past everyone's limit have nobody responsible (H31).

    The uncovered are recorded as such, and any step for them that needs the role waits.
    """

    over_limit = False


class CallIn(SpreadCare):
    """When staff fall short, the patients are shared as :class:`SpreadCare` shares them, and
    cover is asked for: one person for every ``limit`` patients past the unit's capacity (H31).
    Who answers, and when, is the hospital's content."""

    def _short(self, view: CaseloadView) -> int:
        total = sum(len(c) for c in view.carers.values()) + len(view.unassigned)
        capacity = len(view.carers) * view.limit
        over = max(0, total - capacity)
        return -(-over // view.limit) if view.limit > 0 else 0


class AcceptIfAble:
    """A move is made if the person may work there, is on shift, and is not in the middle of
    something or away (H32, the default). Cover goes to whoever's unit has most room to spare."""

    def decide(self, move: MoveView) -> MoveAnswer:
        if move.from_unit == move.to_unit:
            return MoveAnswer(False, "already-there")
        if not move.allowed:
            return MoveAnswer(False, "not-allowed")
        if not move.on_shift:
            return MoveAnswer(False, "off-shift")
        if move.status != "free":
            return MoveAnswer(False, move.status)
        return MoveAnswer(True, "accepted")

    def cover(self, unit: str, role: str, candidates: list[CoverCandidate]) -> str | None:
        able = [c for c in candidates if c.spare > 0]
        if not able:
            return None
        return min(able, key=lambda c: (-c.spare, c.unit, c.person)).person


class KeepCover(AcceptIfAble):
    """As :class:`AcceptIfAble`, and a unit never gives up someone it would then be short of:
    a move that would leave the unit over its caseload limit is refused (H32)."""

    def decide(self, move: MoveView) -> MoveAnswer:
        answer = super().decide(move)
        if answer.accepted and move.leaves_over > 0:
            return MoveAnswer(False, "would-leave-short")
        return answer


class NeverBorrow:
    """A unit uses only its own devices and waits for one to be free (H34, the default)."""

    def source(self, unit: str, kind: str, candidates: list[LendCandidate]) -> str | None:
        return None


class BorrowFirst:
    """A unit with none of its own free borrows one from another unit that may lend it: the
    first by owning unit and id (H34). Fetching it takes time; it goes back after use."""

    def source(self, unit: str, kind: str, candidates: list[LendCandidate]) -> str | None:
        if not candidates:
            return None
        return min(candidates, key=lambda c: (c.owner, c.item)).item


class NeverOutside:
    """Nobody is placed outside their own service: they wait for a place there (the default)."""

    def place(self, view: PlacementView) -> PlacementAnswer:
        return PlacementAnswer()


class OutsideAfterWait:
    """After a stated wait, a patient is placed in the unit outside their service with the most
    places free (then the first by id). The wait is the parameter ``placement-outside-after``."""

    WAIT = "placement-outside-after"

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _wait(self) -> float:
        p = self._parameters
        return p.fixed_seconds(self.WAIT) if p is not None and p.has(self.WAIT) else 0.0

    def _order(self, options: tuple[PlacementOption, ...]) -> list[PlacementOption]:
        return sorted(options, key=lambda o: (-o.free, o.unit))

    def place(self, view: PlacementView) -> PlacementAnswer:
        wait = self._wait()
        if view.waited < wait:
            return PlacementAnswer(ask_again_in=wait - view.waited)
        ordered = self._order(view.outside)
        if not ordered:
            return PlacementAnswer()
        minutes = round(view.waited / 60)
        return PlacementAnswer(
            unit=ordered[0].unit,
            cause=f"no place on a unit of its service after {minutes} minutes",
        )


class OutsideWhenNone(OutsideAfterWait):
    """A patient is placed outside their service when there is no place for them on a unit of it
    (part 6, stage C): at once, or, while places there are being got ready, after the wait
    ``placement-outside-after``."""

    def place(self, view: PlacementView) -> PlacementAnswer:
        if view.coming and view.waited < self._wait():
            return PlacementAnswer(ask_again_in=self._wait() - view.waited)
        ordered = self._order(view.outside)
        if not ordered:
            return PlacementAnswer()
        return PlacementAnswer(unit=ordered[0].unit, cause="no place on a unit of its service")


class EmptiestUnitFirst:
    """The first place, by id, of the unit with the fewest in use, so the work is shared out."""

    def choose(self, view: PlaceChoiceView) -> str:
        return min(view.options, key=lambda o: (o.in_use, o.unit, o.place)).place


class OutsideByPreference(OutsideAfterWait):
    """As :class:`OutsideAfterWait`, but the units outside are tried in an order of preference: the
    parameter ``placement-outside-order`` (values by unit id, keyed by ``unit``: its rank, lowest
    first). A unit it does not list, and that has no ``default``, is never used."""

    ORDER = "placement-outside-order"

    def _order(self, options: tuple[PlacementOption, ...]) -> list[PlacementOption]:
        p = self._parameters
        if p is None or not p.has(self.ORDER):
            return []
        ranks = {
            o.unit: p.fixed(self.ORDER, o.unit) for o in options if _keyed(p, self.ORDER, o.unit)
        }
        listed = [o for o in options if o.unit in ranks]
        return sorted(listed, key=lambda o: (ranks[o.unit], o.unit))


def _keyed(parameters: ParameterReader, name: str, key: str) -> bool:
    try:
        parameters.fixed(name, key)
    except Exception:  # noqa: BLE001 - a key the table does not hold
        return False
    return True


class TakeEverything:
    """Everyone takes on whatever they choose (the default)."""

    def decide(self, person: PersonView, step: ReadyStep, rng: Randomness) -> DeferralAnswer:
        return DeferralAnswer()


class DeferByRate:
    """Work is put off or declined at rates by whose it is (part 2.5, M4).

    Parameters, keyed by ``relation`` (``own``, ``other``) with a ``default``: ``decline-share`` —
    the chance a person declines; ``put-off-share`` — the chance they put it off; and
    ``put-off-for`` — how long. Each person decides once for each piece of work, by a draw named
    for both, so the same run gives the same answer."""

    DECLINE, PUT_OFF, FOR = "decline-share", "put-off-share", "put-off-for"

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _share(self, name: str, relation: str) -> float:
        p = self._parameters
        if p is None or not p.has(name):
            return 0.0
        return p.fixed(name, relation or "default")

    def decide(self, person: PersonView, step: ReadyStep, rng: Randomness) -> DeferralAnswer:
        if step.relation == "cover" and not step.can_wait:
            return DeferralAnswer()  # covering, they do what cannot wait (M10)
        draw = rng.uniform("deferral", person.id, step.id)
        decline = self._share(self.DECLINE, step.relation)
        if draw < decline:
            return DeferralAnswer(declined=True, reason=f"declined: {step.relation or 'work'}")
        put_off = self._share(self.PUT_OFF, step.relation)
        if draw < decline + put_off and self._parameters is not None:
            seconds = self._parameters.duration(self.FOR, person.id, step.id, key=step.relation)
            if seconds > 0:
                return DeferralAnswer(
                    put_off_for=seconds, reason=f"put off: {step.relation or 'work'}"
                )
        return DeferralAnswer()


class KnownAtOnce:
    """Facts are recorded and read at once, everything passes when work changes hands, a sender
    knows who is responsible, and everyone acts on what they are sent (the default)."""

    def recorded_after(self, fact: str, subject: str, rng: Randomness) -> float | None:
        return 0.0

    def read_after(
        self, person: PersonView, fact: str, subject: str, rng: Randomness
    ) -> float | None:
        return 0.0

    def passes(
        self, fact: str, subject: str, giver: str, taker: str, how: str, rng: Randomness
    ) -> bool:
        return True

    def believed(
        self, actual: str, previous: tuple[str, ...], subject: str, rng: Randomness
    ) -> str:
        return actual

    def acts(self, person: PersonView, recipients: int, subject: str, rng: Randomness) -> bool:
        return True

    def misaddressed(self, person: PersonView, status: str) -> str:
        return "wait"


class KnownImperfectly(KnownAtOnce):
    """Facts are recorded late or never, read late, lost at handover, sent to whoever the rota
    last said, and acted on less when sent to several (part 2.5, M5). Parameters, each optional:

    * ``fact-record-share`` — the share of facts recorded at all; ``fact-record-delay`` — when;
    * ``fact-read-delay`` — how long after recording a person who needs it reads it;
    * ``handover-pass-share`` — the chance a fact passes, keyed by ``how`` (``handover``,
      ``cover``, ``mid_task``) with a ``default``;
    * ``rota-stale-share`` — the chance a sender believes the previous holder is responsible;
    * ``shared-act-share`` — the chance each of several recipients acts, against 1 for one;
    * ``misaddressed-forward`` (1: forwarded) or ``misaddressed-lost`` (1: lost); otherwise work
      for someone away waits for them.
    """

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _value(self, name: str, default: float, key: str | None = None) -> float:
        p = self._parameters
        if p is None or not p.has(name):
            return default
        return p.fixed(name, key)

    def recorded_after(self, fact: str, subject: str, rng: Randomness) -> float | None:
        share = self._value("fact-record-share", 1.0)
        if rng.uniform("fact-recorded", fact, subject) >= share:
            return None
        p = self._parameters
        if p is None or not p.has("fact-record-delay"):
            return 0.0
        return p.duration("fact-record-delay", fact, subject)

    def read_after(
        self, person: PersonView, fact: str, subject: str, rng: Randomness
    ) -> float | None:
        p = self._parameters
        if p is None or not p.has("fact-read-delay"):
            return 0.0
        return p.duration("fact-read-delay", person.id, fact, subject)

    def passes(
        self, fact: str, subject: str, giver: str, taker: str, how: str, rng: Randomness
    ) -> bool:
        share = self._value("handover-pass-share", 1.0, how)
        return rng.uniform("passes", fact, subject, giver, taker) < share

    def believed(
        self, actual: str, previous: tuple[str, ...], subject: str, rng: Randomness
    ) -> str:
        if previous and rng.uniform("believed", actual, subject) < self._value(
            "rota-stale-share", 0.0
        ):
            return previous[0]
        return actual

    def acts(self, person: PersonView, recipients: int, subject: str, rng: Randomness) -> bool:
        if recipients <= 1:
            return True
        return rng.uniform("acts", person.id, subject) < self._value("shared-act-share", 1.0)

    def misaddressed(self, person: PersonView, status: str) -> str:
        if self._value("misaddressed-lost", 0.0) >= 1:
            return "lost"
        if self._value("misaddressed-forward", 0.0) >= 1:
            return "forward"
        return "wait"


class CloseWhatIsSeen:
    """Whoever comes across an open intention acts on it; what is sent arrives (the default)."""

    def closes(
        self, person: PersonView, intention: str, becomes: str, how: str, rng: Randomness
    ) -> bool:
        return True

    def received(self, document: str, subject: str, rng: Randomness) -> bool:
        return True


class CloseByRate:
    """Intentions come across are closed at a rate, and documents sent arrive at a rate (part 2.5,
    M6): ``intention-close-share`` keyed by ``becomes`` (``line``, ``message``) with a
    ``default``, and ``document-received-share``. Each draw is named for who and what."""

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _share(self, name: str, key: str | None = None) -> float:
        p = self._parameters
        if p is None or not p.has(name):
            return 1.0
        return p.fixed(name, key)

    def closes(
        self, person: PersonView, intention: str, becomes: str, how: str, rng: Randomness
    ) -> bool:
        draw = rng.uniform("closes", person.id, intention)
        return draw < self._share("intention-close-share", becomes)

    def received(self, document: str, subject: str, rng: Randomness) -> bool:
        return rng.uniform("received", document, subject) < self._share("document-received-share")


class KeepEverything:
    """Nothing is dropped, every move is written down, and a patient's things go with them."""

    def lapses(self, due: DueView) -> bool:
        return False

    def missed(self, due: DueView, rng: Randomness) -> bool:
        return False

    def location_recorded(self, device: str, rng: Randomness) -> bool:
        return True

    def follows(self, thing: str, subject: str, rng: Randomness) -> str:
        return "now"


class LeastVisibleFirst(KeepEverything):
    """Under load the least visible dues are dropped first; device moves and patients' things go
    astray at rates (part 2.5, M8). Parameters, each optional:

    * ``due-lapse-load`` — the work waiting for each person of the role above which a due not
      begun in time is dropped, if no due waiting for that role is less visible (default 1);
    * ``due-missed-share`` — keyed by ``when`` (``day``, ``night``): the chance a due is not
      done at all as it falls due (part 5; default none missed). One draw for the patient, the
      due and the moment;
    * ``location-recorded-share`` — the share of device moves written down (default 1);
    * ``thing-follows-share`` — the share of a patient's things that go with them at once, and
      ``thing-late-share`` the share that follow later; the rest wait to be asked for.
    """

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _value(self, name: str, default: float) -> float:
        p = self._parameters
        return p.fixed(name) if p is not None and p.has(name) else default

    def lapses(self, due: DueView) -> bool:
        return due.load > self._value("due-lapse-load", 1.0) and (
            due.visibility <= due.least_waiting
        )

    def missed(self, due: DueView, rng: Randomness) -> bool:
        p = self._parameters
        if p is None or not p.has("due-missed-share"):
            return False
        share = p.fixed("due-missed-share", "night" if due.night else "day")
        return rng.uniform("due-missed", due.subject, due.due, due.moment) < share

    def location_recorded(self, device: str, rng: Randomness) -> bool:
        share = self._value("location-recorded-share", 1.0)
        return rng.uniform("location", device) < share

    def follows(self, thing: str, subject: str, rng: Randomness) -> str:
        draw = rng.uniform("follows", thing, subject)
        now = self._value("thing-follows-share", 1.0)
        if draw < now:
            return "now"
        return "late" if draw < now + self._value("thing-late-share", 0.0) else "asked"


class CallAtOnce:
    """A recorded level that calls for a response is called at once, and so is a review a lower
    rung asks for (part 5); a worry is not (default)."""

    def call(self, person: PersonView | None, view: CallView, rng: Randomness) -> float | None:
        return 0.0 if view.why in ("number", "review") else None


class CallByRate:
    """Calls missed, late, and made on a worry, at rates (part 2.5, M9). Parameters, each keyed by
    ``when`` (``day``, ``night``) with a ``default``, each optional: ``call-miss-share`` (calls not
    made), ``call-delay`` (how long until one is made), ``worry-counts-share`` (a worry without
    the number that is acted on). Each draw is named for the patient, the unit, the level and
    the reason — not the moment: a call missed at a level stays missed at that level until the
    level changes, as the sources count it (per patient meeting the criteria and never called,
    ``p5_criteria_met_never_called``; review of part 5, decision 432)."""

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _share(self, name: str, when: str, default: float) -> float:
        p = self._parameters
        return p.fixed(name, when) if p is not None and p.has(name) else default

    def call(self, person: PersonView | None, view: CallView, rng: Randomness) -> float | None:
        when = "night" if view.night else "day"
        level = int(round(view.level * 1000))
        draw = rng.uniform("call", view.subject, view.unit, level, view.why)
        if view.why == "review":
            # A review by the patient's own doctors (part 5): its own shares and delay.
            if draw < self._share("review-miss-share", when, 0.0):
                return None
            p = self._parameters
            if p is None or not p.has("review-delay"):
                return 0.0
            return p.duration("review-delay", view.subject, level, "review", key=when)
        if view.why == "worry":
            if draw >= self._share("worry-counts-share", when, 0.0):
                return None
        elif draw < self._share("call-miss-share", when, 0.0):
            return None
        p = self._parameters
        if p is None or not p.has("call-delay"):
            return 0.0
        return p.duration("call-delay", view.subject, level, view.why, key=when)


class TellingIsFree:
    """Being told something costs nothing and is always acted on (the default)."""

    def read_time(self, person: PersonView, direct: bool, rng: Randomness) -> float:
        return 0.0

    def slowing(self, person: PersonView, load: int) -> float:
        return 1.0

    def acts(
        self,
        person: PersonView,
        load: int,
        recipients: int,
        direct: bool,
        about: str,
        rng: Randomness,
    ) -> bool:
        return True

    def window(self) -> float:
        return 3600.0


class TellingCosts:
    """Messages take time, load slows work, and what is sent is acted on less under load and when
    sent to several (part 2.5, M11). Parameters, each optional:

    * ``message-read-time`` and ``direct-contact-time`` — time for one of each;
    * ``load-window`` — how far back load is counted (default an hour);
    * ``load-threshold`` and ``load-slowing`` — above the threshold, each message or interruption
      in the window makes a step that much longer, as a fraction;
    * ``act-share`` keyed by ``how`` (``message``, ``direct``) — the chance of acting; and
      ``load-act-drop`` — taken off it for each above the threshold, and ``shared-act-factor``
      for each recipient beyond one.
    """

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _value(self, name: str, default: float, key: str | None = None) -> float:
        p = self._parameters
        return p.fixed(name, key) if p is not None and p.has(name) else default

    def read_time(self, person: PersonView, direct: bool, rng: Randomness) -> float:
        name = "direct-contact-time" if direct else "message-read-time"
        p = self._parameters
        return p.duration(name, person.id) if p is not None and p.has(name) else 0.0

    def slowing(self, person: PersonView, load: int) -> float:
        over = max(0, load - int(self._value("load-threshold", 0.0)))
        return 1.0 + over * self._value("load-slowing", 0.0)

    def acts(
        self,
        person: PersonView,
        load: int,
        recipients: int,
        direct: bool,
        about: str,
        rng: Randomness,
    ) -> bool:
        how = "direct" if direct else "message"
        share = self._value("act-share", 1.0, how)
        over = max(0, load - int(self._value("load-threshold", 0.0)))
        share -= over * self._value("load-act-drop", 0.0)
        share *= self._value("shared-act-factor", 1.0) ** max(0, recipients - 1)
        return rng.uniform("attention", person.id, about, recipients, how) < share

    def window(self) -> float:
        p = self._parameters
        return p.fixed_seconds("load-window") if p is not None and p.has("load-window") else 3600.0


class DrawnBackground:
    """Long-term conditions drawn together (part 5, H91): an age band for the journey; a class
    from the band's shares times the journey's tilts, weighed by how likely each class makes any
    condition the journey brings; each condition within the class, its odds moved by the
    journey's multiplier; the conditions the journey brings, always; and one detail of each
    condition that has them. Every draw is named for the subject."""

    def background(self, request: BackgroundRequest, rng: Randomness) -> Background:
        who = request.subject
        bands = sorted(request.age_mix)
        band = str(rng.choice(bands, [request.age_mix[b] for b in bands], "background", who, "age"))
        shares = request.class_shares.get(band) or {}
        classes = sorted(shares)
        weights = []
        for name in classes:
            weight = shares[name] * request.tilts.get(name, 1.0)
            for condition in request.forced:
                weight *= request.within.get(name, {}).get(condition, 0.0)
            weights.append(weight)
        if not classes or sum(weights) <= 0:
            weights = [shares.get(c, 1.0) for c in classes] or [1.0]
            classes = classes or [""]
        chosen = str(rng.choice(classes, weights, "background", who, "class"))
        have = set(request.forced)
        for condition, chance in sorted(request.within.get(chosen, {}).items()):
            multiplier = request.odds.get(condition, 1.0)
            if multiplier != 1.0 and 0.0 < chance < 1.0:
                odds = chance / (1.0 - chance) * multiplier
                chance = odds / (1.0 + odds)
            if rng.uniform("background", who, "has", condition) < chance:
                have.add(condition)
        for condition in sorted(have):
            details = request.details.get(condition)
            if details:
                keys = sorted(details)
                picked = rng.choice(
                    keys, [details[k] for k in keys], "background", who, "detail", condition
                )
                have.add(str(picked))
        return Background(band, tuple(sorted(have)))


class AllAlike:
    """No work goes ahead of the rest but by the unit's own rule (the default)."""

    def rank(self, step: ReadyStep) -> float:
        return 0.0


class PressingFirst(AllAlike):
    """Pressing work first (part 6, stage D). ``work-rank``, keyed by service, or by how pressing
    the work is, which counts before the service; ``default`` for the rest. Lower goes first."""

    RANK = "work-rank"

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def rank(self, step: ReadyStep) -> float:
        p = self._parameters
        if p is None or not p.has(self.RANK):
            return 0.0
        for key in (step.pressing, step.service):
            if key and _keyed(p, self.RANK, key):
                return p.fixed(self.RANK, key)
        return p.fixed(self.RANK, "default")


class FollowedUpAtOnce:
    """Every result is told, seen and acted on at once, and nothing is missed (the default)."""

    def telephoned_after(self, result: ResultView, rng: Randomness) -> float | None:
        return 0.0

    def passed_on_after(self, result: ResultView, rng: Randomness) -> float:
        return 0.0

    def directly(self, result: ResultView) -> bool:
        return False

    def answered_after(self, result: ResultView, rng: Randomness) -> float:
        return 0.0

    def heeds(self, person: PersonView, result: ResultView, direct: bool, rng: Randomness) -> bool:
        return True

    def again_after(self, result: ResultView, rng: Randomness) -> float | None:
        return None

    def looked_at_after(self, result: ResultView, rng: Randomness) -> float | None:
        return 0.0

    def found(self, result: ResultView, day: int, rng: Randomness) -> bool:
        return True

    def acts(self, result: ResultView, rng: Randomness) -> bool:
        return result.trouble or result.critical

    def answers_instead(self, subject: str, moment: int, rng: Randomness) -> bool:
        return False

    def seen_within(self) -> float:
        return 0.0


class FollowedUpByRate(FollowedUpAtOnce):
    """Results told, answered, looked at and acted on in time and at rates (part 6, stage D).
    Parameters, each optional and otherwise as the default:

    * ``result-telephone-delay``, ``result-pass-on-delay``, ``result-answer-delay``,
      ``result-look-delay`` — drawn times;
    * ``result-heed-share`` keyed by ``how`` (``message``, ``direct``);
    * ``result-tell-again-delay``, and ``result-tell-most``: how many times they are told at most;
      from ``result-direct-from`` tellings on they are spoken to;
    * ``result-found-share`` — a day's look finds an unseen one;
    * ``result-act-share`` keyed by ``what`` (``trouble``, ``critical``, ``flagged``): something
      wrong now; a critical one with nothing wrong now; and any other;
    * ``review-answer-share`` and ``review-seen-within``."""

    def __init__(self) -> None:
        self._parameters: ParameterReader | None = None

    def configure(self, parameters: ParameterReader) -> None:
        self._parameters = parameters

    def _value(self, name: str, default: float, key: str | None = None) -> float:
        p = self._parameters
        return p.fixed(name, key) if p is not None and p.has(name) else default

    def _time(self, name: str, *draw: str | int) -> float:
        p = self._parameters
        return max(0.0, p.duration(name, *draw)) if p is not None and p.has(name) else 0.0

    def telephoned_after(self, result: ResultView, rng: Randomness) -> float | None:
        return self._time("result-telephone-delay", result.id)

    def passed_on_after(self, result: ResultView, rng: Randomness) -> float:
        return self._time("result-pass-on-delay", result.id, result.told)

    def directly(self, result: ResultView) -> bool:
        return result.told >= self._value("result-direct-from", math.inf)

    def answered_after(self, result: ResultView, rng: Randomness) -> float:
        return self._time("result-answer-delay", result.id, result.told)

    def heeds(self, person: PersonView, result: ResultView, direct: bool, rng: Randomness) -> bool:
        share = self._value("result-heed-share", 1.0, "direct" if direct else "message")
        return rng.uniform("result-heeded", result.id, result.told, person.id) < share

    def again_after(self, result: ResultView, rng: Randomness) -> float | None:
        if result.told >= self._value("result-tell-most", 1.0):
            return None
        return self._time("result-tell-again-delay", result.id, result.told)

    def looked_at_after(self, result: ResultView, rng: Randomness) -> float | None:
        return self._time("result-look-delay", result.id)

    def found(self, result: ResultView, day: int, rng: Randomness) -> bool:
        return rng.uniform("result-found", result.id, day) < self._value("result-found-share", 1.0)

    def acts(self, result: ResultView, rng: Randomness) -> bool:
        what = "trouble" if result.trouble else "critical" if result.critical else "flagged"
        default = 0.0 if what == "flagged" else 1.0
        return rng.uniform("result-acted", result.id) < self._value(
            "result-act-share", default, what
        )

    def answers_instead(self, subject: str, moment: int, rng: Randomness) -> bool:
        share = self._value("review-answer-share", 0.0)
        return rng.uniform("review-answered", subject, moment) < share

    def seen_within(self) -> float:
        p = self._parameters
        name = "review-seen-within"
        return p.fixed_seconds(name) if p is not None and p.has(name) else 0.0


DEFAULTS = {
    "arrivals": RateCurveArrivals,
    "clinical_course": ShareDrawnCourse,
    "staff_rules": FirstComeByRole,
    "response": DrawnResponse,
    "conversation": ShallowConversation,
    "documentation": AtOnceAndCorrect,
    "consequences": OperationalOnly,
    "charting": ChartEverything,
    "clock_pacing": Jump,
    "access": IdentityRequired,
    "identity": DrawnIdentity,
    "shortfall": SpreadCare,
    "staff_move": AcceptIfAble,
    "lending": NeverBorrow,
    "placement": NeverOutside,
    "place_choice": EmptiestUnitFirst,
    "deferral": TakeEverything,
    "knowing": KnownAtOnce,
    "closing": CloseWhatIsSeen,
    "upkeep": KeepEverything,
    "calling": CallAtOnce,
    "attention": TellingIsFree,
    "patient_source": DrawnBackground,
    "work_order": AllAlike,
    "following_up": FollowedUpAtOnce,
}


def register_defaults(registry: PluginRegistry) -> None:
    """Register the default implementation of each plug-in."""
    for plugin, implementation in DEFAULTS.items():
        registry.register(plugin, DEFAULT, implementation, origin="wardsim_plugins.defaults")
    # Second implementations a behaviour package may bind by name.
    registry.register("staff_rules", "human_limits", HumanLimits, origin="wardsim_plugins.defaults")
    registry.register("response", "variable", VariableResponse, origin="wardsim_plugins.defaults")
    registry.register(
        "response", "interrupting", InterruptingResponse, origin="wardsim_plugins.defaults"
    )
    registry.register(
        "documentation", "written_late", WrittenLate, origin="wardsim_plugins.defaults"
    )
    registry.register(
        "documentation", "imperfect", ImperfectRecord, origin="wardsim_plugins.defaults"
    )
    registry.register("shortfall", "uncovered", LeaveUncovered, origin="wardsim_plugins.defaults")
    registry.register("shortfall", "call_in", CallIn, origin="wardsim_plugins.defaults")
    registry.register("staff_move", "keep_cover", KeepCover, origin="wardsim_plugins.defaults")
    registry.register("lending", "borrow", BorrowFirst, origin="wardsim_plugins.defaults")
    registry.register(
        "placement", "after_wait", OutsideAfterWait, origin="wardsim_plugins.defaults"
    )
    registry.register(
        "placement", "preference", OutsideByPreference, origin="wardsim_plugins.defaults"
    )
    registry.register("placement", "when_none", OutsideWhenNone, origin="wardsim_plugins.defaults")
    registry.register("deferral", "by_rate", DeferByRate, origin="wardsim_plugins.defaults")
    registry.register("knowing", "imperfect", KnownImperfectly, origin="wardsim_plugins.defaults")
    registry.register("closing", "by_rate", CloseByRate, origin="wardsim_plugins.defaults")
    registry.register(
        "upkeep", "least_visible", LeastVisibleFirst, origin="wardsim_plugins.defaults"
    )
    registry.register("calling", "by_rate", CallByRate, origin="wardsim_plugins.defaults")
    registry.register("attention", "costly", TellingCosts, origin="wardsim_plugins.defaults")
    registry.register(
        "work_order", "pressing_first", PressingFirst, origin="wardsim_plugins.defaults"
    )
    registry.register(
        "following_up", "by_rate", FollowedUpByRate, origin="wardsim_plugins.defaults"
    )
