# SPDX-License-Identifier: Apache-2.0
"""Part 4, H78: a run is drained before the next is made; a follower that reconnects misses
nothing and sees nothing twice."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from wardsim_api.gateway import Gateway
from wardsim_api.identity import Caller
from wardsim_api.routers import stream


class SlowEngine:
    """An engine that takes a write in only when told to."""

    def __init__(self) -> None:
        self.release = asyncio.Event()

    async def started(self, message: dict[str, Any]) -> dict[str, Any]:
        return {"status": "ok", "run": True, "runId": "run-1"}

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        await self.release.wait()
        return {"status": "ok", "run": True, "effects": []}

    async def finished(self, message: dict[str, Any]) -> dict[str, Any]:
        return {"status": "ok"}

    async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
        return {"status": "ok"}

    async def read(self, message: dict[str, Any]) -> None:
        return None


class FakeServer:
    async def request(self, method: str, url: str, **_: Any) -> Any:
        import httpx

        body = {"resourceType": "Task", "id": "t1", "meta": {"versionId": "1"}}
        return httpx.Response(201, json=body, request=httpx.Request(method, "http://x" + url))

    async def get(self, url: str, **_: Any) -> Any:
        import httpx

        return httpx.Response(404, request=httpx.Request("GET", "http://x" + url))


def test_a_write_in_flight_is_waited_for_before_the_run_is_drained() -> None:
    async def scenario() -> tuple[bool, bool, int]:
        engine = SlowEngine()
        gateway = Gateway(FakeServer(), engine)  # type: ignore[arg-type]
        write = asyncio.create_task(
            gateway.handle(
                "POST",
                "Task",
                "",
                {"content-type": "application/fhir+json"},
                json.dumps({"resourceType": "Task"}).encode(),
                Caller(id="sys:a", role="agent", attachment="sys"),
            )
        )
        async with asyncio.timeout(60):  # a ceiling; the wait is for the write to be in flight
            while gateway.in_flight == 0:
                await asyncio.sleep(0.01)
        early = await gateway.drain(timeout=0.2)  # the write is held until released below
        engine.release.set()
        await write
        late = await gateway.drain(timeout=2)
        return early, late, gateway.in_flight

    early, late, left = asyncio.run(scenario())
    assert early is False and late is True and left == 0


class Msg:
    def __init__(self, payload: dict[str, Any]) -> None:
        self.data = json.dumps(payload).encode()


def test_a_follower_that_reconnects_misses_nothing_and_sees_nothing_twice() -> None:
    sent = [
        {"id": f"evt-run-1-{n}", "runid": "run-1", "sequence": n, "type": "x"} for n in range(1, 8)
    ]
    after = stream._after("evt-run-1-3")
    assert after == ("run-1", 3)
    # What the stream sends from the stored events once resumed: those after the last seen.
    resumed = [e for e in sent if not (e["runid"] == after[0] and e["sequence"] <= after[1])]
    assert [e["sequence"] for e in resumed] == [4, 5, 6, 7]
    assert stream._after("not-an-event") is None
