# SPDX-License-Identifier: Apache-2.0
"""Part 4 code review, finding 4: a follower that drops the connection is unfollowed and its
subscription removed, although the drop cancels the stream's generator the way anyio does (every
later await in a cancelled scope is cancelled too)."""

from __future__ import annotations

import json
from typing import Any

import anyio
from wardsim_api.identity import Caller
from wardsim_api.routers.stream import event_stream


class Sub:
    def __init__(self) -> None:
        self.unsubscribed = False

    async def next_msg(self) -> Any:
        await anyio.sleep(3600)

    async def unsubscribe(self) -> None:
        await anyio.sleep(0)
        self.unsubscribed = True


class Nats:
    def __init__(self) -> None:
        self.sub = Sub()
        self.requests: list[tuple[str, dict[str, Any]]] = []

    async def subscribe(self, pattern: str) -> Sub:
        return self.sub

    async def request(self, subject: str, data: bytes, timeout: float = 0) -> Any:
        await anyio.sleep(0)  # a real round trip suspends: where a cancelled scope bites
        self.requests.append((subject, json.loads(data)))

        class Msg:
            data = b'{"status": "ok"}'

        return Msg()


class Request:
    headers: dict[str, str] = {}

    async def is_disconnected(self) -> bool:
        return False


def test_review_4_a_dropped_follower_is_unfollowed_and_unsubscribed() -> None:
    nats = Nats()

    async def main() -> None:
        response = await event_stream(
            Request(),  # type: ignore[arg-type]
            nats,
            Caller(id="a", role="agent"),
            subject="wardsim.event.record.Task.>",
        )

        async def consume() -> None:
            async for _ in response.body_iterator:
                pass

        async with anyio.create_task_group() as group:
            group.start_soon(consume)
            with anyio.fail_after(60):  # a ceiling; the wait is for the follow to be asked
                while not nats.requests:
                    await anyio.sleep(0.01)
            group.cancel_scope.cancel()  # the client went away

    anyio.run(main)
    subjects = [s for s, _ in nats.requests]
    assert subjects == ["wardsim.ctrl.follow", "wardsim.ctrl.unfollow"]
    assert nats.sub.unsubscribed
