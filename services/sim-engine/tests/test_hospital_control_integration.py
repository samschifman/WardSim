# SPDX-License-Identifier: Apache-2.0
"""The control face driven from outside the engine process, over a real message bus (phase H3).

Requires a running NATS server; run nightly against one started for the job
(`.github/workflows/nightly.yml`), or by hand::

    NATS_URL=nats://localhost:4222 uv run pytest -m nats \\
        services/sim-engine/tests/test_hospital_control_integration.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from typing import Any

import pytest
from wardsim_engine.nats_bridge import NatsBridge
from wardsim_testing import wait_until

pytestmark = pytest.mark.nats

NATS_URL = os.environ.get("NATS_URL", "nats://localhost:4222")
OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}


@pytest.fixture()
def engine() -> Iterator[subprocess.Popen[bytes]]:
    """The engine service as its own process, hosting the hospital engine."""
    # No FHIR server: the record stays in memory. The test resets as operator, and a reset
    # empties the record's server, so it must never inherit one from the shell.
    env = {k: v for k, v in os.environ.items() if k != "FHIR_BASE_URL"}
    env |= {"WARDSIM_ENGINE": "hospital", "NATS_URL": NATS_URL}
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


def answered(condition: Any) -> Any:
    """``condition()``, or False while the engine is still starting and cannot answer."""

    def check() -> Any:
        try:
            return condition()
        except Exception:
            return False

    return check


def test_an_outside_client_holds_the_clock_with_a_lease_and_releases_it(
    engine: subprocess.Popen[bytes], bus: NatsBridge
) -> None:
    wait_until(answered(lambda: ask(bus, "clock_read", AGENT)["status"] == "ok"))

    # An agent cannot start a run; the operator can.
    assert ask(bus, "start", AGENT)["code"] == "forbidden"
    clock = {"tailSeconds": 0.3, "maxHoldSeconds": 30}
    assert ask(bus, "run_create", OPERATOR, lengthSeconds=7 * 86400, clock=clock)["status"] == "ok"

    # The client starts a lease, then the run starts: a simulated week is waiting to pass.
    assert ask(bus, "work_start", AGENT, id="thinking", ttlSeconds=20)["status"] == "ok"
    assert ask(bus, "start", OPERATOR)["status"] == "ok"
    held = wait_until(lambda: (r := ask(bus, "clock_read", AGENT))["clockState"] == "holding" and r)
    assert held["holding"] is True and held["inFlight"] == 1
    assert held["simSeconds"] == 0.0  # the clock refused to advance
    assert held["runState"] == "RUNNING"

    # The client ends the lease; after the tail the clock jumps the whole week.
    assert ask(bus, "work_finish", AGENT, id="thinking")["known"] is True
    wait_until(answered(lambda: ask(bus, "clock_read", AGENT)["runState"] == "COMPLETED"))
    done = ask(bus, "clock_read", AGENT)
    assert done["simSeconds"] == 7 * 86400 and done["holding"] is False

    assert ask(bus, "reset", AGENT)["code"] == "forbidden"
    assert ask(bus, "reset", OPERATOR)["status"] == "ok"
