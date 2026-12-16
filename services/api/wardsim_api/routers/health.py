# SPDX-License-Identifier: Apache-2.0
"""Health endpoints — /healthz and /readyz (``deploy/README.md``, "Bring-up order and health")."""

from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz")
async def readyz(request: Request) -> JSONResponse:
    reasons: list[str] = []

    nc = request.app.state.nc
    if nc is None or not nc.is_connected:
        reasons.append("NATS not connected")

    fhir_url: str = request.app.state.fhir_base_url
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{fhir_url}/metadata", timeout=5.0)
            if resp.status_code >= 400:
                reasons.append(f"FHIR server returned {resp.status_code}")
    except Exception as exc:
        reasons.append(f"FHIR unreachable: {exc}")

    if reasons:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reasons": reasons},
        )
    return JSONResponse(content={"status": "ready"})
