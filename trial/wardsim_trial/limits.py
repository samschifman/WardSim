# SPDX-License-Identifier: Apache-2.0
"""The wall-clock limits of a trial, and how far a run got (0.10.2; WardLab's request of 22
December 2026, items 19 and 20).

A test run's wall-clock limit is the trial's ``limits.runWallSeconds`` when given; otherwise the
longer of a floor and a rate per simulated day measured (decision 455). It counts from the moment
the runner asks the stack to make the run until the runner looks and finds it past: making the run
(its warm-up loaded or made), ``prepare`` and the wait for ``ready`` are inside it.
"""

from __future__ import annotations

import math
import re
from typing import Any

import yaml
from wardsim_contracts.trial import SIMULATOR_MAX_HOLD_SECONDS

from .spec import Loaded

#: Decision 455: a test run's wall-clock limit, when the trial gives none, is the longer of this
#: floor and this many wall-clock seconds per simulated day measured.
RUN_WALL_FLOOR_SECONDS = 6 * 3600.0
RUN_WALL_SECONDS_PER_SIMULATED_DAY = 3 * 3600.0

DAY = 86400.0
_UNIT_SECONDS = {"d": DAY, "h": 3600.0, "m": 60.0, "s": 1.0}
_PART = re.compile(r"(\d+(?:\.\d+)?)([dhms])")


def parse_duration(text: str | None) -> float | None:
    """``7d``, ``60h``, ``3d12h`` as seconds; None for anything else (a parameter, say)."""
    if not text:
        return None
    text = text.strip()
    position, total = 0, 0.0
    for match in _PART.finditer(text):
        if match.start() != position:
            return None
        total += float(match.group(1)) * _UNIT_SECONDS[match.group(2)]
        position = match.end()
    return total if position == len(text) and position > 0 else None


def run_wall_default(measured_seconds: float | None) -> float:
    """Decision 455: the longer of six hours and three hours a simulated day measured."""
    if measured_seconds is None:
        return RUN_WALL_FLOOR_SECONDS
    return max(RUN_WALL_FLOOR_SECONDS, RUN_WALL_SECONDS_PER_SIMULATED_DAY * measured_seconds / DAY)


def measured_seconds(loaded: Loaded) -> float | None:
    """How long the measured part of each run is: the trial's ``run.length``, else the run
    manifest's ``length`` as the simulator reads it; None if neither can be read."""
    spec = loaded.spec
    found = parse_duration(spec.run.length)
    if found is not None:
        return found
    path = loaded.resolve(spec.simulator.content) / "runs" / f"{spec.run.manifest}.yaml"
    try:
        manifest: Any = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError):
        return None
    if isinstance(manifest, dict):
        return parse_duration(str(manifest.get("length") or ""))
    return None


def run_wall_seconds(loaded: Loaded) -> tuple[float, bool]:
    """The test run's wall-clock limit in effect, and whether the trial set it."""
    given = loaded.spec.limits.run_wall_seconds
    if given is not None:
        return float(given), True
    return run_wall_default(measured_seconds(loaded)), False


def hold_limit_seconds(loaded: Loaded) -> float:
    """The clock's hold limit a test run has: the trial's, else the simulator's own."""
    given = loaded.spec.clock.max_hold_seconds
    return float(given) if given is not None else SIMULATOR_MAX_HOLD_SECONDS


def wall_problems(loaded: Loaded) -> tuple[list[str], list[str]]:
    """Refusals and notes about the run wall limit against the hold limit (decision 456)."""
    wall, given = run_wall_seconds(loaded)
    hold = hold_limit_seconds(loaded)
    if not any(a.attached is not None for a in loaded.spec.arms) or wall > hold:
        return [], []
    hold_from = (
        "clock.maxHoldSeconds"
        if loaded.spec.clock.max_hold_seconds is not None
        else "the simulator's default hold limit"
    )
    if given:
        return [
            f"limits.runWallSeconds ({wall:.0f} s) is not above {hold_from} ({hold:.0f} s): one "
            "allowed hold could end every run at its wall-clock limit; raise "
            "limits.runWallSeconds or lower clock.maxHoldSeconds"
        ], []
    return [], [
        f"the default run wall-clock limit ({wall:.0f} s) is not above {hold_from} "
        f"({hold:.0f} s): one allowed hold could end a run at its wall-clock limit; set "
        "limits.runWallSeconds above it"
    ]


def limits_summary(loaded: Loaded) -> dict[str, Any]:
    """The limits in effect, for ``plan.json``, ``check`` and ``plan``."""
    wall, given = run_wall_seconds(loaded)
    measured = measured_seconds(loaded)
    limits = loaded.spec.limits
    return {
        "runWallSeconds": wall,
        "runWallSecondsFrom": "the trial"
        if given
        else (
            "the default: the longer of 6 h and 3 h per simulated day measured"
            + (f" ({span(measured)} measured)" if measured is not None else " (length unknown)")
        ),
        "trialWallSeconds": limits.trial_wall_seconds,
        "holdLimitSeconds": hold_limit_seconds(loaded),
        "minimumSeeds": limits.minimum_seeds,
        "attempts": limits.attempts,
    }


def span(seconds: float | None) -> str:
    """Simulated seconds in days and hours: ``5 d 7 h``, ``7 d``, ``12 h``, ``40 min``."""
    if seconds is None or math.isnan(seconds):
        return "?"
    seconds = max(0.0, seconds)
    if seconds < 3600.0:
        return f"{seconds / 60:.0f} min"
    days, hours = divmod(round(seconds / 3600.0), 24)
    if days and hours:
        return f"{days} d {hours} h"
    return f"{days} d" if days else f"{hours} h"


def wall(seconds: float) -> str:
    """Wall-clock seconds as hours and minutes: ``5 h 12 min``."""
    hours, rest = divmod(max(0.0, seconds), 3600.0)
    if hours:
        return f"{hours:.0f} h {rest / 60:.0f} min"
    return f"{rest / 60:.0f} min"


def reach(outcome: Any) -> str:
    """``5 d 7 h of 7 d`` for an outcome with a reach; empty when it has none."""
    start, end, got = (
        getattr(outcome, "measured_from", None),
        getattr(outcome, "measured_to", None),
        getattr(outcome, "reached", None),
    )
    if start is None or got is None:
        return ""
    whole = f" of {span(end - start)}" if end is not None else ""
    return f"{span(got - start)}{whole}"
