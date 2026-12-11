# SPDX-License-Identifier: Apache-2.0
"""The broker's logins (A16): an agent may read the event stream and nothing else.

Requires a NATS server started with ``deploy/nats/nats.conf``. Run with::

    NATS_AUTH_URL=nats://localhost:14222 WARDSIM_NATS_ENGINE_PASSWORD=... \\
    WARDSIM_NATS_AGENT_PASSWORD=... uv run pytest -m nats \\
        services/sim-engine/tests/test_nats_permissions_integration.py
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

import nats
import pytest
from nats.js.api import StreamConfig

pytestmark = pytest.mark.nats

URL = os.environ.get("NATS_AUTH_URL", "nats://localhost:14222")
ENGINE = {"user": "engine", "password": os.environ.get("WARDSIM_NATS_ENGINE_PASSWORD", "")}
AGENT = {"user": "agent", "password": os.environ.get("WARDSIM_NATS_AGENT_PASSWORD", "")}


async def connect(login: dict[str, str], errors: list[str] | None = None, **kw: Any) -> Any:
    async def on_error(exc: Exception) -> None:
        if errors is not None:
            errors.append(str(exc))

    return await nats.connect(URL, **login, error_cb=on_error, allow_reconnect=False, **kw)


def run(coro: Any) -> Any:
    return asyncio.run(coro)


def test_without_a_login_nobody_connects() -> None:
    with pytest.raises(Exception):  # noqa: B017 - the server refuses: authorization violation
        run(nats.connect(URL, allow_reconnect=False, connect_timeout=2))


def test_an_agent_reads_the_event_stream() -> None:
    async def go() -> list[bytes]:
        engine, agent = await connect(ENGINE), await connect(AGENT, inbox_prefix="_INBOX_agent")
        got: list[bytes] = []

        async def keep(m: Any) -> None:
            got.append(m.data)

        sub = await agent.subscribe("wardsim.event.>", cb=keep)
        await agent.flush()
        await engine.publish("wardsim.event.record.Task.created._", b"seen")
        await engine.flush()
        await asyncio.sleep(0.3)
        await sub.unsubscribe()
        await engine.close()
        await agent.close()
        return got

    assert run(go()) == [b"seen"]


def test_an_agent_cannot_read_the_truth_or_the_services_inboxes() -> None:
    async def go(subject: str) -> tuple[list[bytes], list[str]]:
        errors: list[str] = []
        engine, agent = await connect(ENGINE), await connect(AGENT, errors)
        got: list[bytes] = []

        async def keep(m: Any) -> None:
            got.append(m.data)

        await agent.subscribe(subject, cb=keep)
        await asyncio.sleep(0.3)
        await engine.publish(subject.replace(">", "x"), b"the truth")
        await engine.flush()
        await asyncio.sleep(0.3)
        await engine.close()
        await agent.close()
        return got, errors

    for subject in ("wardsim.observerlog.entry", "wardsim.observer.>", "_INBOX.>", ">"):
        got, errors = run(go(subject))
        assert got == [] and any("ermission" in e for e in errors), subject


def test_an_agent_cannot_control_the_run_or_speak_for_the_gateway() -> None:
    async def go(subject: str) -> tuple[list[bytes], list[str]]:
        errors: list[str] = []
        engine, agent = await connect(ENGINE), await connect(AGENT, errors)
        got: list[bytes] = []

        async def keep(m: Any) -> None:
            got.append(m.data)

        await engine.subscribe(subject, cb=keep)
        await engine.flush()
        await agent.publish(subject, b'{"caller": {"role": "operator"}}')
        await asyncio.sleep(0.3)
        await engine.close()
        await agent.close()
        return got, errors

    for subject in ("wardsim.ctrl.pause", "wardsim.gateway.changed", "wardsim.query.clock"):
        got, errors = run(go(subject))
        assert got == [] and any("ermission" in e for e in errors), subject


def test_an_agent_catches_up_through_the_stored_stream() -> None:
    async def go() -> list[bytes]:
        engine = await connect(ENGINE)
        js = engine.jetstream()
        try:
            await js.delete_stream("WARDSIM_EVENTS")
        except Exception:
            pass
        await js.add_stream(StreamConfig(name="WARDSIM_EVENTS", subjects=["wardsim.event.>"]))
        await js.publish("wardsim.event.timer.t", b"one")
        await js.publish("wardsim.event.timer.t", b"two")
        agent = await connect(AGENT, inbox_prefix="_INBOX_agent")
        ajs = agent.jetstream()
        sub = await ajs.pull_subscribe("wardsim.event.>", stream="WARDSIM_EVENTS")
        messages = await sub.fetch(2, timeout=3)
        await engine.close()
        await agent.close()
        return [m.data for m in messages]

    assert run(go()) == [b"one", b"two"]
