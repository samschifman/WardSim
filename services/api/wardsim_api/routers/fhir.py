# SPDX-License-Identifier: Apache-2.0
"""``/fhir`` — the world face: the FHIR gateway (full-hospital ARCHITECTURE §10.1).

Every FHIR method is accepted here. The work is in :mod:`wardsim_api.gateway`; this module
connects it to the FHIR server (one pooled client for the life of the service) and to the engine
(over the ``wardsim.gateway.*`` subjects).
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from ..gateway import Gateway
from ..identity import CallerDep

logger = logging.getLogger(__name__)

router = APIRouter(tags=["fhir"])

_SUBJECT = "wardsim.gateway."
_TIMEOUT = 45.0


class NatsEngineLink:
    """The gateway's messages to the engine, over the bus. With no bus, the engine is absent and
    the gateway is a plain proxy."""

    def __init__(self, nc: Any) -> None:
        self._nc = nc

    async def _ask(self, action: str, message: dict[str, Any]) -> dict[str, Any]:
        if self._nc is None:
            return {"status": "ok", "run": False}  # no bus at all: a plain FHIR proxy
        try:
            reply = await self._nc.request(
                f"{_SUBJECT}{action}", json.dumps(message).encode(), timeout=_TIMEOUT
            )
            answer: dict[str, Any] = json.loads(reply.data)
            return answer
        except Exception as exc:
            # Nobody answered — a timeout, the bus down, the engine gone. Not "no run": the
            # gateway says so, and a write is not made, or is undone (A15).
            logger.warning("the engine did not answer %s%s: %s", _SUBJECT, action, exc)
            return {"status": "error", "code": "unavailable", "reason": str(exc)}

    async def started(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._ask("started", message)

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._ask("changed", message)

    async def finished(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._ask("finished", message)

    async def read(self, message: dict[str, Any]) -> None:
        if self._nc is not None:
            try:
                await self._nc.publish(f"{_SUBJECT}read", json.dumps(message).encode())
            except Exception:
                logger.debug("could not report a read", exc_info=True)


def _http(request: Request) -> httpx.AsyncClient:
    """One pooled client to the FHIR server, made on first use and kept."""
    client: httpx.AsyncClient | None = getattr(request.app.state, "fhir_http", None)
    if client is None:
        client = httpx.AsyncClient(
            base_url=request.app.state.fhir_base_url,
            timeout=30.0,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
        )
        request.app.state.fhir_http = client
    return client


async def fhir_gateway(request: Request, caller: CallerDep, path: str = "") -> Response:
    gateway = Gateway(_http(request), NatsEngineLink(request.app.state.nc))
    try:
        result = await gateway.handle(
            request.method,
            path,
            request.url.query,
            dict(request.headers),
            await request.body(),
            caller,
        )
    except httpx.HTTPError as exc:
        logger.warning("FHIR server error for %s: %s", path, exc)
        return JSONResponse(
            status_code=502,
            content={"error": "fhir_unreachable", "detail": f"FHIR server error: {exc}"},
        )
    media_type = result.headers.pop("content-type", "application/json")
    return Response(
        content=result.content,
        status_code=result.status,
        headers=result.headers,
        media_type=media_type,
    )


# One route for each method, each with its own name in the API reference, so the generated
# reference is the same every time it is generated.
router.add_api_route("/fhir", fhir_gateway, methods=["POST"], operation_id="fhir_base_post")
for _method in ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"):
    router.add_api_route(
        "/fhir/{path:path}",
        fhir_gateway,
        methods=[_method],
        operation_id=f"fhir_{_method.lower()}",
    )
