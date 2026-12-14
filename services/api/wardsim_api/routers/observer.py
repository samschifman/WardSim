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
    """Where the run in progress is (H47; A1): ``runId``, the ``hour`` still open, the last
    ``seq`` and its ``simTime``. The state itself is read from the run's files — the partial
    view index — and the entries since from ``/api/observer/stream?after=<seq>``."""
    return await _ask(nc, "live", caller)


@router.get("/stream")
async def observer_stream(
    request: Request,
    nc: NatsDep,
    caller: ObserverDep,
    after: int | None = None,
    run: str | None = None,
) -> EventSourceResponse:
    """Every log entry of the run in progress, as Server-Sent Events (H47): the observer's own
    stream, closed to agents. Each event's data is ``{"runId", "entry"}`` with the entry as a
    view-index chunk holds it, and ``body`` beside a record write; its id is the entry's seq.

    Complete and in order (A7): a client that says where it got to — ``after=<seq>``, or the
    ``Last-Event-ID`` a browser sends when it reconnects — is sent every entry after it from the
    run's files first, then live ones; and a gap in what the bus delivers is filled from the
    files before going on. At full speed it may run a few seconds behind, never short."""
    # A reconnecting browser keeps its first URL, ?after= included, and sends where it got to
    # in Last-Event-ID: that is the newer, and wins (R1-11).
    last_event = request.headers.get("last-event-id")
    since = int(last_event) if last_event and last_event.isdigit() else after

    async def _generate() -> Any:
        sub = await nc.subscribe(_OBSERVER_LOG)
        try:
            run_id = run
            last = since
            if last is not None:
                if run_id is None:
                    run_id = await _current_run(nc, caller)
                if run_id is not None:
                    async for batch in _batches(run_id, last, None):
                        for event in batch:
                            last = int(event["entry"]["seq"])
                            yield _sse(event)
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
                seq = int(entry.get("seq", 0))
                if run_id is None:
                    run_id = payload.get("runId")
                elif payload.get("runId") != run_id:
                    continue  # another run's entries: never this observer's (R1-12)
                if last is not None and seq <= last:
                    continue
                if last is not None and seq > last + 1 and run_id:
                    # The bus dropped some: they are in the files, or will be within a second.
                    for _ in range(_GAP_TRIES):
                        async for batch in _batches(str(run_id), last, seq - 1):
                            for event in batch:
                                last = int(event["entry"]["seq"])
                                yield _sse(event)
                        if last >= seq - 1:
                            break
                        await asyncio.sleep(_GAP_WAIT_SECONDS)
                    if last < seq - 1:
                        # Still missing: said out loud, and the stream ends so the client
                        # resumes from the last entry it has (R1-12). Never skipped silently.
                        yield {
                            "event": "gap",
                            "data": json.dumps({"runId": run_id, "after": last, "next": seq}),
                        }
                        break
                last = seq
                yield _sse(payload)
        finally:
            await sub.unsubscribe()

    return EventSourceResponse(_generate())


_GAP_TRIES = 10
_GAP_WAIT_SECONDS = 0.5


def _sse(payload: dict[str, Any]) -> dict[str, Any]:
    entry = payload.get("entry") or {}
    return {"event": "entry", "data": json.dumps(payload), "id": str(entry.get("seq", ""))}


async def _current_run(nc: Any, caller: Caller) -> str | None:
    try:
        message = json.dumps({"caller": caller.as_body()}).encode()
        reply = await nc.request(f"{_SUBJECT}live", message, timeout=_TIMEOUT)
        answer = json.loads(reply.data)
    except Exception:
        return None
    return str(answer["runId"]) if answer.get("status") == "ok" else None


_BATCH = 1000


async def _batches(run_id: str, after: int, upto: int | None) -> Any:
    """The entries after ``after`` (up to ``upto``) from a run's view index on the read-only
    runs mount, a bounded batch at a time (R1-11): closed hours from their chunks, the open hour
    from its file (A7). A long catch-up is never held in memory whole."""
    from itertools import islice

    from wardsim_contracts.view_index import entries_after

    from .playback import _RUN, runs_dir

    if not _RUN.match(run_id):
        return
    folder = runs_dir() / run_id / "view"
    if not (folder / "index.json").is_file():
        return
    entries = entries_after(folder, after, upto=upto)

    def next_batch() -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        try:
            for entry, body in islice(entries, _BATCH):
                event: dict[str, Any] = {"runId": run_id, "entry": entry}
                if body is not None:
                    event["body"] = body
                out.append(event)
        except (OSError, ValueError):
            pass  # an hour closing as it was read: the next read has it
        return out

    while True:
        batch = await asyncio.to_thread(next_batch)
        if not batch:
            return
        yield batch
        if len(batch) < _BATCH:
            return
