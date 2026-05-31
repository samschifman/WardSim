# SPDX-License-Identifier: Apache-2.0
"""Control endpoints — start, stop, pause, resume, step, reset, clock, scenario.

Each endpoint publishes a NATS request to ``wardsim.ctrl.*`` and forwards
the sim-engine's reply. No simulation logic lives here.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from ..deps import NatsDep
from ..models import NatsReply, ScenarioSelectRequest, SetFactorRequest

router = APIRouter(prefix="/api/sim", tags=["control"])

_CTRL = "wardsim.ctrl."
_TIMEOUT = 10.0
_TIMEOUT_LONG = 120.0
_SLOW_ACTIONS = frozenset({"start"})


async def _ctrl_request(
    nc: Any, action: str, body: dict[str, object] | None = None
) -> NatsReply:
    timeout = _TIMEOUT_LONG if action in _SLOW_ACTIONS else _TIMEOUT
    data = json.dumps(body or {}).encode()
    msg = await nc.request(f"{_CTRL}{action}", data, timeout=timeout)
    reply: NatsReply = NatsReply.model_validate_json(msg.data)
    return reply


def _check_reply(reply: NatsReply) -> None:
    if reply.status == "error":
        raise HTTPException(status_code=409, detail=reply.reason)


@router.post("/scenario")
async def select_scenario(
    body: ScenarioSelectRequest, nc: NatsDep
) -> JSONResponse:
    payload = body.model_dump(by_alias=True, exclude_none=True)
    reply = await _ctrl_request(nc, "select_scenario", payload)
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/start")
async def start(nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "start")
    _check_reply(reply)
    return JSONResponse(
        content={"status": "ok", "runId": reply.run_id}
    )


@router.post("/stop")
async def stop(nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "stop")
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/pause")
async def pause(nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "pause")
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/resume")
async def resume(nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "resume")
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/step")
async def step(nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "step")
    _check_reply(reply)
    return JSONResponse(
        content={"status": "ok", "advanced": reply.advanced}
    )


@router.post("/reset")
async def reset(nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "reset")
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})


@router.post("/clear")
async def clear_all(nc: NatsDep, request: Request) -> JSONResponse:
    """Reset sim-engine state and wipe all FHIR data."""
    try:
        reply = await _ctrl_request(nc, "reset")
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
async def set_clock(body: SetFactorRequest, nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "set_factor", {"factor": body.factor})
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})
