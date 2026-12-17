# SPDX-License-Identifier: Apache-2.0
"""Helpers for the Python tests, importable from any of them (``pythonpath`` in pyproject.toml);
the fixtures that use them are in the root ``conftest.py``. Not part of any package.

A test waits for a state or an event, never for a length of time (CONTRIBUTING.md).
"""

from __future__ import annotations

import time
from collections.abc import Callable

#: The ceiling a wait gives a loaded machine. Reaching it is a failure, never a pass.
CEILING = 120.0


def wait_until[T](predicate: Callable[[], T], timeout: float = CEILING, what: str = "") -> T:
    """Wait until ``predicate()`` gives something true, and return it. ``timeout`` is a ceiling
    for a loaded machine, not a margin: reaching it fails the test."""
    deadline = time.monotonic() + timeout
    while True:
        value = predicate()
        if value:
            return value
        if time.monotonic() > deadline:
            raise AssertionError(f"waited {timeout:.0f} s for {what or 'a state'}; it never came")
        time.sleep(0.01)
