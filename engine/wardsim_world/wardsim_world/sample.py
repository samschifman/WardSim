# SPDX-License-Identifier: Apache-2.0
"""A population sample (part 3, H69): the patients a population would bring, with no hospital.

It uses the same named random draws a run uses, so a sample **predicts a run**: for the same
population, calendar start and seed, every arrival of an arriving source in a run with no
disruption is in the sample with the same time and the same patient; and the booking with ordinal
*k* in a run has the characteristics of booking *k* here. For sources that **arrive**, each
arrival has its time (which depends on the calendar start through the hour, weekday and month
curves). For sources that are **booked** — whose volume is the hospital's rooms and sessions — a
stated number of bookings is drawn, by ordinal, with no times, and whether each is kept.

Nothing of a hospital is named or needed. Every number comes from the population's parameters.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from wardsim_content.loader import Package
from wardsim_content.schema import Parameter
from wardsim_plugins.interfaces import JourneyOption, RateCurve

from wardsim_kernel import Randomness
from wardsim_plugins import PluginSet
from wardsim_world.parameters import Parameters

DAY = 86400.0


class Sampler:
    """Draws patients of one population exactly as a run's world does."""

    def __init__(
        self,
        population: Package,
        parameters: dict[str, Parameter],
        plugins: PluginSet,
        seed: int,
        start: datetime,
    ) -> None:
        if population.population is None:
            raise ValueError(f"package '{population.id}' is not a population")
        self.definition = population.population
        self.rng = Randomness(seed)
        self.params = Parameters(parameters, self.rng)
        self.plugins = plugins
        self.start = start

    # ------------------------------------------------------------------ arrivals

    def arrivals(self, source_id: str, days: float) -> list[dict[str, Any]]:
        source = self._source(source_id)
        assert source.per_day is not None
        curve = RateCurve(
            source=source_id,
            per_day=self.params.fixed(source.per_day[6:]),
            by_hour=self.params.curve(source.by_hour[6:], 24) if source.by_hour else (1.0,) * 24,
            by_weekday=(
                self.params.curve(source.by_weekday[6:], 7) if source.by_weekday else (1.0,) * 7
            ),
            start_weekday=self.start.weekday(),
            start_second_of_day=self.start.hour * 3600.0
            + self.start.minute * 60.0
            + self.start.second,
            by_month=(
                self.params.curve(source.by_month[6:], 12) if source.by_month else (1.0,) * 12
            ),
            start_ordinal=self.start.date().toordinal(),
        )
        found: list[dict[str, Any]] = []
        after, ordinal = 0.0, 0
        horizon = days * DAY
        while True:
            arrival = self.plugins.arrivals.next_arrival(curve, after, ordinal, self.rng)
            if arrival is None or arrival.at > horizon:
                return found
            patient = self.patient(source_id, ordinal)
            found.append({"source": source_id, "ordinal": ordinal, "at": arrival.at,
                          "patient": patient})  # fmt: skip
            after, ordinal = arrival.at, ordinal + 1

    # ------------------------------------------------------------------ bookings

    def bookings(self, source_id: str, count: int) -> list[dict[str, Any]]:
        source = self._source(source_id)
        found = []
        for ordinal in range(count):
            subject = f"{self.definition.population}/{source_id}/{ordinal}"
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
            found.append(
                {
                    "source": source_id,
                    "ordinal": ordinal,
                    "kept": not (no_show or cancelled),
                    "noShow": no_show,
                    "cancelled": cancelled,
                    "patient": self.patient(source_id, ordinal),
                }
            )
        return found

    # ------------------------------------------------------------------- a patient

    def patient(self, source_id: str, ordinal: int) -> dict[str, Any]:
        """A patient's drawn course: journey, acuity, needs, services, durations and the course
        of their condition, as ``World.admit`` draws them."""
        source = self._source(source_id)
        patient_id = f"{self.definition.population}/{source_id}/{ordinal}"
        journeys = [j for j in self.definition.journeys if j.journey in source.journeys]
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
        course = self.plugins.clinical_course.draw(patient_id, options, self.rng)
        journey = next(j for j in journeys if j.journey == course.journey)
        durations: dict[str, float] = {}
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
            if drawn.table is not None or drawn.curve is not None:
                continue
            durations[need] = self.params.duration(ref[6:], "course", patient_id, need, key=key)
        services = list(journey.services)
        for branch in journey.branches:
            value = (
                course.acuity if branch.need == journey.acuity else course.needs.get(branch.need)
            )
            if value == branch.value:
                services.extend(branch.then)
        found: dict[str, Any] = {
            "id": patient_id,
            "journey": course.journey,
            "acuity": course.acuity,
            "needs": dict(sorted(course.needs.items())),
            "services": services,
            "durations": dict(sorted(durations.items())),
        }
        spec = journey.course
        if spec is not None:
            worsens = self.rng.uniform("course", patient_id, "worsens") < self.params.fixed(
                spec.worsen[6:]
            )
            over: dict[str, float] = {"worsens": 1.0 if worsens else 0.0}
            if worsens:
                over["onset"] = self.params.duration(spec.onset[6:], "course", patient_id, "onset")
                over["rate"] = self.params.fixed(spec.rate[6:])
            found["course"] = over
        return found

    def _source(self, source_id: str) -> Any:
        for source in self.definition.sources:
            if source.source == source_id:
                return source
        raise ValueError(f"population '{self.definition.population}' has no source '{source_id}'")

    def sources(self) -> list[tuple[str, str]]:
        return [(s.source, s.kind) for s in self.definition.sources]
