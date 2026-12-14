# SPDX-License-Identifier: Apache-2.0
"""Test doubles for the kernel, importable by the tests of every package built on it."""

from __future__ import annotations

from typing import Any


class FakeWall:
    """A wall clock that only moves when something waits on it.

    ``wait(timeout)`` advances time by ``timeout`` unless a wake is pending, in which case it
    returns at once without moving time — which is what a real interrupted wait does.
    """

    def __init__(self) -> None:
        self.t = 1000.0
        self._woken = False
        self.waits: list[float] = []

    def monotonic(self) -> float:
        return self.t

    def wait(self, timeout: float) -> None:
        if self._woken:
            self._woken = False
            return
        self.waits.append(timeout)
        self.t += max(0.0, timeout)

    def wake(self) -> None:
        self._woken = True

    def advance(self, seconds: float) -> None:
        self.t += seconds


class ListSink:
    """A log sink that keeps every entry in memory, for tests that need the whole run log."""

    def __init__(self) -> None:
        self.entries: list[Any] = []

    def append(self, entry: Any) -> None:
        self.entries.append(entry)
