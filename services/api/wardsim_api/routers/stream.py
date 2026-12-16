# SPDX-License-Identifier: Apache-2.0
"""SSE streaming — GET /api/stream (ARCHITECTURE §4.4, §17).

Subscribes to ``wardsim.event.>`` on NATS (or a narrower subject) and fans out events as
standard Server-Sent Events with ``event:``, ``data:``, and ``id:`` fields. Resumes from
``Last-Event-ID`` out of the stored stream (part 4, H78).
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any

import anyio
from fastapi import APIRouter, HTTPException, Request
from sse_starlette.sse import EventSourceResponse

from ..deps import NatsDep
from ..identity import CallerDep

router = APIRouter(tags=["stream"])

logger = logging.getLogger(__name__)

_EVENT_SUBJECT = "wardsim.event.>"
_STREAM = "WARDSIM_EVENTS"
_KEEPALIVE_SECONDS = 15
_ENDED = frozenset({"COMPLETED", "STOPPED", "FAILED", "IDLE"})


def _after(last_event_id: str | None) -> tuple[str, int] | None:
    """``evt-<run>-<sequence>`` as (run, sequence), or None."""
    if not last_event_id or not last_event_id.startswith("evt-"):
        return None
    run, _, seq = last_event_id[4:].rpartition("-")
    return (run, int(seq)) if run and seq.isdigit() else None


async def _subscribe(nc: Any, pattern: str, replay: bool) -> Any:
    """Live events, or (to resume) every stored event of the run from the first, in order."""
    if not replay:
        return await nc.subscribe(pattern)
    from nats.js.api import ConsumerConfig, DeliverPolicy

    js = nc.jetstream()
    return await js.subscribe(
        pattern,
        stream=_STREAM,
        ordered_consumer=True,
        config=ConsumerConfig(deliver_policy=DeliverPolicy.ALL),
    )


async def _run_in_hand(nc: Any) -> tuple[str | None, str | None]:
    try:
        msg = await nc.request("wardsim.query.state", b"{}", timeout=5.0)
        state = json.loads(msg.data)
        return state.get("runId"), state.get("state")
    except Exception:
        return None, None


@router.get("/api/stream")
async def event_stream(
    request: Request,
    nc: NatsDep,
    caller: CallerDep,
    subject: str | None = None,
) -> EventSourceResponse:
    """Server-sent events, one per change to the record and one per timer that fires.

    Any identity may follow it (part 4, H78). ``subject`` narrows it to a NATS subject pattern
    under ``wardsim.event.``. A follower that reconnects with ``Last-Event-ID`` is sent every
    event of the run after that one, and then the live ones: nothing missed, nothing twice. A
    stream opened by an attachment's agent is bound to the run it names, and is closed when that
    run ends or another is made.
    """
    pattern = subject or _EVENT_SUBJECT
    if not (pattern == _EVENT_SUBJECT or pattern.startswith("wardsim.event.")):
        raise HTTPException(status_code=400, detail="subject must be under wardsim.event.")
    after = _after(request.headers.get("last-event-id"))
    bound = request.headers.get("x-wardsim-run") if caller.attachment else None

    follower = uuid.uuid4().hex[:12] if subject else None

    async def _follow(action: str) -> None:
        # The clock waits a tail only after what is followed (part 4, H79).
        body: dict[str, Any] = {"follower": follower, "caller": caller.as_body()}
        if action == "follow":
            body["subjects"] = [pattern]
        try:
            await nc.request(f"wardsim.ctrl.{action}", json.dumps(body).encode(), timeout=5.0)
        except Exception:
            logger.warning("could not tell the engine about follower %s", follower)

    async def _generate() -> Any:
        sub = await _subscribe(nc, pattern, replay=after is not None)
        if follower is not None:
            await _follow("follow")
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(sub.next_msg(), timeout=_KEEPALIVE_SECONDS)
                except TimeoutError:
                    if bound is not None:
                        run, state = await _run_in_hand(nc)
                        if run != bound or state in _ENDED:
                            break
                    yield {"comment": "keepalive"}
                    continue

                if await request.is_disconnected():
                    break

                try:
                    payload = json.loads(msg.data)
                except (json.JSONDecodeError, ValueError):
                    continue
                if after is not None and payload.get("runid") == after[0]:
                    if int(payload.get("sequence") or 0) <= after[1]:
                        continue  # seen already
                if bound is not None and payload.get("runid") not in (None, bound):
                    break  # another run has begun: this stream was for the last one

                yield {
                    "event": payload.get("type", "message"),
                    "data": json.dumps(payload),
                    "id": payload.get("id", ""),
                }
        finally:
            # A client that drops the connection cancels this generator, and a cancelled scope
            # cancels every later await in it: the clean-up is shielded, with a limit, so the
            # subscription always goes and the engine always hears the follower has gone (code
            # review, finding 4).
            with anyio.CancelScope(shield=True):
                try:
                    await sub.unsubscribe()
                except Exception:
                    logger.warning("could not unsubscribe follower %s", follower)
                if follower is not None:
                    with anyio.move_on_after(6.0):
                        await _follow("unfollow")

    return EventSourceResponse(_generate())
