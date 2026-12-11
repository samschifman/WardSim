# SPDX-License-Identifier: Apache-2.0
"""``/api/observer`` — the observer face (full-hospital ARCHITECTURE §10.4).

For the judge, the operator and the UI: the runs, the run log, the truth beside the record,
neutral measures, and the simulator's health. Read-only. **An agent identity is refused on every
endpoint here** — this is where the truth can be seen.
"""

from __future__ import annotations

import asyncio
import json
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from ..deps import NatsDep
from ..identity import Caller, ObserverDep

router = APIRouter(prefix="/api/observer", tags=["observer"])

_SUBJECT = "wardsim.observer."
_TIMEOUT = 30.0
_STATUS = {"forbidden": 403, "not_found": 404, "bad_request": 400, "unknown": 404}


async def _ask(nc: Any, name: str, caller: Caller, **body: Any) -> JSONResponse:
    message = {**{k: v for k, v in body.items() if v is not None}, "caller": caller.as_body()}
    reply = await nc.request(f"{_SUBJECT}{name}", json.dumps(message).encode(), timeout=_TIMEOUT)
    answer: dict[str, Any] = json.loads(reply.data)
    if answer.get("status") == "error":
        status = _STATUS.get(str(answer.get("code")), 409)
        raise HTTPException(status_code=status, detail=answer.get("reason"))
    return JSONResponse(content=answer)


@router.get("/runs")
async def runs(nc: NatsDep, caller: ObserverDep) -> JSONResponse:
    """Every run there is a bundle for, and which one is current."""
    return await _ask(nc, "runs", caller)


@router.get("/runs/{run_id}")
async def run(run_id: str, nc: NatsDep, caller: ObserverDep) -> JSONResponse:
    """One run's bundle: what it was made from, how long its log is, its measures."""
    return await _ask(nc, "run", caller, runId=run_id)


@router.get("/log")
async def log(
    nc: NatsDep,
    caller: ObserverDep,
    run_id: Annotated[str | None, Query(alias="runId")] = None,
    since: int = 0,
    limit: Annotated[int, Query(le=10000)] = 1000,
    kind: Annotated[list[str] | None, Query()] = None,
    actor: str | None = None,
) -> JSONResponse:
    """The run log: what happened, when, and who did it."""
    return await _ask(
        nc, "log", caller, runId=run_id, since=since, limit=limit, kinds=kind, actor=actor
    )


@router.get("/truth")
async def truth(nc: NatsDep, caller: ObserverDep, kind: str | None = None) -> JSONResponse:
    """What is true in the world right now — which may not be what the record says."""
    return await _ask(nc, "truth", caller, kind=kind)


@router.get("/record")
async def record(
    nc: NatsDep,
    caller: ObserverDep,
    resource_type: Annotated[str | None, Query(alias="type")] = None,
    resource_id: Annotated[str | None, Query(alias="id")] = None,
) -> JSONResponse:
    """What the record says, as the engine holds it."""
    return await _ask(nc, "record", caller, type=resource_type, id=resource_id)


@router.get("/divergence")
async def divergence(nc: NatsDep, caller: ObserverDep) -> JSONResponse:
    """Where the record says something other than what is true, right now."""
    return await _ask(nc, "divergence", caller)


@router.get("/measures")
async def measures(nc: NatsDep, caller: ObserverDep) -> JSONResponse:
    """Neutral measures of the current run: counts, times and durations. No judgement."""
    return await _ask(nc, "measures", caller)


@router.get("/health")
async def health(nc: NatsDep, caller: ObserverDep) -> JSONResponse:
    """The simulator's own state."""
    return await _ask(nc, "health", caller)


#: Every log entry of the run in progress (H47), as the engine's live view publishes it.
_OBSERVER_LOG = "wardsim.observerlog.entry"
_KEEPALIVE_SECONDS = 15


@router.get("/live")
async def live(nc: NatsDep, caller: ObserverDep) -> JSONResponse:
    """The run in progress as of now (H47): a keyframe, and the record bodies of the hour still
    open. Subscribe to ``/api/observer/stream`` first, then ask for this, and apply every streamed
    entry whose ``seq`` is greater than the key's."""
    return await _ask(nc, "live", caller)


@router.get("/stream")
async def observer_stream(
    request: Request, nc: NatsDep, caller: ObserverDep
) -> EventSourceResponse:
    """Every log entry of the run in progress, as Server-Sent Events (H47): the observer's own
    stream, closed to agents. Each event's data is ``{"runId", "entry"}`` with the entry as a
    view-index chunk holds it, and ``body`` beside a record write; its id is the entry's seq."""

    async def _generate() -> Any:
        sub = await nc.subscribe(_OBSERVER_LOG)
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(sub.next_msg(), timeout=_KEEPALIVE_SECONDS)
                except TimeoutError:
                    yield {"comment": "keepalive"}
                    continue
                if await request.is_disconnected():
                    break
                try:
                    payload = json.loads(msg.data)
                except ValueError:
                    continue
                entry = payload.get("entry") or {}
                yield {
                    "event": "entry",
                    "data": json.dumps(payload),
                    "id": str(entry.get("seq", "")),
                }
        finally:
            await sub.unsubscribe()

    return EventSourceResponse(_generate())
