# SPDX-License-Identifier: Apache-2.0
"""The event stream over a real bus: a subscriber that connects late catches up (phase H14).

Requires a NATS server with JetStream. Run with::

    NATS_URL=nats://localhost:4222 uv run pytest -m nats \\
        services/sim-engine/tests/test_hospital_events_integration.py

Run nightly against a NATS server started for the job (`.github/workflows/nightly.yml`).
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

import nats
import pytest
from wardsim_contracts.cloud_events import STREAM_NAME, STREAM_SUBJECTS
from wardsim_engine.control import ControlFace
from wardsim_engine.events import EventPublisher
from wardsim_engine.host import EngineHost
from wardsim_engine.nats_bridge import NatsBridge, nats_credentials
from wardsim_testing import wait_until

pytestmark = pytest.mark.nats

NATS_URL = os.environ.get("NATS_URL", "nats://localhost:4222")
OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}


def test_a_subscriber_that_connects_after_the_events_were_published_catches_up() -> None:
    bridge = NatsBridge(NATS_URL)
    bridge.connect()
    bridge.ensure_stream(STREAM_NAME, STREAM_SUBJECTS, purge=True)
    host = EngineHost()
    EventPublisher(bridge, host)
    face = ControlFace(host)
    face.handle(
        "run_create", {"caller": OPERATOR, "lengthSeconds": 7200, "clock": {"tailSeconds": 0}}
    )
    for minute in (10, 20, 30):
        face.handle("timer_set", {"caller": AGENT, "at": minute * 60, "topic": "wake"})
    face.handle("start", {"caller": OPERATOR})
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None)
    host.close()
    bridge.close()

    async def late_subscriber() -> list[dict[str, Any]]:
        nc = await nats.connect(NATS_URL, **nats_credentials())
        subscription = await nc.jetstream().subscribe(
            "wardsim.event.timer.>", ordered_consumer=True
        )
        seen = []
        for _ in range(3):
            message = await subscription.next_msg(timeout=5)
            seen.append(json.loads(message.data))
        await nc.close()
        return seen

    events = asyncio.run(late_subscriber())
    assert [e["type"] for e in events] == ["org.wardsim.timer.fired"] * 3
    assert [int(e["sequence"]) for e in events] == sorted(int(e["sequence"]) for e in events)
