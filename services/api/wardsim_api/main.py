# SPDX-License-Identifier: Apache-2.0
"""FastAPI application — thin facade over NATS and FHIR (ARCHITECTURE §4.4).

Connects to NATS on startup for control/query/command relay and SSE fan-out.
All simulation logic lives in the sim-engine service; the API only forwards.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

import nats
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import mcp_server
from .config import settings
from .routers import commands, control, fhir, health, reads, stream

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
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

    if app.state.nc is not None:
        await app.state.nc.drain()
        logger.info("NATS drained")


app = FastAPI(
    title="WardSim API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors_origin],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(control.router)
app.include_router(reads.router)
app.include_router(commands.router)
app.include_router(fhir.router)
app.include_router(stream.router)
app.mount("/mcp", mcp_server.McpMount(app))


def cli() -> None:
    """Entry point for ``wardsim-api`` console script."""
    uvicorn.run(
        "wardsim_api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )
