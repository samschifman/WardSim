# SPDX-License-Identifier: Apache-2.0
"""The simplest possible implementation of each plug-in (ARCHITECTURE §8, the "Default" column).

With every plug-in at its default the whole simulator runs. Richer behaviour — human limits, a
record that lags — arrives as further implementations registered beside these, never as edits to
them, so a run can always be configured either way and the difference measured.
"""

from __future__ import annotations

import math
import re

from wardsim_kernel import Randomness
from wardsim_plugins.interfaces import (
    Arrival,
    Ask,
    CallerView,
    Consequence,
    Course,
    JourneyOption,
    MessageView,
    PersonView,
    RateCurve,
    Reading,
    ReadyStep,
    RecordReader,
    RecordWrite,
    Reply,
    RequestView,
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
        return curve.per_day * day_share * (curve.by_hour[hour] / hour_total) / HOUR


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

        def key(step: ReadyStep) -> tuple[float, float, str]:
            if step.ordering == "urgency_first":
                return (-step.urgency, step.ready_since, step.id)
            if step.ordering == "schedule_order":
                booked = step.booked_start if step.booked_start is not None else math.inf
                return (booked, step.ready_since, step.id)
            if step.ordering == "urgency_then_schedule_order":
                booked = step.booked_start if step.booked_start is not None else math.inf
                return (-step.urgency, booked, step.id)
            return (step.ready_since, 0.0, step.id)

        return min(mine, key=key).id


class DrawnResponse:
    """A delay drawn per person: exponential around a typical time, scaled by their variation."""

    def __init__(self, typical_seconds: float = 300.0) -> None:
        self.typical_seconds = typical_seconds

    def delay(self, person: PersonView, message: MessageView, rng: Randomness) -> float:
        draw = rng.named("response", person.id, message.id)
        return float(draw.exponential(self.typical_seconds)) * max(0.0, person.variation)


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
}


def register_defaults(registry: PluginRegistry) -> None:
    """Register the default implementation of each plug-in."""
    for plugin, implementation in DEFAULTS.items():
        registry.register(plugin, DEFAULT, implementation, origin="wardsim_plugins.defaults")
