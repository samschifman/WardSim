# SPDX-License-Identifier: Apache-2.0
"""The simplest possible implementation of each plug-in (ARCHITECTURE §8, the "Default" column).

With every plug-in at its default the whole simulator runs. Richer behaviour — human limits, a
record that lags — arrives as further implementations registered beside these, never as edits to
them, so a run can always be configured either way and the difference measured.
"""

from __future__ import annotations

import math

from wardsim_kernel import Randomness
from wardsim_plugins.interfaces import (
    Arrival,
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


class ShallowConversation:
    """Deterministic, no model: answer a declared purpose from the person's own state."""

    PURPOSES = ("ask_availability", "ask_fact")

    def reply(self, person: PersonView, message: MessageView) -> Reply:
        if message.purpose == "ask_availability":
            free = person.on_shift and person.attention == "free"
            return Reply(
                understood=True,
                text="I am free." if free else "I am not free at the moment.",
                facts={"available": "yes" if free else "no"},
            )
        if message.purpose == "ask_fact":
            subject, fact = message.about.get("subject", ""), message.about.get("fact", "")
            known = person.knowledge.get(subject, {})
            if fact in known:
                return Reply(
                    understood=True, text=f"{fact}: {known[fact]}", facts={fact: known[fact]}
                )
            return Reply(understood=True, text="I do not know.", facts={})
        return Reply(
            understood=False,
            text="I do not understand. I can answer: " + ", ".join(self.PURPOSES) + ".",
            can_answer=self.PURPOSES,
        )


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
