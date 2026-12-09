# SPDX-License-Identifier: Apache-2.0
"""FastAPI application — thin facade over NATS and FHIR (ARCHITECTURE §4.4).

Connects to NATS on startup for control/query/command relay and SSE fan-out.
All simulation logic lives in the sim-engine service; the API only forwards.
"""

from __future__ import annotations

import json as _json
import logging
import os
import secrets
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from datetime import UTC, datetime

import nats
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from . import mcp_server
from .config import settings
from .routers import commands, control, fhir, health, observer, reads, stream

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


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    _configure_logging()
    app.state.fhir_base_url = settings.fhir_base_url

    try:
        nc = await nats.connect(settings.nats_url)
        app.state.nc = nc
        logger.info("Connected to NATS at %s", settings.nats_url)
    except Exception:
        logger.warning(
            "Could not connect to NATS at %s — running degraded",
            settings.nats_url,
        )
        app.state.nc = None

    mcp_server.set_nats(app.state.nc)
    mcp_server.set_fhir_base_url(settings.fhir_base_url)

    mcp_app, session_mgr = mcp_server.create_mcp_app()
    app.state.mcp_app = mcp_app

    async with AsyncExitStack() as stack:
        await stack.enter_async_context(session_mgr.run())
        yield

    fhir_http = getattr(app.state, "fhir_http", None)
    if fhir_http is not None:
        await fhir_http.aclose()
    if app.state.nc is not None:
        await app.state.nc.drain()
        logger.info("NATS drained")


app = FastAPI(
    title="WardSim API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(TokenAuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
app.include_router(commands.router)
app.include_router(fhir.router)
app.include_router(stream.router)
app.include_router(observer.router)
app.mount("/", mcp_server.McpMount(app))


def cli() -> None:
    """Entry point for ``wardsim-api`` console script."""
    uvicorn.run(
        "wardsim_api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )
