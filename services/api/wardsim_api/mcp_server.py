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


@mcp.tool(
    description="Cancel an appointment for rescheduling. Note: this cancels the "
    "current appointment but does not create a new one in the target slot."
)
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
# Query tools — structured FHIR lookups for agent decision-making
# ---------------------------------------------------------------------------


async def _fhir_search(
    resource_type: str,
    params: (
        dict[str, str] | list[tuple[str, str]] | None
    ) = None,
) -> list[dict[str, Any]]:
    """Search FHIR and return the list of matching resources."""
    url = f"{_fhir_base_url}/{resource_type}"
    qs = (
        list(params) if isinstance(params, list) else list((params or {}).items())
    )
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            url, params=[(k, v) for k, v in qs], timeout=30.0,
        )
    bundle: dict[str, Any] = resp.json()
    return [e["resource"] for e in bundle.get("entry", [])]


async def _fhir_read(resource_type: str, resource_id: str) -> dict[str, Any]:
    """Read a single FHIR resource."""
    url = f"{_fhir_base_url}/{resource_type}/{resource_id}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=30.0)
    result: dict[str, Any] = resp.json()
    return result


@mcp.tool(
    description="List available OR time slots for a given date. Returns each OR "
    "room with its schedule and booked/free time windows. Date format: YYYY-MM-DD. "
    "Optionally filter by OR suite name (e.g. 'OR Suite 2')."
)
async def list_available_slots(date: str, or_suite: str | None = None) -> str:
    locations = await _fhir_search("Location", {"type": "OR", "_count": "50"})
    if or_suite:
        locations = [
            loc for loc in locations if loc.get("name", "") == or_suite
        ]

    appointments = await _fhir_search("Appointment", [
        ("date", f"ge{date}"),
        ("date", f"lt{date[:8]}{int(date[8:10]) + 1:02d}"),
        ("_count", "500"),
    ])

    result: list[dict[str, Any]] = []
    for loc in locations:
        loc_ref = f"Location/{loc['id']}"
        loc_appts = [
            a for a in appointments
            if any(
                p.get("actor", {}).get("reference") == loc_ref
                for p in a.get("participant", [])
            )
            and a.get("status") not in ("cancelled", "noshow")
        ]
        booked = [
            {"start": a.get("start"), "end": a.get("end"), "status": a.get("status")}
            for a in loc_appts
            if a.get("start") and a.get("end")
        ]
        booked.sort(key=lambda b: str(b["start"] or ""))
        result.append({
            "or_suite": loc.get("name"),
            "location_id": loc["id"],
            "booked_slots": booked,
            "total_booked": len(booked),
        })

    return json.dumps(result, indent=2)


@mcp.tool(
    description="List staff available for a given role on a date. Role can be "
    "'doctor', 'nurse', or a SNOMED specialty code. Returns practitioners with "
    "their shift schedules and current appointment load. Date format: YYYY-MM-DD."
)
async def list_available_staff(
    role: str, date: str, time: str | None = None
) -> str:
    roles = await _fhir_search("PractitionerRole", {
        "role": role, "active": "true", "_count": "100",
    })
    if not roles:
        roles = await _fhir_search("PractitionerRole", {
            "specialty": role, "active": "true", "_count": "100",
        })

    appointments = await _fhir_search("Appointment", [
        ("date", f"ge{date}"),
        ("date", f"lt{date[:8]}{int(date[8:10]) + 1:02d}"),
        ("status", "booked,arrived"),
        ("_count", "500"),
    ])

    result: list[dict[str, Any]] = []
    for pr in roles:
        pract_ref = pr.get("practitioner", {}).get("reference", "")
        pract_display = pr.get("practitioner", {}).get("display", pract_ref)
        pr_ref = f"PractitionerRole/{pr['id']}"

        booked = [
            a for a in appointments
            if any(
                p.get("actor", {}).get("reference") in (pract_ref, pr_ref)
                for p in a.get("participant", [])
            )
        ]

        specialty = ""
        if pr.get("specialty"):
            sp = pr["specialty"][0]
            specialty = (
                sp.get("text")
                or (sp.get("coding", [{}])[0].get("display", ""))
            )

        result.append({
            "practitioner": pract_display,
            "practitioner_reference": pract_ref,
            "role_id": pr["id"],
            "specialty": specialty,
            "appointments_on_date": len(booked),
            "booked_times": [
                {"start": a.get("start"), "end": a.get("end")}
                for a in booked if a.get("start")
            ],
        })

    return json.dumps(result, indent=2)


@mcp.tool(
    description="Get detailed information about a surgical case by appointment ID. "
    "Returns patient demographics, procedure, surgeon, OR room, status, active "
    "flags, and instruments. Pass the numeric FHIR ID (e.g. '523')."
)
async def get_case_details(appointment_id: str) -> str:
    appt = await _fhir_read("Appointment", appointment_id)
    if appt.get("resourceType") == "OperationOutcome":
        return json.dumps({"error": f"Appointment/{appointment_id} not found"})

    patient_ref = None
    surgeon_ref = None
    or_ref = None
    participants: list[dict[str, str]] = []

    for p in appt.get("participant", []):
        actor = p.get("actor", {})
        ref = actor.get("reference", "")
        display = actor.get("display", ref)
        participants.append({"reference": ref, "display": display})
        if ref.startswith("Patient/"):
            patient_ref = ref
        elif ref.startswith("Location/"):
            or_ref = ref
        elif any(
            t.get("coding", [{}])[0].get("code") == "PPRF"
            for t in p.get("type", [])
        ):
            surgeon_ref = ref

    patient_info: dict[str, Any] = {}
    if patient_ref:
        rt, rid = patient_ref.split("/", 1)
        patient = await _fhir_read(rt, rid)
        name = patient.get("name", [{}])[0]
        patient_info = {
            "id": patient.get("id"),
            "name": f"{' '.join(name.get('given', []))} {name.get('family', '')}".strip(),
            "gender": patient.get("gender"),
            "birthDate": patient.get("birthDate"),
        }

    flags: list[dict[str, str]] = []
    if patient_ref:
        active_flags = await _fhir_search("Flag", {
            "subject": patient_ref, "status": "active",
        })
        flags = [
            {
                "id": f.get("id", ""),
                "code": f.get("code", {}).get("text", ""),
                "status": f.get("status", ""),
            }
            for f in active_flags
        ]

    devices: list[dict[str, str]] = []
    if or_ref:
        or_devices = await _fhir_search("Device", {"location": or_ref})
        devices = [
            {
                "id": d.get("id", ""),
                "type": d.get("type", {}).get("text", ""),
                "status": d.get("status", ""),
            }
            for d in or_devices
        ]

    service_type = ""
    if appt.get("serviceType"):
        st = appt["serviceType"][0]
        service_type = st.get("text") or (
            st.get("coding", [{}])[0].get("display", "")
        )

    result = {
        "appointment_id": appointment_id,
        "status": appt.get("status"),
        "start": appt.get("start"),
        "end": appt.get("end"),
        "service_type": service_type,
        "patient": patient_info,
        "surgeon": surgeon_ref,
        "or_room": or_ref,
        "participants": participants,
        "active_flags": flags,
        "devices_in_or": devices,
    }
    return json.dumps(result, indent=2)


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
