# SPDX-License-Identifier: Apache-2.0
"""FHIR proxy — read-only forwarding to HAPI FHIR (ARCHITECTURE §4.4).

Only GET is proxied — agents do not write FHIR directly; the sim-engine
owns all FHIR mutations.
"""

from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

logger = logging.getLogger(__name__)

router = APIRouter(tags=["fhir"])


@router.get("/fhir/{path:path}")
async def fhir_proxy(path: str, request: Request) -> Response:
    fhir_base: str = request.app.state.fhir_base_url
    url = f"{fhir_base}/{path}"

    # multi_items() preserves repeated keys (FHIR range searches like
    # date=ge…&date=lt…), which dict() would collapse.
    params = tuple(request.query_params.multi_items())

    try:
        async with httpx.AsyncClient() as client:
            # no-cache: HAPI caches search results per URL for 60s; the UI
            # refetches on event-driven dataVersion bumps and must see writes
            # made moments earlier.
            resp = await client.get(
                url,
                params=params,
                headers={"Cache-Control": "no-cache"},
                timeout=30.0,
            )
    except httpx.HTTPError as exc:
        logger.warning("FHIR proxy error for %s: %s", path, exc)
        return JSONResponse(
            status_code=502,
            content={"error": "fhir_unreachable", "detail": f"FHIR server error: {exc}"},
        )

    content_type = resp.headers.get("content-type", "application/json")
    return Response(
        content=resp.content,
        status_code=resp.status_code,
        media_type=content_type,
    )
