# SPDX-License-Identifier: Apache-2.0
"""FastAPI dependency helpers for NATS and FHIR clients."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, Request

if TYPE_CHECKING:
    from nats.aio.client import Client as NatsClient


def _get_nats(request: Request) -> NatsClient:
    nc: NatsClient | None = request.app.state.nc
    if nc is None:
        # The API starts degraded when NATS is unreachable (see lifespan);
        # surface that as 503 instead of an AttributeError-driven 500.
        raise HTTPException(
            status_code=503, detail="NATS not connected — sim-engine may be down"
        )
    return nc


NatsDep = Annotated["NatsClient", Depends(_get_nats)]
