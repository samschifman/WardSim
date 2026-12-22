# SPDX-License-Identifier: Apache-2.0
"""FastAPI application — thin facade over NATS and FHIR (ARCHITECTURE §10).

Connects to NATS on startup for control and query relay and SSE fan-out.
All simulation logic lives in the sim-engine service; the API only forwards.
"""

from __future__ import annotations

import asyncio
import json as _json
import logging
import os
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

import nats
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response
from wardsim_contracts.attachment import without_login

from .config import settings
from .routers import control, fhir, health, observer, playback, reads, stream

logger = logging.getLogger(__name__)


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return _json.dumps(
            {
                "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "service": "api",
            }
        )


def _configure_logging() -> None:
    handler = logging.StreamHandler()
    if settings.log_format == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.root.handlers.clear()
    logging.root.addHandler(handler)
    logging.root.setLevel(settings.log_level)


_PUBLIC_PREFIXES = ("/healthz", "/readyz", "/openapi.json", "/docs", "/redoc")


class TokenAuthMiddleware(BaseHTTPMiddleware):
    """Optional bearer-token auth — active only when WARDSIM_API_TOKEN is set."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        token = settings.api_token
        if not token or os.environ.get("WARDSIM_IDENTITIES", "").strip():
            # No single token, or a table of identities is configured: the endpoints
            # establish the caller themselves (wardsim_api.identity).
            return await call_next(request)

        path = request.url.path
        if any(path.startswith(p) for p in _PUBLIC_PREFIXES):
            return await call_next(request)

        auth = request.headers.get("authorization", "")
        if not secrets.compare_digest(auth, f"Bearer {token}"):
            return JSONResponse(
                status_code=401,
                content={"error": "unauthorized", "detail": "Invalid or missing API token"},
            )
        return await call_next(request)


async def _connect(app: FastAPI) -> Any:
    """A connection that reconnects for as long as it takes (A10), with the service's own login
    (A16). If it ever closes for good, the service starts trying again."""

    async def closed() -> None:
        logger.warning("the NATS connection closed; trying again")
        app.state.nc = None
        app.state.nats_retry = asyncio.create_task(_keep_trying(app))

    user, password = os.environ.get("WARDSIM_NATS_USER"), os.environ.get("WARDSIM_NATS_PASSWORD")
    login = {"user": user, "password": password or ""} if user else {}
    return await asyncio.wait_for(
        nats.connect(
            settings.nats_url,
            **login,
            max_reconnect_attempts=-1,
            reconnect_time_wait=2,
            closed_cb=closed,
        ),
        timeout=5.0,
    )


async def _keep_trying(app: FastAPI) -> None:
    """Connect to NATS once it is there; until then the service runs without it."""
    while app.state.nc is None:
        await asyncio.sleep(10.0)
        try:
            app.state.nc = await _connect(app)
            logger.info("Connected to NATS at %s", without_login(settings.nats_url))
        except Exception:
            continue


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    _configure_logging()
    app.state.fhir_base_url = settings.fhir_base_url

    app.state.nc = None
    retry: asyncio.Task[None] | None = None
    try:
        # Not long: playback reads bundles from disk and needs no engine (H46), so the service
        # starts without NATS and keeps trying in the background.
        app.state.nc = await _connect(app)
        logger.info("Connected to NATS at %s", without_login(settings.nats_url))
    except Exception:
        logger.warning(
            "Could not connect to NATS at %s — running degraded, and trying again",
            without_login(settings.nats_url),
        )
        retry = asyncio.create_task(_keep_trying(app))

    yield

    if retry is not None:
        retry.cancel()
    again = getattr(app.state, "nats_retry", None)
    if again is not None:
        again.cancel()

    fhir_http = getattr(app.state, "fhir_http", None)
    if fhir_http is not None:
        await fhir_http.aclose()
    if app.state.nc is not None:
        await app.state.nc.drain()
        logger.info("NATS drained")


app = FastAPI(
    title="WardSim API",
    version="0.10.2",
    lifespan=lifespan,
)

#: Every answer to an agent or to the control face says where the run stands (H37), so an agent
#: system can stamp its own traces with simulated time as they happen.
STAMPED_PREFIXES = ("/fhir", "/api/sim")
HEADER_SIM_TIME, HEADER_SEQUENCE, HEADER_RUN = (
    "X-WardSim-Sim-Time",
    "X-WardSim-Sequence",
    "X-WardSim-Run",
)


class RunStampMiddleware(BaseHTTPMiddleware):
    """Adds the run, its simulated time and its last sequence number to every answer."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        if not request.url.path.startswith(STAMPED_PREFIXES):
            return response
        nc = getattr(request.app.state, "nc", None)
        if nc is None or os.environ.get("WARDSIM_STAMP_ANSWERS", "1") == "0":
            return response
        try:
            msg = await nc.request("wardsim.ctrl.stamp", b"{}", timeout=2.0)
            stamp = _json.loads(msg.data)
        except Exception:  # an answer is never held back for want of its stamp
            return response
        if stamp.get("simTime") is not None:
            response.headers[HEADER_SIM_TIME] = str(stamp["simTime"])
        response.headers[HEADER_SEQUENCE] = str(stamp.get("sequence", 0))
        if stamp.get("runId"):
            response.headers[HEADER_RUN] = str(stamp["runId"])
        return response


app.add_middleware(RunStampMiddleware)
app.add_middleware(TokenAuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # The gateway's id for a write is for the agent to read: its events carry it (A12, H37).
    expose_headers=[HEADER_SIM_TIME, HEADER_SEQUENCE, HEADER_RUN, "X-WardSim-Request"],
)


@app.exception_handler(Exception)
async def _global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": "internal_server_error", "detail": "An unexpected error occurred"},
    )


app.include_router(health.router)
app.include_router(control.router)
app.include_router(reads.router)
app.include_router(fhir.router)
app.include_router(stream.router)
app.include_router(observer.router)
app.include_router(playback.router)


def cli() -> None:
    """Entry point for ``wardsim-api`` console script."""
    uvicorn.run(
        "wardsim_api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )
