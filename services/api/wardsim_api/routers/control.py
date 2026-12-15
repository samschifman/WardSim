# SPDX-License-Identifier: Apache-2.0
"""Control endpoints — the control face (docs/full-hospital/ARCHITECTURE.md §10.3).

Each endpoint publishes a NATS request to ``wardsim.ctrl.*`` and forwards the engine's reply.
No simulation logic lives here.

Two groups. **Run lifecycle and settings are for the operator only.** Reporting work in flight,
setting a timer and reading the clock are open to **any caller with an identity**. The caller's
identity travels with every request so the engine can record it. Agents get no call that moves
the clock.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from ..deps import NatsDep
from ..identity import Caller, CallerDep, OperatorDep, forget_attachments
from ..models import (
    NatsReply,
    RunCreateRequest,
    SetFactorRequest,
    TimerRequest,
    WorkFinishRequest,
    WorkStartRequest,
)

router = APIRouter(prefix="/api/sim", tags=["control"])

_CTRL = "wardsim.ctrl."
_TIMEOUT = 10.0
_TIMEOUT_LONG = 120.0
_SLOW_ACTIONS = frozenset({"start"})


async def _ctrl_raw(
    nc: Any, action: str, body: dict[str, object] | None = None, caller: Caller | None = None
) -> dict[str, Any]:
    timeout = _TIMEOUT_LONG if action in _SLOW_ACTIONS else _TIMEOUT
    payload: dict[str, object] = dict(body or {})
    if caller is not None:
        payload["caller"] = caller.as_body()
    msg = await nc.request(f"{_CTRL}{action}", json.dumps(payload).encode(), timeout=timeout)
    result: dict[str, Any] = json.loads(msg.data)
    return result


async def _ctrl_request(
    nc: Any, action: str, body: dict[str, object] | None = None, caller: Caller | None = None
) -> NatsReply:
    reply: NatsReply = NatsReply.model_validate(await _ctrl_raw(nc, action, body, caller))
    return reply


#: How the engine's reason for refusing maps to HTTP.
_ERROR_STATUS = {
    "forbidden": 403,
    "identity_required": 401,
    "bad_request": 400,
    "unknown_action": 404,
    "not_supported": 410,
}


def _check_reply(reply: NatsReply) -> None:
    if reply.status == "error":
        raise HTTPException(status_code=409, detail=reply.reason)


def _check_raw(reply: dict[str, Any]) -> dict[str, Any]:
    if reply.get("status") == "error":
        status = _ERROR_STATUS.get(str(reply.get("code", "")), 409)
        raise HTTPException(status_code=status, detail=reply.get("reason"))
    return reply


@router.post("/start")
async def start(nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "start", None, caller)
    _check_reply(reply)
    return JSONResponse(content={"status": "ok", "runId": reply.run_id})


@router.post("/stop")
async def stop(nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "stop", None, caller)
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/pause")
async def pause(nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "pause", None, caller)
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/resume")
async def resume(nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "resume", None, caller)
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/reset")
async def reset(nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "reset", None, caller)
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/clear")
async def clear_all(nc: NatsDep, request: Request, caller: OperatorDep) -> JSONResponse:
    """Reset sim-engine state and wipe all FHIR data."""
    try:
        reply = await _ctrl_request(nc, "reset", None, caller)
        _check_reply(reply)
    except HTTPException:
        pass

    fhir_url: str = request.app.state.fhir_base_url
    deleted = await asyncio.to_thread(_wipe_fhir, fhir_url)
    return JSONResponse(content={"status": "ok", "deleted": deleted})


def _wipe_fhir(fhir_url: str) -> int:
    from wardsim_fhir import FHIRClient, wipe_all

    with FHIRClient(fhir_url) as client:
        return wipe_all(client)


@router.post("/clock")
async def set_clock(body: SetFactorRequest, nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "set_factor", {"factor": body.factor}, caller)
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


# --- The control face of the full-hospital engine -------------------------------------------


@router.post("/runs")
async def create_run(body: RunCreateRequest, nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    """Create a run (operator only). Start it with ``POST /api/sim/start``."""
    payload = body.model_dump(by_alias=True, exclude_none=True)
    return JSONResponse(content=_check_raw(await _ctrl_raw(nc, "run_create", payload, caller)))


def _trace(request: Request) -> dict[str, str]:
    """W3C trace context, kept on the call's log entry (part 4, H78)."""
    return {k: request.headers[k] for k in ("traceparent", "tracestate") if k in request.headers}


@router.post("/notes")
async def note(body: dict[str, Any], nc: NatsDep, caller: OperatorDep) -> JSONResponse:
    """Write a note into the run log (operator only; part 4, H78): the trial runner notes when
    the system was attached, prepared, ready, asked to stop, stopped or lost. Outside the
    simulation digest."""
    if not isinstance(body.get("note"), str) or not body["note"]:
        raise HTTPException(status_code=400, detail="a note needs 'note'")
    return JSONResponse(content=_check_raw(await _ctrl_raw(nc, "note", body, caller)))


@router.post("/drain")
async def drain(request: Request, caller: OperatorDep, timeout: float = 60.0) -> JSONResponse:
    """Wait until no write through the gateway is in hand (operator only; part 4, H78). The
    trial runner makes the next run only once the last is drained, so a write in flight when a
    run ends never lands in the next run's record."""
    from .fhir import _gateway

    gateway = _gateway(request)
    drained = await gateway.drain(timeout=max(0.0, min(timeout, 600.0)))
    return JSONResponse(content={"drained": drained, "inFlight": gateway.in_flight})


@router.post("/attachments/{label}/keys")
async def hand_in_keys(
    label: str, body: dict[str, Any], request: Request, nc: NatsDep, caller: OperatorDep
) -> JSONResponse:
    """Hand in the public key set of an attachment whose keys are a file (operator only; part 4,
    H77). The trial runner reads the file and hands it in when it appears or changes; the set is
    kept with the run and is gone when the run is. Public keys only: a private member is
    refused."""
    reply = await _ctrl_raw(nc, "attachment_keys", {"label": label, "keys": body}, caller)
    forget_attachments(request)
    return JSONResponse(content=_check_raw(reply))


@router.post("/work/start")
async def work_start(
    body: WorkStartRequest, request: Request, nc: NatsDep, caller: CallerDep
) -> JSONResponse:
    """Report that a piece of agent work has started. The clock holds until it finishes.

    The work is a lease: it ends when ``/work/finish`` is called with the same ID, or when its
    time-to-live runs out, whichever comes first. Calling again with the same ID renews it.
    """
    payload = {**body.model_dump(by_alias=True, exclude_none=True), **_trace(request)}
    return JSONResponse(content=_check_raw(await _ctrl_raw(nc, "work_start", payload, caller)))


@router.post("/work/finish")
async def work_finish(
    body: WorkFinishRequest, request: Request, nc: NatsDep, caller: CallerDep
) -> JSONResponse:
    """Report that a piece of agent work has finished."""
    reply = await _ctrl_raw(nc, "work_finish", {"id": body.id, **_trace(request)}, caller)
    return JSONResponse(content=_check_raw(reply))


@router.post("/timers")
async def set_timer(
    body: TimerRequest, request: Request, nc: NatsDep, caller: CallerDep
) -> JSONResponse:
    """Ask for an event at a simulated time. Waiting on a timer does not hold the clock."""
    payload: dict[str, object] = {"at": body.at, "topic": body.topic, **_trace(request)}
    reply = await _ctrl_raw(nc, "timer_set", payload, caller)
    return JSONResponse(content=_check_raw(reply))


@router.get("/clock/reading")
async def read_clock(nc: NatsDep, caller: CallerDep) -> JSONResponse:
    """Read the clock: simulated time, and whether it is holding for work in flight."""
    return JSONResponse(content=_check_raw(await _ctrl_raw(nc, "clock_read", None, caller)))
