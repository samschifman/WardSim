# SPDX-License-Identifier: Apache-2.0
"""Sync wrapper around nats-py's async client.

nats-py is async-only; the sim-engine is threaded. This module bridges
the two by running an asyncio event loop in a dedicated background thread
and marshalling calls via ``asyncio.run_coroutine_threadsafe``.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from collections.abc import Callable
from typing import Any, Protocol

import nats
from nats.aio.client import Client as NatsClient

logger = logging.getLogger(__name__)

CommandHandler = Callable[[str, bytes, str | None], bytes | None]


class EventBridge(Protocol):
    """Minimal publish interface used by the NATS adapter."""

    def publish(self, subject: str, data: bytes) -> None: ...

    def close(self) -> None: ...


def nats_credentials() -> dict[str, str]:
    """The service's own NATS login, from ``WARDSIM_NATS_USER`` and ``WARDSIM_NATS_PASSWORD``
    (A16): the broker lets the engine and the API do what agents may not."""
    user, password = os.environ.get("WARDSIM_NATS_USER"), os.environ.get("WARDSIM_NATS_PASSWORD")
    return {"user": user, "password": password or ""} if user else {}


class NatsBridge:
    """Thread-safe sync wrapper around nats-py's async client.

    All public methods are safe to call from any thread. Work is
    marshalled onto a dedicated asyncio event loop via
    ``run_coroutine_threadsafe``.
    """

    def __init__(self, url: str = "nats://localhost:4222") -> None:
        self._url = url
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._nc: NatsClient | None = None

    def connect(self) -> None:
        """Start the asyncio background thread and connect to NATS."""
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="nats-bridge")
        self._thread.start()

        async def _connect() -> None:
            self._nc = await nats.connect(
                self._url,
                **nats_credentials(),
                max_reconnect_attempts=-1,
                reconnect_time_wait=1,
                error_cb=_on_error,
                disconnected_cb=_on_disconnect,
                reconnected_cb=_on_reconnect,
            )

        self._run_sync(_connect())

    @property
    def is_connected(self) -> bool:
        return self._nc is not None and self._nc.is_connected

    def publish(self, subject: str, data: bytes) -> None:
        """Fire-and-forget publish (non-blocking from the caller's perspective)."""
        nc = self._nc
        if nc is None or self._loop is None:
            return

        async def _pub() -> None:
            await nc.publish(subject, data)

        asyncio.run_coroutine_threadsafe(_pub(), self._loop)

    def publish_sync(self, subject: str, data: bytes) -> None:
        """Blocking publish — waits for NATS acknowledgement."""
        nc = self._require_client()
        self._run_sync(nc.publish(subject, data))

    def request(self, subject: str, data: bytes, timeout: float = 5.0) -> bytes:
        """Blocking request/reply."""
        nc = self._require_client()

        async def _req() -> bytes:
            msg = await nc.request(subject, data, timeout=timeout)
            return msg.data

        # Outer wait must exceed the NATS timeout so the caller's timeout
        # governs (the default _run_sync wait would clip timeouts > 10s).
        result: bytes = self._run_sync(_req(), timeout=timeout + 5.0)
        return result

    def subscribe(self, subject: str, handler: CommandHandler) -> None:
        """Subscribe with a sync callback.

        *handler(subject, data, reply)* is called for each message.
        If it returns bytes and the message has a reply subject,
        the reply is published automatically.
        """
        nc = self._require_client()

        async def _cb(msg: Any) -> None:
            try:
                result = await asyncio.to_thread(handler, msg.subject, msg.data, msg.reply)
                if result is not None and msg.reply:
                    await nc.publish(msg.reply, result)
            except Exception:
                logger.exception("NATS handler error on %s", msg.subject)

        self._run_sync(nc.subscribe(subject, cb=_cb))

    def ensure_stream(self, name: str, subjects: list[str], *, purge: bool = False) -> None:
        """Make sure a JetStream stream stores the given subjects, so a client that connects
        late or reconnects can catch up. With ``purge``, empty it (a new run starts clean)."""
        nc = self._require_client()

        async def _ensure() -> None:
            js = nc.jetstream()
            try:
                await js.add_stream(name=name, subjects=subjects)
            except Exception:
                await js.update_stream(name=name, subjects=subjects)
            if purge:
                await js.purge_stream(name)

        self._run_sync(_ensure())

    def close(self) -> None:
        """Drain the connection, stop the loop, and join the thread."""
        if self._nc is not None and self._loop is not None:
            try:
                self._run_sync(self._nc.drain())
            except Exception:
                logger.debug("NATS drain failed (already closed?)", exc_info=True)
            self._nc = None

        if self._loop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)

        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None
        self._loop = None

    def _run_loop(self) -> None:
        assert self._loop is not None
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _run_sync(self, coro: Any, timeout: float = 10.0) -> Any:
        if self._loop is None:
            raise RuntimeError("NatsBridge not connected")
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result(timeout=timeout)

    def _require_client(self) -> NatsClient:
        if self._nc is None:
            raise RuntimeError("NatsBridge not connected")
        return self._nc


class NullBridge:
    """No-op bridge for testing or running without NATS."""

    @property
    def is_connected(self) -> bool:
        return False

    def publish(self, subject: str, data: bytes) -> None:
        pass

    def close(self) -> None:
        pass


async def _on_error(e: Exception) -> None:
    logger.error("NATS error: %s", e)


async def _on_disconnect() -> None:
    logger.warning("NATS disconnected")


async def _on_reconnect() -> None:
    logger.info("NATS reconnected")
