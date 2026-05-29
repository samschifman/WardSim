# SPDX-License-Identifier: Apache-2.0
"""FastAPI dependency helpers for NATS and FHIR clients."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, Request

if TYPE_CHECKING:
    from nats.aio.client import Client as NatsClient


def _get_nats(request: Request) -> NatsClient:
    nc: NatsClient = request.app.state.nc
    return nc


NatsDep = Annotated["NatsClient", Depends(_get_nats)]
