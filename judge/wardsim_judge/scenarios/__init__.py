# SPDX-License-Identifier: Apache-2.0
"""The judge's scenarios, found by name (part 6, H100).

A scenario is **one module in this package** and one data file beside it: ``scenario_1.py`` and
``scenario-1.yaml``. The module satisfies :class:`ScenarioModule`; nothing else names it, so a new
scenario is a new module and its data, and ``describe``, ``scenario --name`` and the trial runner
have it.

What every scenario shares is here (its data's common part, a measure with its cases) and in
``wardsim_judge.casework`` (who asked, and what a taker was doing meanwhile).
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, cast

from pydantic import BaseModel, ConfigDict
from wardsim_contracts.scenario_judgement import CaseAct, CaseMoment

from ..bundles import Bundle


class MeasureData(BaseModel):
    """A measure's unit, and which way is the worse (0.10.1): data, never code."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    unit: str
    worse: Literal["higher", "lower", "neither"]


class ScenarioData(BaseModel):
    """What every scenario's data file says; a scenario's own model adds what it needs."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    #: The scenario's name, as ``scenario --name`` takes it.
    name: str
    description: str = ""
    #: The mechanisms a run must have on for these measures.
    mechanisms: tuple[str, ...] = ()
    #: Each measure's unit and direction, every one of them.
    measures: dict[str, MeasureData]
    #: Notes every report of these measures carries.
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Case:
    """One case behind a count: whose, when (simulated seconds), and what; and, where the log
    says, the story behind it (``wardsim_contracts.scenario_judgement.ScenarioCase``)."""

    subject: str
    at: float
    detail: str = ""
    trouble_began: CaseMoment | None = None
    record_held: tuple[CaseMoment, ...] = ()
    acts: tuple[CaseAct, ...] = ()
    ended: CaseMoment | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"subject": self.subject, "at": self.at, "detail": self.detail}


@dataclass
class Measured:
    """One measure of one run, with its cases."""

    name: str
    description: str
    value: float | None
    unit: str
    cases: list[Case] = field(default_factory=list)
    status: str = "measured"
    reason: str = ""
    assumed: bool = False


class ScenarioModule(Protocol):
    """What a module of this package supplies."""

    #: Each measure, in the order a report gives them, and what it is.
    DESCRIPTIONS: Mapping[str, str]
    #: The measures that rest on an assumption of the content.
    ASSUMED: frozenset[str]

    def load_scenario(self) -> Any:
        """The scenario's data: a :class:`ScenarioData`."""

    def measure_bundle(self, bundle: Bundle, scenario: Any) -> list[Measured]:
        """Every measure of one run, in the order of ``DESCRIPTIONS``."""


def known() -> dict[str, ScenarioModule]:
    """Every scenario this judge has, by the name its data gives."""
    found: dict[str, ScenarioModule] = {}
    for info in pkgutil.iter_modules(__path__):
        module = cast(ScenarioModule, importlib.import_module(f"{__name__}.{info.name}"))
        name = module.load_scenario().name
        if name in found:
            raise ValueError(f"two scenarios are named '{name}'")
        found[name] = module
    return dict(sorted(found.items()))
