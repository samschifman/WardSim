# SPDX-License-Identifier: Apache-2.0
"""``/fhir`` — the world face: the FHIR gateway (ARCHITECTURE §10.1).

Every FHIR method is accepted here. The work is in :mod:`wardsim_api.gateway`; this module
connects it to the FHIR server (one pooled client for the life of the service) and to the engine
(over the ``wardsim.gateway.*`` subjects).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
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
_OUTCOME_TIMEOUT = 10.0


class NatsEngineLink:
    """The gateway's messages to the engine, over the bus. The connection is looked up on each
    message, so one gateway serves the API's whole life across reconnections (R1-3). With no
    connection — none yet, or reconnecting — the engine cannot answer, and a write is refused
    before anything is stored (R1-4); reads still pass through."""

    def __init__(self, connection: Callable[[], Any]) -> None:
        self._connection = connection

    async def _ask(
        self, action: str, message: dict[str, Any], timeout: float = _TIMEOUT
    ) -> dict[str, Any]:
        nc = self._connection()
        if nc is None or not getattr(nc, "is_connected", True):
            return {
                "status": "error",
                "code": "unavailable",
                "reason": "no connection to the engine",
            }
        try:
            reply = await nc.request(
                f"{_SUBJECT}{action}", json.dumps(message).encode(), timeout=timeout
            )
            answer: dict[str, Any] = json.loads(reply.data)
            return answer
        except Exception as exc:
            # Nobody answered — a timeout, the bus down, the engine gone. Not "no run": the
            # gateway says so, and a write is not made, or its outcome is asked (A15, Q15).
            logger.warning("the engine did not answer %s%s: %s", _SUBJECT, action, exc)
            return {"status": "error", "code": "unavailable", "reason": str(exc)}

    async def started(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._ask("started", message)

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._ask("changed", message)

    async def finished(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._ask("finished", message, timeout=_OUTCOME_TIMEOUT)

    async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._ask("outcome", message, timeout=_OUTCOME_TIMEOUT)

    async def read(self, message: dict[str, Any]) -> None:
        nc = self._connection()
        if nc is not None:
            try:
                await nc.publish(f"{_SUBJECT}read", json.dumps(message).encode())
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


def _gateway(request: Request) -> Gateway:
    """One gateway for the life of the service, so its per-resource locks hold across
    requests (R1-3)."""
    gateway: Gateway | None = getattr(request.app.state, "fhir_gateway", None)
    if gateway is None:
        state = request.app.state
        gateway = Gateway(_http(request), NatsEngineLink(lambda: getattr(state, "nc", None)))
        state.fhir_gateway = gateway
    return gateway


def _first(value: str | None) -> str | None:
    """The first of a comma-separated forwarded header's values (the client's own)."""
    return value.split(",")[0].strip() or None if value else None


def own_base(request: Request) -> str:
    """The gateway's address as the caller used it: the request's own scheme and host, as a
    proxy in front says them (``X-Forwarded-Proto``, ``X-Forwarded-Host``,
    ``X-Forwarded-Prefix``), and ``/fhir``. On a trial stack, the run card's ``api`` (0.10.1)."""
    headers = request.headers
    scheme = _first(headers.get("x-forwarded-proto")) or request.url.scheme
    host = _first(headers.get("x-forwarded-host")) or headers.get("host") or request.url.netloc
    prefix = (_first(headers.get("x-forwarded-prefix")) or "").rstrip("/")
    return f"{scheme}://{host}{prefix}/fhir"


async def fhir_gateway(request: Request, caller: CallerDep, path: str = "") -> Response:
    gateway = _gateway(request)
    try:
        result = await gateway.handle(
            request.method,
            path,
            request.url.query,
            dict(request.headers),
            await request.body(),
            caller,
            base=own_base(request),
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
# A page of a search: the server's ``next`` link is ``<base>?_getpages=…`` (0.10.1).
router.add_api_route("/fhir", fhir_gateway, methods=["GET"], operation_id="fhir_base_get")
for _method in ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"):
    router.add_api_route(
        "/fhir/{path:path}",
        fhir_gateway,
        methods=[_method],
        operation_id=f"fhir_{_method.lower()}",
    )
