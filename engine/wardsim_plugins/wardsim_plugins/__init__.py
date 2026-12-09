# SPDX-License-Identifier: Apache-2.0
"""Behaviour plug-ins (ARCHITECTURE §8): interfaces, the registry, the default implementations
and the contract tests.

Interfaces depend only on the kernel and on plain data types, so the world can call them
without an import cycle (DECISIONS §18.39).
"""

__all__: list[str] = []
