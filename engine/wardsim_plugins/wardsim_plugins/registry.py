# SPDX-License-Identifier: Apache-2.0
"""The plug-in registry: registration and binding, kept apart (ARCHITECTURE §7.2, §8).

* **Registering** makes an implementation available under a name. Anything may contribute one:
  the engine's defaults, a content package's own code, or a separate Python package found through
  the ``wardsim.plugins`` entry-point group.
* **Binding** says which registered implementation a run actually uses for each plug-in. The
  behaviour package binds the staff-facing plug-ins, the population package binds arrivals and
  clinical course, and the run manifest binds clock pacing and access.

Every plug-in has a default, so a run with no bindings at all still starts.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from dataclasses import dataclass
from importlib import metadata
from typing import Any

from wardsim_plugins.interfaces import (
    INTERFACES,
    Access,
    Arrivals,
    Attention,
    Calling,
    Charting,
    ClinicalCourse,
    ClockPacing,
    Closing,
    Consequences,
    Conversation,
    Deferral,
    Documentation,
    FollowingUp,
    Identity,
    Knowing,
    Lending,
    PatientSource,
    PlaceChoice,
    Placement,
    Response,
    Shortfall,
    StaffMove,
    StaffRules,
    Upkeep,
    WorkOrder,
)

ENTRY_POINT_GROUP = "wardsim.plugins"
DEFAULT = "default"

Factory = Callable[[], Any]


class PluginError(Exception):
    """An unknown plug-in, an unknown implementation, or one that does not fit its interface."""


@dataclass(frozen=True)
class PluginSet:
    """One bound implementation of each plug-in: what the world is handed."""

    arrivals: Arrivals
    clinical_course: ClinicalCourse
    staff_rules: StaffRules
    response: Response
    conversation: Conversation
    documentation: Documentation
    consequences: Consequences
    charting: Charting
    clock_pacing: ClockPacing
    access: Access
    identity: Identity
    shortfall: Shortfall
    staff_move: StaffMove
    lending: Lending
    placement: Placement
    place_choice: PlaceChoice
    deferral: Deferral
    knowing: Knowing
    closing: Closing
    upkeep: Upkeep
    calling: Calling
    attention: Attention
    patient_source: PatientSource
    work_order: WorkOrder
    following_up: FollowingUp
    #: Which implementation was bound for each, for the run bundle.
    bound: dict[str, str]


class PluginRegistry:
    """Implementations by plug-in and name."""

    def __init__(self) -> None:
        self._factories: dict[str, dict[str, Factory]] = {name: {} for name in INTERFACES}
        self._origin: dict[tuple[str, str], str] = {}

    def register(self, plugin: str, name: str, factory: Factory, *, origin: str = "") -> None:
        """Make ``factory()`` available as the implementation ``name`` of ``plugin``."""
        if plugin not in INTERFACES:
            raise PluginError(f"there is no plug-in called '{plugin}'")
        if name in self._factories[plugin]:
            raise PluginError(f"'{plugin}' already has an implementation called '{name}'")
        self._factories[plugin][name] = factory
        self._origin[(plugin, name)] = origin

    def names(self, plugin: str) -> list[str]:
        if plugin not in INTERFACES:
            raise PluginError(f"there is no plug-in called '{plugin}'")
        return sorted(self._factories[plugin])

    def origin(self, plugin: str, name: str) -> str:
        return self._origin.get((plugin, name), "")

    def create(self, plugin: str, name: str = DEFAULT) -> Any:
        """Build the implementation ``name`` of ``plugin``, checked against its interface."""
        if plugin not in INTERFACES:
            raise PluginError(f"there is no plug-in called '{plugin}'")
        factory = self._factories[plugin].get(name)
        if factory is None:
            known = ", ".join(self.names(plugin)) or "none"
            raise PluginError(f"'{plugin}' has no implementation called '{name}' (has: {known})")
        instance = factory()
        if not isinstance(instance, INTERFACES[plugin]):
            raise PluginError(f"'{name}' does not implement the '{plugin}' interface")
        return instance

    def resolve(self, bindings: dict[str, str] | None = None) -> PluginSet:
        """Bind each plug-in to an implementation; anything not named gets its default."""
        bindings = bindings or {}
        unknown = set(bindings) - set(INTERFACES)
        if unknown:
            raise PluginError(f"there is no plug-in called {sorted(unknown)}")
        bound = {plugin: bindings.get(plugin, DEFAULT) for plugin in INTERFACES}
        built = {plugin: self.create(plugin, name) for plugin, name in bound.items()}
        return PluginSet(bound=bound, **built)

    # -------------------------------------------------- implementations from outside

    def load(self, target: str) -> None:
        """Run a registration function named as ``module:function`` — how pack code joins in.

        The function receives this registry and registers whatever it brings.
        """
        module_name, _, attribute = target.partition(":")
        if not module_name or not attribute:
            raise PluginError(f"expected 'module:function', got '{target}'")
        try:
            function = getattr(importlib.import_module(module_name), attribute)
        except (ImportError, AttributeError) as exc:
            raise PluginError(f"cannot load plug-ins from '{target}': {exc}") from exc
        function(self)

    def load_entry_points(self) -> list[str]:
        """Register everything installed under the ``wardsim.plugins`` entry-point group."""
        loaded = []
        for entry in metadata.entry_points(group=ENTRY_POINT_GROUP):
            entry.load()(self)
            loaded.append(entry.name)
        return sorted(loaded)


def default_registry() -> PluginRegistry:
    """A registry holding the engine's own default for each of the ten plug-ins."""
    from wardsim_plugins.defaults import register_defaults

    registry = PluginRegistry()
    register_defaults(registry)
    return registry
