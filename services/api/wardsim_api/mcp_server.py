# SPDX-License-Identifier: Apache-2.0
"""MCP server — agent-facing tools and resources over Streamable HTTP.

A thin façade over the same NATS services that the REST API uses
(ARCHITECTURE §4.4, DEVELOPMENT_PLAN Phase 8). Sim controls are
operator-only and intentionally excluded — agents can only submit
commands and read state.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import httpx
from mcp.server.fastmcp import FastMCP
from starlette.types import ASGIApp, Receive, Scope, Send
from wardsim_contracts.commands import COMMAND_BODY_MODELS, CommandName

if TYPE_CHECKING:
    from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
    from starlette.applications import Starlette

mcp = FastMCP("WardSim", stateless_http=True)

_nc: Any = None
_fhir_base_url: str = ""

_CMD = "wardsim.cmd."
_QUERY = "wardsim.query."
_TIMEOUT = 10.0


def set_nats(nc: Any) -> None:
    """Set the async NATS client (called during lifespan startup)."""
    global _nc  # noqa: PLW0603
    _nc = nc


def set_fhir_base_url(url: str) -> None:
    """Set the FHIR base URL (called during lifespan startup)."""
    global _fhir_base_url  # noqa: PLW0603
    _fhir_base_url = url


def create_mcp_app() -> tuple[Starlette, StreamableHTTPSessionManager]:
    """Create a fresh MCP Starlette app and its session manager.

    Returns ``(starlette_app, session_manager)`` so the caller can
    enter ``session_manager.run()`` in the FastAPI lifespan.  A fresh
    session manager is needed each time because the SDK forbids
    restarting the same manager instance.
    """
    mcp._session_manager = None
    starlette_app = mcp.streamable_http_app()
    return starlette_app, mcp.session_manager


class McpMount:
    """ASGI pass-through that delegates to the MCP Starlette app.

    Mounted once at module-load time on the FastAPI ``app``.  The actual
    MCP Starlette app is (re)created in the lifespan and stored on
    ``parent_app.state.mcp_app``; this wrapper forwards every request
    to whatever app instance is current.
    """

    def __init__(self, parent_app: Any) -> None:
        self._parent_app: Any = parent_app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        inner: ASGIApp = self._parent_app.state.mcp_app
        await inner(scope, receive, send)


async def _nats_request(subject: str, body: dict[str, Any]) -> dict[str, Any]:
    """Send a NATS request and return the parsed reply."""
    if _nc is None:
        return {"status": "error", "reason": "NATS not connected"}
    data = json.dumps(body).encode()
    msg = await _nc.request(subject, data, timeout=_TIMEOUT)
    result: dict[str, Any] = json.loads(msg.data)
    return result


async def _query(name: str, body: dict[str, Any] | None = None) -> str:
    """Issue a NATS query and return the JSON string."""
    reply = await _nats_request(f"{_QUERY}{name}", body or {})
    return json.dumps(reply)


async def _submit_command(name: str, body: dict[str, Any]) -> str:
    """Validate, submit a command to NATS, and return the reply JSON."""
    cmd_name = CommandName(name)
    model_cls = COMMAND_BODY_MODELS.get(cmd_name)
    if model_cls is not None:
        model_cls.model_validate(body)
    reply = await _nats_request(f"{_CMD}{name}", body)
    return json.dumps(reply)


# ---------------------------------------------------------------------------
# Tools — one per agent command (ARCHITECTURE §8)
# ---------------------------------------------------------------------------


@mcp.tool(description="Reschedule an appointment to a different slot.")
async def reschedule_appointment(
    appointment_id: str, new_slot_id: str
) -> str:
    return await _submit_command(
        "reschedule_appointment",
        {"appointmentId": appointment_id, "newSlotId": new_slot_id},
    )


@mcp.tool(
    description="Assign an alternate vendor rep to an appointment. "
    "Provide practitioner_id and/or organization_id."
)
async def assign_alternate_rep(
    appointment_id: str,
    practitioner_id: str | None = None,
    organization_id: str | None = None,
) -> str:
    body: dict[str, Any] = {"appointmentId": appointment_id}
    if practitioner_id is not None:
        body["practitionerId"] = practitioner_id
    if organization_id is not None:
        body["organizationId"] = organization_id
    return await _submit_command("assign_alternate_rep", body)


@mcp.tool(description="Swap a procedure into a different slot.")
async def swap_procedure_into_slot(
    slot_id: str, appointment_id: str
) -> str:
    return await _submit_command(
        "swap_procedure_into_slot",
        {"slotId": slot_id, "appointmentId": appointment_id},
    )


@mcp.tool(description="Assign a staff member to an appointment.")
async def assign_staff(
    appointment_id: str, practitioner_role_id: str
) -> str:
    return await _submit_command(
        "assign_staff",
        {"appointmentId": appointment_id, "practitionerRoleId": practitioner_role_id},
    )


@mcp.tool(description="Send a communication to a recipient.")
async def send_communication(recipient_ref: str, payload: str) -> str:
    return await _submit_command(
        "send_communication",
        {"recipientRef": recipient_ref, "payload": payload},
    )


@mcp.tool(description="Cancel an appointment with a reason.")
async def cancel_appointment(appointment_id: str, reason: str) -> str:
    return await _submit_command(
        "cancel_appointment",
        {"appointmentId": appointment_id, "reason": reason},
    )


# ---------------------------------------------------------------------------
# Resources — read-only state via NATS queries
# ---------------------------------------------------------------------------


@mcp.resource(
    "wardsim://sim/state",
    description="Current simulation run state and run ID.",
)
async def sim_state() -> str:
    return await _query("state")


@mcp.resource(
    "wardsim://sim/clock",
    description="Simulation clock: sim time (ISO-8601), speed factor, running flag.",
)
async def sim_clock() -> str:
    return await _query("clock")


@mcp.resource(
    "wardsim://sim/metrics",
    description="Current OR metrics snapshot (case status, cancellations, etc.).",
)
async def sim_metrics() -> str:
    return await _query("metrics")


@mcp.resource(
    "wardsim://scenarios",
    description="List of available scenario pack IDs.",
)
async def scenarios() -> str:
    return await _query("scenarios")


@mcp.resource(
    "wardsim://events",
    description="Recent simulation events for the current run.",
)
async def events() -> str:
    return await _query("events")


# ---------------------------------------------------------------------------
# Resource template — FHIR read-through proxy
# ---------------------------------------------------------------------------


@mcp.resource(
    "fhir://{resource_type}/{resource_id}",
    description="Read a single FHIR R4 resource by type and ID (e.g. Patient/123).",
)
async def fhir_resource(resource_type: str, resource_id: str) -> str:
    url = f"{_fhir_base_url}/{resource_type}/{resource_id}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=30.0)
    return resp.text
