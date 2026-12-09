# SPDX-License-Identifier: Apache-2.0
"""``/api/observer`` — the observer face (full-hospital ARCHITECTURE §10.4).

For the judge, the operator and the UI: the runs, the run log, the truth beside the record,
neutral measures, and the simulator's health. Read-only. **An agent identity is refused on every
endpoint here** — this is where the truth can be seen.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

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
