# SPDX-License-Identifier: Apache-2.0
"""The control face driven from outside the engine process, over a real message bus (phase H3).

Requires a running NATS server. Run with::

    NATS_URL=nats://localhost:4222 uv run pytest -m nats \\
        services/sim-engine/tests/test_hospital_control_integration.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections.abc import Iterator
from typing import Any

import pytest
from wardsim_engine.nats_bridge import NatsBridge

pytestmark = pytest.mark.nats

NATS_URL = os.environ.get("NATS_URL", "nats://localhost:4222")
OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}


@pytest.fixture()
def engine() -> Iterator[subprocess.Popen[bytes]]:
    """The engine service as its own process, hosting the full-hospital engine."""
    env = {**os.environ, "WARDSIM_ENGINE": "hospital", "NATS_URL": NATS_URL}
    proc = subprocess.Popen([sys.executable, "-m", "wardsim_engine.main"], env=env)
    yield proc
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture()
def bus() -> Iterator[NatsBridge]:
    bridge = NatsBridge(NATS_URL)
    bridge.connect()
    yield bridge
    bridge.close()


def ask(bus: NatsBridge, action: str, caller: dict[str, str], **body: Any) -> dict[str, Any]:
    data = json.dumps({**body, "caller": caller}).encode()
    reply: dict[str, Any] = json.loads(bus.request(f"wardsim.ctrl.{action}", data, timeout=5.0))
    return reply


def wait_until(condition: Any, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if condition():
                return True
        except Exception:  # the engine may still be starting
            pass
        time.sleep(0.1)
    return False


def test_an_outside_client_holds_the_clock_with_a_lease_and_releases_it(
    engine: subprocess.Popen[bytes], bus: NatsBridge
) -> None:
    assert wait_until(lambda: ask(bus, "clock_read", AGENT)["status"] == "ok")

    # An agent cannot start a run; the operator can.
    assert ask(bus, "start", AGENT)["code"] == "forbidden"
    clock = {"tailSeconds": 0.3, "maxHoldSeconds": 30}
    assert ask(bus, "run_create", OPERATOR, lengthSeconds=7 * 86400, clock=clock)["status"] == "ok"

    # The client starts a lease, then the run starts: a simulated week is waiting to pass.
    assert ask(bus, "work_start", AGENT, id="thinking", ttlSeconds=20)["status"] == "ok"
    assert ask(bus, "start", OPERATOR)["status"] == "ok"
    time.sleep(1.0)
    held = ask(bus, "clock_read", AGENT)
    assert held["holding"] is True and held["inFlight"] == 1
    assert held["simSeconds"] == 0.0  # the clock refused to advance
    assert held["runState"] == "RUNNING"

    # The client ends the lease; after the tail the clock jumps the whole week.
    assert ask(bus, "work_finish", AGENT, id="thinking")["known"] is True
    assert wait_until(lambda: ask(bus, "clock_read", AGENT)["runState"] == "COMPLETED")
    done = ask(bus, "clock_read", AGENT)
    assert done["simSeconds"] == 7 * 86400 and done["holding"] is False

    assert ask(bus, "reset", AGENT)["code"] == "forbidden"
    assert ask(bus, "reset", OPERATOR)["status"] == "ok"
