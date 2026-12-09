# SPDX-License-Identifier: Apache-2.0
"""Behaviour plug-ins (ARCHITECTURE §8): interfaces, the registry, the default implementations
and the contract tests.

Interfaces depend only on the kernel and on plain data types, so the world can call them
without an import cycle (DECISIONS §18.39).
"""

from wardsim_plugins.interfaces import INTERFACES
from wardsim_plugins.registry import (
    DEFAULT,
    PluginError,
    PluginRegistry,
    PluginSet,
    default_registry,
)

__all__ = [
    "DEFAULT",
    "INTERFACES",
    "PluginError",
    "PluginRegistry",
    "PluginSet",
    "default_registry",
]
