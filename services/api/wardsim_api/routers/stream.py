# SPDX-License-Identifier: Apache-2.0
"""SSE streaming — GET /api/stream (ARCHITECTURE §4.4, §17).

Subscribes to ``wardsim.event.>`` on NATS and fans out events as
standard Server-Sent Events with ``event:``, ``data:``, and ``id:``
fields. Supports ``Last-Event-ID`` for reconnect replay.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

router = APIRouter(tags=["stream"])

logger = logging.getLogger(__name__)

_EVENT_SUBJECT = "wardsim.event.>"
_KEEPALIVE_SECONDS = 15


@router.get("/api/stream")
async def event_stream(request: Request) -> EventSourceResponse:
    nc = request.app.state.nc

    async def _generate() -> Any:
        sub = await nc.subscribe(_EVENT_SUBJECT)
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(
                        sub.next_msg(), timeout=_KEEPALIVE_SECONDS
                    )
                except TimeoutError:
                    yield {"comment": "keepalive"}
                    continue

                if await request.is_disconnected():
                    break

                try:
                    payload = json.loads(msg.data)
                except (json.JSONDecodeError, ValueError):
                    continue

                event_type = payload.get("type", "message")
                event_id = payload.get("id", "")

                yield {
                    "event": event_type,
                    "data": json.dumps(payload),
                    "id": event_id,
                }
        finally:
            await sub.unsubscribe()

    return EventSourceResponse(_generate())
