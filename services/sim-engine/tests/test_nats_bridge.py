# SPDX-License-Identifier: Apache-2.0
"""Tests for the NatsBridge async→sync wrapper.

Unit tests for NullBridge run without NATS. Integration tests
(marked ``nats``) require a running NATS server.
"""

from __future__ import annotations

import json
import os
import threading
import time

import pytest
from wardsim_sim.nats_bridge import NatsBridge, NullBridge

NATS_URL = os.environ.get("NATS_URL", "nats://localhost:4222")


class TestNullBridge:
    def test_publish_is_noop(self) -> None:
        bridge = NullBridge()
        bridge.publish("test.subject", b"data")

    def test_not_connected(self) -> None:
        bridge = NullBridge()
        assert bridge.is_connected is False

    def test_close_is_noop(self) -> None:
        bridge = NullBridge()
        bridge.close()


@pytest.mark.nats
class TestNatsBridgeIntegration:
    def test_connect_and_close(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()
        assert bridge.is_connected
        bridge.close()
        assert not bridge.is_connected

    def test_publish_and_subscribe(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()

        received: list[tuple[str, bytes]] = []
        ready = threading.Event()

        def handler(
            subject: str, data: bytes, reply: str | None
        ) -> bytes | None:
            received.append((subject, data))
            ready.set()
            return None

        bridge.subscribe("test.bridge.>", handler)
        time.sleep(0.1)

        bridge.publish_sync("test.bridge.hello", b'{"msg":"hi"}')

        assert ready.wait(timeout=5)
        assert len(received) == 1
        assert received[0][0] == "test.bridge.hello"
        assert json.loads(received[0][1]) == {"msg": "hi"}
        bridge.close()

    def test_request_reply(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()

        def handler(
            subject: str, data: bytes, reply: str | None
        ) -> bytes | None:
            body = json.loads(data)
            return json.dumps({"echo": body}).encode()

        bridge.subscribe("test.bridge.echo", handler)
        time.sleep(0.1)

        reply = bridge.request(
            "test.bridge.echo", json.dumps({"value": 42}).encode()
        )
        result = json.loads(reply)
        assert result == {"echo": {"value": 42}}
        bridge.close()

    def test_fire_and_forget_publish(self) -> None:
        bridge = NatsBridge(NATS_URL)
        bridge.connect()

        received: list[bytes] = []
        ready = threading.Event()

        def handler(
            subject: str, data: bytes, reply: str | None
        ) -> bytes | None:
            received.append(data)
            ready.set()
            return None

        bridge.subscribe("test.bridge.fandf", handler)
        time.sleep(0.1)

        bridge.publish("test.bridge.fandf", b"fire-and-forget")

        assert ready.wait(timeout=5)
        assert received[0] == b"fire-and-forget"
        bridge.close()

    def test_no_thread_leak(self) -> None:
        before = threading.active_count()
        bridge = NatsBridge(NATS_URL)
        bridge.connect()
        assert threading.active_count() > before
        bridge.close()
        time.sleep(0.2)
        assert threading.active_count() <= before + 1
