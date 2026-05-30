# SPDX-License-Identifier: Apache-2.0
"""Control endpoints — start, stop, pause, resume, step, reset, clock, scenario.

Each endpoint publishes a NATS request to ``wardsim.ctrl.*`` and forwards
the sim-engine's reply. No simulation logic lives here.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from ..deps import NatsDep
from ..models import NatsReply, ScenarioSelectRequest, SetFactorRequest

router = APIRouter(prefix="/api/sim", tags=["control"])

_CTRL = "wardsim.ctrl."
_TIMEOUT = 10.0


async def _ctrl_request(
    nc: Any, action: str, body: dict[str, object] | None = None
) -> NatsReply:
    data = json.dumps(body or {}).encode()
    msg = await nc.request(f"{_CTRL}{action}", data, timeout=_TIMEOUT)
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


@router.post("/clock")
async def set_clock(body: SetFactorRequest, nc: NatsDep) -> JSONResponse:
    reply = await _ctrl_request(nc, "set_factor", {"factor": body.factor})
    _check_reply(reply)
    return JSONResponse(content={"status": "ok"})
