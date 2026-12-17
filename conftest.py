# SPDX-License-Identifier: Apache-2.0
"""Set-up shared by every Python test (the test clean-up, 16 December 2026).

Three things, so that no test leans on time passing or on what another test left behind:

- ``wait_until`` (``testing/wardsim_testing.py``): wait for a state, never for a length of time.
  The timeout is only a ceiling for a loaded machine; a test never asserts on how long something
  took.
- ``make_host``: an engine host that is closed when the test ends (``EngineHost.close``: the
  clock stopped, a bundle's close and a run being made joined).
- A check, on for every test, that no engine thread the test started is still alive after it.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from wardsim_testing import wait_until

#: Threads that belong to an engine host or a clock. One alive after the test that started it
#: can reach the next test's patches and counts (CHANGES_NEEDED 27.2).
ENGINE_THREADS = ("wardsim-clock", "wardsim-bundle-close", "make-")

#: How long the check waits for an engine thread that is ending to end: a clock writes its last
#: entry, or a stopped run's bundle is closed, just after the state a test waited for.
ENDING = 30.0


def _engine_threads() -> set[threading.Thread]:
    return {t for t in threading.enumerate() if t.name.startswith(ENGINE_THREADS)}


@pytest.fixture(autouse=True)
def _no_engine_thread_outlives_its_test() -> Iterator[None]:
    before = _engine_threads()
    yield
    left = _engine_threads() - before
    for thread in left:
        thread.join(ENDING)
    alive = sorted(t.name for t in left if t.is_alive())
    if alive:
        pytest.fail(
            f"engine threads still running after the test: {', '.join(alive)}. End every host "
            "the test makes: use the make_host fixture, or call EngineHost.close()",
            pytrace=False,
        )


@pytest.fixture(name="wait_until")
def _wait_until() -> Callable[..., Any]:
    """``wardsim_testing.wait_until``, for a test that would rather not import it."""
    return wait_until


@pytest.fixture()
def make_host() -> Iterator[Callable[..., Any]]:
    """Make engine hosts (``EngineHost(**kwargs)``); every one is closed when the test ends."""
    from wardsim_engine.host import EngineHost

    hosts: list[EngineHost] = []

    def make(**kwargs: Any) -> EngineHost:
        host = EngineHost(**kwargs)
        hosts.append(host)
        return host

    yield make
    for host in hosts:
        host.close()


@pytest.fixture()
def engine_stack() -> Iterator[Callable[..., Any]]:
    """Make stand-ins for a trial stack: the engine in process behind the HTTP face the trial
    runner calls (``testing/engine_stack.py``, decision 409). Each is closed when the test ends.
    A fixture, so the runner's tests reach the engine as the runner does, by HTTP, and import
    nothing of it (part 4, rule 1)."""
    from engine_stack import EngineStack

    stacks: list[EngineStack] = []

    def make(content_dir: Any, runs_dir: Any) -> EngineStack:
        stack = EngineStack(content_dir, runs_dir)
        stacks.append(stack)
        return stack

    yield make
    for stack in stacks:
        stack.close()
