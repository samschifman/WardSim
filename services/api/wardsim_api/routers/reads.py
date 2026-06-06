# SPDX-License-Identifier: Apache-2.0
"""Read endpoints — state, clock, scenarios, events, metrics.

Each endpoint issues a NATS request to ``wardsim.query.*`` and returns
the sim-engine's reply as JSON.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from ..deps import NatsDep

logger = logging.getLogger(__name__)

router = APIRouter(tags=["reads"])

_QUERY = "wardsim.query."
_TIMEOUT = 10.0


async def _query(nc: Any, name: str, body: dict[str, Any] | None = None) -> Any:
    if nc is None:
        raise HTTPException(
            status_code=503, detail="NATS not connected — sim-engine may be down"
        )
    try:
        data = json.dumps(body or {}).encode()
        msg = await nc.request(f"{_QUERY}{name}", data, timeout=_TIMEOUT)
    except TimeoutError as exc:
        logger.warning("NATS query timeout for %s", name)
        raise HTTPException(
            status_code=504, detail=f"Timeout waiting for sim-engine response to {name}"
        ) from exc
    result: Any = json.loads(msg.data)
    return result


@router.get("/api/sim/state")
async def sim_state(nc: NatsDep) -> JSONResponse:
    result = await _query(nc, "state")
    return JSONResponse(content=result)


@router.get("/api/sim/clock")
async def sim_clock(nc: NatsDep) -> JSONResponse:
    result = await _query(nc, "clock")
    return JSONResponse(content=result)


@router.get("/api/sim/metrics")
async def sim_metrics(nc: NatsDep) -> JSONResponse:
    result = await _query(nc, "metrics")
    return JSONResponse(content=result)


@router.get("/api/scenarios")
async def scenarios(nc: NatsDep) -> JSONResponse:
    result = await _query(nc, "scenarios")
    return JSONResponse(content=result)


@router.get("/api/events")
async def events(nc: NatsDep, since: int = 0, limit: int = 5000) -> JSONResponse:
    result = await _query(nc, "events", {"since": since, "limit": limit})
    return JSONResponse(content=result)


@router.get("/api/sim/scorecards")
async def scorecards(
    nc: NatsDep, scenario: str = "", limit: int = 20
) -> JSONResponse:
    result = await _query(
        nc, "scorecards", {"scenarioId": scenario, "limit": limit}
    )
    return JSONResponse(content=result)
