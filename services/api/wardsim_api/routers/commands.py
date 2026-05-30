# SPDX-License-Identifier: Apache-2.0
"""Command endpoint — POST /api/commands/{name}.

Validates the command name and body against wardsim_contracts, then
publishes a NATS request to ``wardsim.cmd.{name}`` and returns the
CommandAccepted reply.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from wardsim_contracts.commands import (
    COMMAND_BODY_MODELS,
    CommandName,
)

from ..deps import NatsDep

router = APIRouter(prefix="/api/commands", tags=["commands"])

_CMD = "wardsim.cmd."
_TIMEOUT = 10.0


@router.post("/{name}")
async def submit_command(
    name: str, body: dict[str, Any], nc: NatsDep
) -> JSONResponse:
    try:
        cmd_name = CommandName(name)
    except ValueError as err:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown command: {name}",
        ) from err

    model_cls = COMMAND_BODY_MODELS.get(cmd_name)
    if model_cls is not None:
        try:
            model_cls.model_validate(body)
        except ValidationError as exc:
            raise HTTPException(
                status_code=422, detail=exc.errors()
            ) from exc

    data = json.dumps(body).encode()
    msg = await nc.request(f"{_CMD}{name}", data, timeout=_TIMEOUT)
    reply: dict[str, Any] = json.loads(msg.data)

    if reply.get("status") == "rejected":
        raise HTTPException(
            status_code=409, detail=reply.get("reason", "rejected")
        )

    return JSONResponse(status_code=202, content=reply)
