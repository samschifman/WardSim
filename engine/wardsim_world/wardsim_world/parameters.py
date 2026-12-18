# SPDX-License-Identifier: Apache-2.0
"""Drawing values from the parameter set. Numbers live in data, not code.

Every draw is a named draw (kernel randomness), so the same patient gets the same duration for
the same step whatever order things happen in.
"""

from __future__ import annotations

import math
from typing import Any

from wardsim_content.offsets import parse_time_of_day
from wardsim_content.schema import Parameter, Value
from wardsim_kernel.randomness import Key

from wardsim_kernel import Randomness

_SECONDS = {
    "seconds": 1.0,
    "minutes": 60.0,
    "hours": 3600.0,
    "days": 86400.0,
    "none": 1.0,
    "share": 1.0,
    "per_day": 1.0,
    "per_hour": 1.0,
    "per_year": 1.0,
}
_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


#: Seconds in each unit a value may be written in.
UNIT_SECONDS = _SECONDS


def quantile(value: Value, q: float) -> float:
    """The ``q`` quantile of a value's distribution, in its own unit (part 3, H63)."""
    from statistics import NormalDist

    if not 0.0 < q < 1.0:
        raise ParameterError(f"a quantile is between 0 and 1, not {q}")
    if value.dist == "fixed" and isinstance(value.value, int | float):
        return float(value.value)
    if value.dist == "lognormal" and value.median is not None and value.sigma is not None:
        drawn = value.median * math.exp(value.sigma * NormalDist().inv_cdf(q))
        return max(0.0, drawn - float(value.shift or 0.0))
    if value.dist == "exponential" and value.mean is not None:
        return -value.mean * math.log(1.0 - q)
    if value.dist == "uniform" and value.low is not None and value.high is not None:
        return value.low + q * (value.high - value.low)
    raise ParameterError(f"no quantile for a '{value.dist}' value")


class ParameterError(Exception):
    """A parameter that is missing or cannot be used the way content asks."""


class Parameters:
    """The parameters of the packages a run was made from, by name."""

    def __init__(self, parameters: dict[str, Parameter], rng: Randomness) -> None:
        self._parameters = dict(parameters)
        self._rng = rng

    def has(self, name: str) -> bool:
        return name in self._parameters

    def get(self, name: str) -> Parameter:
        try:
            return self._parameters[name]
        except KeyError:
            raise ParameterError(f"no parameter named '{name}'") from None

    def value_of(self, name: str, key: str | None = None) -> Value:
        """The value a parameter takes, for a key (a role, or a value of a need) if it has them."""
        parameter = self.get(name)
        if parameter.by_key:
            if key is not None and key in parameter.by_key:
                return parameter.by_key[key]
            if "default" in parameter.by_key:
                return parameter.by_key["default"]
            if parameter.value is None:
                raise ParameterError(f"parameter '{name}' has no value for '{key}' and no default")
        if parameter.value is None:
            raise ParameterError(f"parameter '{name}' has no value")
        return parameter.value

    # -------------------------------------------------------------------- draws

    def duration(self, name: str, *draw: Key, key: str | None = None) -> float:
        """A time in seconds, drawn for the named draw."""
        value = self.value_of(name, key)
        return max(0.0, self._number(value, name, draw) * _SECONDS[value.unit])

    def number(self, name: str, *draw: Key, key: str | None = None) -> float:
        """A plain number: a count, a rate, a share."""
        return self._number(self.value_of(name, key), name, draw)

    def fixed(self, name: str, key: str | None = None) -> float:
        """A number that is not drawn. An error if the parameter is a distribution."""
        value = self.value_of(name, key)
        if value.dist != "fixed" or isinstance(value.value, str) or value.value is None:
            raise ParameterError(f"parameter '{name}' must be a fixed number")
        return float(value.value)

    def fixed_seconds(self, name: str, key: str | None = None) -> float:
        value = self.value_of(name, key)
        return self.fixed(name, key) * _SECONDS[value.unit]

    def table(self, name: str) -> dict[str, float]:
        value = self.value_of(name)
        if value.table is None:
            raise ParameterError(f"parameter '{name}' must be a table")
        return dict(value.table)

    def curve(self, name: str, length: int) -> tuple[float, ...]:
        value = self.value_of(name)
        if value.curve is None or len(value.curve) != length:
            raise ParameterError(f"parameter '{name}' must be a curve of {length} numbers")
        return value.curve

    def hours(self, name: str) -> tuple[frozenset[int], float, float]:
        """Staffed or allowed hours: weekdays (Monday = 0) and a start and end time of day."""
        value = self.value_of(name)
        if value.dist != "hours" or value.start is None or value.end is None:
            raise ParameterError(f"parameter '{name}' must be hours")
        days = value.days or _DAYS
        try:
            which = frozenset(_DAYS.index(d.lower()[:3]) for d in days)
        except ValueError as exc:
            raise ParameterError(f"parameter '{name}' names an unknown day") from exc
        return which, parse_time_of_day(value.start), parse_time_of_day(value.end)

    def _number(self, value: Value, name: str, draw: tuple[Key, ...]) -> float:
        def need(x: Any) -> float:
            if x is None or isinstance(x, str):
                raise ParameterError(f"parameter '{name}' is missing a number")
            return float(x)

        if value.dist == "fixed":
            return need(value.value)
        if not draw:
            raise ParameterError(f"parameter '{name}' is drawn, and a draw needs a name")
        generator = self._rng.named("parameter", name, *draw)
        if value.dist == "lognormal":
            drawn = math.exp(math.log(need(value.median)) + need(value.sigma) * generator.normal())
            if value.shift:
                drawn = max(0.0, drawn - float(value.shift))  # a fit on the value + shift (C4)
            return float(drawn)
        if value.dist == "exponential":
            return float(generator.exponential(need(value.mean)))
        if value.dist == "uniform":
            return float(generator.uniform(need(value.low), need(value.high)))
        if value.dist == "normal":
            drawn = need(value.mean) + need(value.sigma) * float(generator.normal())
            if value.low is not None:
                drawn = max(float(value.low), drawn)
            if value.high is not None:
                drawn = min(float(value.high), drawn)
            return drawn
        if value.dist == "table" and value.table:
            # A table of numbers: each key is a value, and its entry the share drawn (H43).
            keys = sorted(value.table, key=float)
            weights = [value.table[k] for k in keys]
            total = sum(weights)
            pick = generator.random() * total
            for key, weight in zip(keys, weights, strict=True):
                pick -= weight
                if pick < 0:
                    return float(key)
            return float(keys[-1])
        raise ParameterError(f"parameter '{name}' of form '{value.dist}' is not a number")
