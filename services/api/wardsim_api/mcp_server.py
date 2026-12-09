# SPDX-License-Identifier: Apache-2.0
"""MCP server — agent-facing tools and resources over Streamable HTTP.

A thin façade over the same NATS services that the REST API uses
(ARCHITECTURE §4.4, DEVELOPMENT_PLAN Phase 8). Sim controls are
operator-only and intentionally excluded — agents can only submit
commands and read state.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

import httpx
from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError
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
    """Validate, submit a command to NATS, and return the reply JSON.

    Validation failures are returned as a structured rejection so agents
    get an actionable message instead of a raw exception.
    """
    try:
        cmd_name = CommandName(name)
        model_cls = COMMAND_BODY_MODELS.get(cmd_name)
        if model_cls is not None:
            model_cls.model_validate(body)
    except (ValueError, ValidationError) as exc:
        return json.dumps({"status": "rejected", "reason": str(exc)})
    reply = await _nats_request(f"{_CMD}{name}", body)
    return json.dumps(reply)


def _next_day(iso_date: str) -> str:
    """Return the next day as YYYY-MM-DD, handling month/year boundaries."""
    d = date.fromisoformat(iso_date)
    return (d + timedelta(days=1)).isoformat()


def _parse_fhir_datetime(value: Any) -> datetime:
    """Parse a FHIR datetime string into an aware datetime.

    Naive values (no offset) are assumed to be in the sim timezone so they
    remain comparable with the aware datetimes used elsewhere.
    """
    from wardsim_fhir.tz import sim_timezone

    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=sim_timezone())
    return dt


# ---------------------------------------------------------------------------
# Action tools — commands that modify simulation state
# ---------------------------------------------------------------------------


@mcp.tool(
    description=(
        "Assign a replacement staff member to a surgical case. Use this when "
        "a team member is unavailable (e.g. called in sick) and a replacement "
        "is needed. Clears the nurse-unavailable flag if active.\n\n"
        "Parameters:\n"
        "- appointment_id: The numeric FHIR ID of the Appointment (e.g. '733'). "
        "Do NOT include the resource type prefix — pass '733' not 'Appointment/733'. "
        "Find this via find_appointments (search by patient name or date).\n"
        "- practitioner_role_id: The numeric FHIR ID of the PractitionerRole to "
        "assign (e.g. '287'). Do NOT pass the practitioner's name. Find this via "
        "list_available_staff — use the 'role_id' field from the results.\n\n"
        "Returns: {status: 'applied', replacement_nurse: '...'} on success, "
        "or {status: 'rejected', reason: '...'} if the ID is invalid or "
        "surgery time has passed."
    )
)
async def assign_staff(appointment_id: str, practitioner_role_id: str) -> str:
    return await _submit_command(
        "assign_staff",
        {"appointmentId": appointment_id, "practitionerRoleId": practitioner_role_id},
    )


@mcp.tool(
    description=(
        "Cancel a surgical appointment with a reason.\n\n"
        "Parameters:\n"
        "- appointment_id: The numeric FHIR ID of the Appointment (e.g. '733'). "
        "Do NOT include 'Appointment/' prefix. "
        "Find this via find_appointments.\n"
        "- reason: Free-text reason for the cancellation "
        "(e.g. 'No replacement nurse available').\n\n"
        "Returns: The appointment status is set to 'cancelled' in FHIR."
    )
)
async def cancel_appointment(appointment_id: str, reason: str) -> str:
    return await _submit_command(
        "cancel_appointment",
        {"appointmentId": appointment_id, "reason": reason},
    )


@mcp.tool(
    description=(
        "Cancel an appointment and create a new one at a different time. "
        "Copies participants and service type from the original, cancels it, "
        "and books a new appointment at the specified time. Validates that "
        "the target OR has no conflicting appointments.\n\n"
        "Parameters:\n"
        "- appointment_id: The numeric FHIR ID of the Appointment to "
        "reschedule (e.g. '733'). Find this via find_appointments.\n"
        "- new_start: The new appointment start time as an ISO-8601 datetime "
        "string (e.g. '2026-06-12T07:30:00-04:00'). The original procedure "
        "duration is preserved automatically.\n"
        "- new_end: (Optional) The new appointment end time. If omitted, "
        "the original duration is used.\n"
        "- location_id: (Optional) Numeric FHIR ID of the target OR room "
        "(e.g. '5'). Find via list_available_slots → location_id field. "
        "If omitted, the original OR room is kept.\n"
        "- new_slot_id: (Optional) A Slot FHIR ID to read start/end from "
        "instead of specifying times directly. Most scenarios don't have "
        "free Slot resources — use new_start instead.\n\n"
        "Returns: {cancelled_appointment, new_appointment_id, new_start, "
        "new_end, location_id, or_name}. Returns {status: 'rejected'} if "
        "the target OR has a conflicting appointment at the requested time.\n\n"
        "Emits a single appointment.rescheduled event (NOT "
        "appointment.cancelled) — a successful reschedule will not appear "
        "on the event stream as a new cancellation disruption."
    )
)
async def reschedule_appointment(
    appointment_id: str,
    new_start: str | None = None,
    new_end: str | None = None,
    location_id: str | None = None,
    new_slot_id: str | None = None,
) -> str:
    body: dict[str, Any] = {"appointmentId": appointment_id}
    if new_start:
        body["newStart"] = new_start
    if new_end:
        body["newEnd"] = new_end
    if location_id:
        body["locationId"] = location_id
    if new_slot_id:
        body["newSlotId"] = new_slot_id
    return await _submit_command("reschedule_appointment", body)


@mcp.tool(
    description=(
        "Assign an alternate vendor rep to resolve an instrument delivery issue. "
        "Used in the knee_replacement scenario when the primary vendor rep is "
        "delayed.\n\n"
        "Parameters:\n"
        "- appointment_id: The numeric FHIR ID of the Appointment (e.g. '523'). "
        "Find this via find_appointments.\n"
        "- practitioner_id: (Optional) Numeric FHIR ID of the alternate rep's "
        "Practitioner resource. Find via list_available_staff.\n"
        "- organization_id: (Optional) Numeric FHIR ID of the vendor Organization."
    )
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


@mcp.tool(
    description=(
        "Swap an emergency procedure into an OR slot (emergency_addon scenario). "
        "Books the emergency appointment into the specified slot.\n\n"
        "Parameters:\n"
        "- slot_id: The numeric FHIR ID of the target Slot (e.g. '102').\n"
        "- appointment_id: The numeric FHIR ID of the emergency Appointment. "
        "Find this via find_appointments."
    )
)
async def swap_procedure_into_slot(slot_id: str, appointment_id: str) -> str:
    return await _submit_command(
        "swap_procedure_into_slot",
        {"slotId": slot_id, "appointmentId": appointment_id},
    )


@mcp.tool(
    description=(
        "Send a free-text communication message within the simulation.\n\n"
        "Parameters:\n"
        "- recipient_ref: FHIR reference of the recipient in 'Type/ID' format "
        "(e.g. 'Practitioner/287', 'PractitionerRole/103'). "
        "Find practitioner references via list_available_staff → "
        "'practitioner_reference' field.\n"
        "- payload: The message text to send."
    )
)
async def send_communication(recipient_ref: str, payload: str) -> str:
    return await _submit_command(
        "send_communication",
        {"recipientRef": recipient_ref, "payload": payload},
    )


# ---------------------------------------------------------------------------
# Query tools — structured FHIR lookups for agent decision-making
# ---------------------------------------------------------------------------


async def _fhir_search(
    resource_type: str,
    params: (dict[str, str] | list[tuple[str, str]] | None) = None,
) -> list[dict[str, Any]]:
    """Search FHIR and return the list of matching resources."""
    url = f"{_fhir_base_url}/{resource_type}"
    qs = list(params) if isinstance(params, list) else list((params or {}).items())
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            url,
            params=[(k, v) for k, v in qs],
            # Bypass HAPI's per-URL search-result cache (default 60s) so
            # agent decisions (free windows, staff availability) see writes
            # made moments earlier.
            headers={"Cache-Control": "no-cache"},
            timeout=30.0,
        )
    if resp.status_code >= 400:
        raise RuntimeError(f"FHIR search {resource_type} failed: HTTP {resp.status_code}")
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
    description=(
        "Get the current simulation state and run ID.\n\n"
        "Returns: {state: 'IDLE'|'SEEDING'|'RUNNING'|'PAUSED'|'COMPLETED'|'STOPPED', "
        "runId: '...' or null}"
    )
)
async def get_sim_state() -> str:
    return await _query("state")


@mcp.tool(
    description=(
        "Get the current simulation clock.\n\n"
        "Returns: {simTime: ISO-8601 datetime string, factor: number, running: boolean}. "
        "simTime is the current time within the simulation (not wall clock)."
    )
)
async def get_sim_clock() -> str:
    return await _query("clock")


@mcp.tool(
    description=(
        "Get OR performance metrics for the current simulation run.\n\n"
        "Returns the live scoreboard including:\n"
        "- runScore: aggregate score (0.0-1.0) measuring how well disruptions "
        "were handled. 1.0 = all saved, 0.0 = all cancelled.\n"
        "- caseOutcomes: per-disrupted-case breakdown with outcome "
        "(saved/rescheduled/cancelled), delay in minutes, and score.\n"
        "- utilizationPct: average OR utilization percentage.\n"
        "- turnoverMinAvg: average turnover time between cases in minutes.\n"
        "- cancellations: total cancelled appointments.\n"
        "- caseStatus: headline status of the focal case.\n"
        "- orUtilization: per-OR room utilization breakdown.\n\n"
        "Use this to evaluate the current effectiveness of your actions."
    )
)
async def get_metrics() -> str:
    return await _query("metrics")


@mcp.tool(
    description=(
        "Get historical run scorecards for comparing performance across "
        "simulation runs.\n\n"
        "Returns a list of completed run scorecards, each containing:\n"
        "- runId, scenarioId, completedAt, runScore, and the full final "
        "metrics snapshot.\n"
        "Use this to compare how different strategies performed.\n\n"
        "Parameters:\n"
        "- scenario_id: (Optional) Filter to a specific scenario.\n"
        "- limit: (Optional) Max number of scorecards to return (default 20)."
    )
)
async def get_scorecards(scenario_id: str = "", limit: int = 20) -> str:
    return await _query("scorecards", {"scenarioId": scenario_id, "limit": limit})


@mcp.tool(
    description=(
        "Get recent simulation events for the current run.\n\n"
        "Returns a list of domain events (flag.raised, appointment.cancelled, etc.) "
        "with timestamps, payloads, and causation info. Use this to understand what "
        "has happened in the simulation so far."
    )
)
async def get_events() -> str:
    return await _query("events")


@mcp.tool(
    description=(
        "Search for appointments by patient name, date, and/or status. Use this "
        "to find the appointment ID needed by other tools (assign_staff, "
        "cancel_appointment, get_case_details, etc.).\n\n"
        "Parameters:\n"
        "- family_name: (Optional) Patient's last/family name (e.g. 'Young'). "
        "Do NOT pass the full name here — use family_name for last name and "
        "given_name for first name separately.\n"
        "- given_name: (Optional) Patient's first/given name (e.g. 'Leonard').\n"
        "- date: (Optional) Date in YYYY-MM-DD format (e.g. '2026-06-10'). "
        "Filters to appointments on this date.\n"
        "- status: (Optional) Appointment status filter — 'booked', 'arrived', "
        "'fulfilled', 'cancelled'. Defaults to all statuses.\n\n"
        "Returns: Array of {appointment_id (use this for other tools), status, "
        "start, end, service_type, patient_name, participants}."
    )
)
async def find_appointments(
    family_name: str | None = None,
    given_name: str | None = None,
    date: str | None = None,
    status: str | None = None,
) -> str:
    params: list[tuple[str, str]] = [("_count", "50")]
    if family_name:
        params.append(("patient.family", family_name))
    if given_name:
        params.append(("patient.given", given_name))
    if date:
        next_d = _next_day(date)
        params.append(("date", f"ge{date}"))
        params.append(("date", f"lt{next_d}"))
    if status:
        params.append(("status", status))

    appointments = await _fhir_search("Appointment", params)

    result: list[dict[str, Any]] = []
    for a in appointments:
        patient_display = ""
        appt_participants: list[str] = []
        for p in a.get("participant", []):
            actor = p.get("actor", {})
            display = actor.get("display", actor.get("reference", ""))
            appt_participants.append(display)
            ref = actor.get("reference", "")
            if ref.startswith("Patient/"):
                patient_display = display

        svc = ""
        if a.get("serviceType"):
            st = a["serviceType"][0]
            svc = st.get("text") or (st.get("coding", [{}])[0].get("display", ""))

        result.append(
            {
                "appointment_id": a.get("id"),
                "status": a.get("status"),
                "start": a.get("start"),
                "end": a.get("end"),
                "service_type": svc,
                "patient_name": patient_display,
                "participants": appt_participants,
            }
        )

    return json.dumps(result, indent=2)


@mcp.tool(
    description=(
        "Get the care team for a surgical case. Returns the coordinator "
        "(charge nurse), surgeon, anesthesia provider, and nursing staff "
        "assigned to the case, with their roles and FHIR IDs.\n\n"
        "Parameters:\n"
        "- appointment_id: The numeric FHIR ID of the Appointment (e.g. '733'). "
        "Find this via find_appointments.\n\n"
        "Returns: {care_team_id, name, status, coordinator: {name, role_id, "
        "reference}, members: [{name, role, reference}]}. The coordinator is "
        "the person responsible for managing disruptions for this case."
    )
)
async def get_care_team(appointment_id: str) -> str:
    appt = await _fhir_read("Appointment", appointment_id)
    if appt.get("resourceType") == "OperationOutcome":
        return json.dumps({"error": f"Appointment/{appointment_id} not found"})

    patient_ref = None
    for p in appt.get("participant", []):
        ref = p.get("actor", {}).get("reference", "")
        if ref.startswith("Patient/"):
            patient_ref = ref
            break

    if not patient_ref:
        return json.dumps({"error": "No patient found on appointment"})

    care_teams = await _fhir_search(
        "CareTeam",
        {
            "subject": patient_ref,
            "status": "active",
            "_count": "10",
        },
    )

    if not care_teams:
        return json.dumps({"error": "No active CareTeam found for this patient"})

    ct = care_teams[0]
    coordinator: dict[str, Any] = {}
    members: list[dict[str, Any]] = []

    for p in ct.get("participant", []):
        member_ref = p.get("member", {}).get("reference", "")
        member_display = p.get("member", {}).get("display", member_ref)
        roles = p.get("role", [])

        role_display = ""
        is_coordinator = False
        for r in roles:
            for coding in r.get("coding", []):
                if coding.get("code") == "768820003":
                    is_coordinator = True
                    role_display = "Care coordinator"
                elif coding.get("code") == "PPRF":
                    role_display = "Surgeon (primary performer)"
                elif coding.get("code") == "SPRF":
                    role_display = "Anesthesia (secondary performer)"
                else:
                    role_display = coding.get("display", "")

        role_id = member_ref.split("/", 1)[-1] if "/" in member_ref else ""
        entry = {
            "name": member_display,
            "role": role_display,
            "reference": member_ref,
            "role_id": role_id,
        }

        if is_coordinator:
            coordinator = entry
        members.append(entry)

    result = {
        "care_team_id": ct.get("id"),
        "name": ct.get("name"),
        "status": ct.get("status"),
        "coordinator": coordinator,
        "members": members,
    }
    return json.dumps(result, indent=2)


@mcp.tool(
    description=(
        "List all operating rooms in the hospital. Use this to discover valid "
        "OR suite names for list_available_slots.\n\n"
        "Returns: Array of {name (e.g. 'OR Suite 2'), location_id, status}."
    )
)
async def list_or_rooms() -> str:
    locations = await _fhir_search("Location", {"type": "OR", "_count": "50"})
    result = [
        {
            "name": loc.get("name", ""),
            "location_id": loc.get("id", ""),
            "status": loc.get("status", ""),
        }
        for loc in locations
    ]
    return json.dumps(result, indent=2)


@mcp.tool(
    description=(
        "List available OR time slots for a given date. Returns each OR room "
        "with its booked appointments and free time windows.\n\n"
        "Parameters:\n"
        "- date: Date in YYYY-MM-DD format (e.g. '2026-06-10').\n"
        "- or_suite: (Optional) Filter by OR room name, e.g. 'OR Suite 2'. "
        "Use list_or_rooms to discover valid names. "
        "If omitted, returns all OR rooms.\n\n"
        "Returns: Array of {or_suite, location_id, booked_slots: "
        "[{appointment_id, start, end, status}], free_windows: "
        "[{start, end, duration_min}], total_booked}. "
        "free_windows shows gaps between bookings during OR hours (07:00–17:00)."
    )
)
async def list_available_slots(date: str, or_suite: str | None = None) -> str:
    locations = await _fhir_search("Location", {"type": "OR", "_count": "50"})
    if or_suite:
        locations = [loc for loc in locations if loc.get("name", "") == or_suite]

    next_date = _next_day(date)
    appointments = await _fhir_search(
        "Appointment",
        [
            ("date", f"ge{date}"),
            ("date", f"lt{next_date}"),
            ("_count", "500"),
        ],
    )

    result: list[dict[str, Any]] = []
    for loc in locations:
        loc_ref = f"Location/{loc['id']}"
        loc_appts = [
            a
            for a in appointments
            if any(p.get("actor", {}).get("reference") == loc_ref for p in a.get("participant", []))
            and a.get("status") not in ("cancelled", "noshow")
        ]
        booked = [
            {
                "appointment_id": a.get("id"),
                "start": a.get("start"),
                "end": a.get("end"),
                "status": a.get("status"),
            }
            for a in loc_appts
            if a.get("start") and a.get("end")
        ]
        booked.sort(key=lambda b: str(b["start"] or ""))

        free_windows = _compute_free_windows(date, booked)

        result.append(
            {
                "or_suite": loc.get("name"),
                "location_id": loc["id"],
                "booked_slots": booked,
                "free_windows": free_windows,
                "total_booked": len(booked),
            }
        )

    return json.dumps(result, indent=2)


def _compute_free_windows(
    date: str,
    booked: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compute free time windows between bookings during OR hours (07:00–17:00)."""
    from wardsim_fhir.tz import sim_timezone

    tz = sim_timezone()
    day_start = datetime.fromisoformat(f"{date}T07:00:00").replace(tzinfo=tz)
    day_end = datetime.fromisoformat(f"{date}T17:00:00").replace(tzinfo=tz)

    occupied: list[tuple[datetime, datetime]] = []
    for slot in booked:
        try:
            s = _parse_fhir_datetime(slot["start"])
            e = _parse_fhir_datetime(slot["end"])
            occupied.append((s, e))
        except (ValueError, KeyError):
            continue
    occupied.sort(key=lambda x: x[0])

    windows: list[dict[str, Any]] = []
    cursor = day_start
    for occ_start, occ_end in occupied:
        if occ_start > cursor:
            gap_min = (occ_start - cursor).total_seconds() / 60
            if gap_min >= 15:
                windows.append(
                    {
                        "start": cursor.isoformat(),
                        "end": occ_start.isoformat(),
                        "duration_min": int(gap_min),
                    }
                )
        if occ_end > cursor:
            cursor = occ_end
    if cursor < day_end:
        gap_min = (day_end - cursor).total_seconds() / 60
        if gap_min >= 15:
            windows.append(
                {
                    "start": cursor.isoformat(),
                    "end": day_end.isoformat(),
                    "duration_min": int(gap_min),
                }
            )
    return windows


@mcp.tool(
    description=(
        "List staff available for a given role on a date. Returns practitioners "
        "with their role IDs, specialties, and current appointment load.\n\n"
        "Parameters:\n"
        "- role: Staff role code. Valid values:\n"
        "  Role codes (search by role):\n"
        "    'doctor' — surgeons, anesthesiologists, physician assistants\n"
        "    'nurse' — circulating nurses, scrub techs, charge nurses, "
        "vendor reps, PACU/pre-op nurses, SPD techs\n"
        "  Specialty codes (search by specialty, SNOMED CT):\n"
        "    '394609007' — General surgery\n"
        "    '394801008' — Trauma and orthopaedics\n"
        "    '394586005' — Gynaecology\n"
        "    '394577000' — Anaesthetics\n"
        "  NOTE: Vendor reps are coded as 'nurse' role with text "
        "'Vendor Representative'. To find vendor reps, search with "
        "role='nurse' and look for entries with 'Vendor' in their "
        "specialty or display name.\n"
        "- date: Date in YYYY-MM-DD format (e.g. '2026-06-10').\n"
        "- start_time: (Optional) ISO-8601 datetime. If provided with "
        "end_time, only returns staff with no conflicting bookings in "
        "that window. Each result includes 'available_in_window'.\n"
        "- end_time: (Optional) ISO-8601 datetime. Used with start_time.\n\n"
        "Returns: Array of {practitioner: display name, practitioner_reference: "
        "'Practitioner/ID', role_id: numeric PractitionerRole ID (use this for "
        "assign_staff), specialty, appointments_on_date, booked_times, "
        "available_in_window (if start_time/end_time provided)}.\n\n"
        "IMPORTANT: The 'role_id' field is the numeric ID you pass to assign_staff "
        "as practitioner_role_id."
    )
)
async def list_available_staff(
    role: str,
    date: str,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    roles = await _fhir_search(
        "PractitionerRole",
        {
            "role": role,
            "active": "true",
            "_count": "100",
        },
    )
    if not roles:
        roles = await _fhir_search(
            "PractitionerRole",
            {
                "specialty": role,
                "active": "true",
                "_count": "100",
            },
        )

    next_date = _next_day(date)
    appointments = await _fhir_search(
        "Appointment",
        [
            ("date", f"ge{date}"),
            ("date", f"lt{next_date}"),
            ("status", "booked,arrived"),
            ("_count", "500"),
        ],
    )

    unavailable_slots = await _fhir_search(
        "Slot",
        [
            ("start", f"ge{date}"),
            ("start", f"lt{next_date}"),
            ("status", "busy-unavailable"),
            ("_count", "500"),
        ],
    )
    unavailable_schedules: set[str] = set()
    for slot in unavailable_slots:
        sched_ref = slot.get("schedule", {}).get("reference", "")
        if sched_ref:
            unavailable_schedules.add(sched_ref)

    schedules: dict[str, str] = {}
    if unavailable_schedules:
        all_schedules = await _fhir_search("Schedule", [("_count", "500")])
        for sched in all_schedules:
            sched_ref = f"Schedule/{sched.get('id', '')}"
            for actor in sched.get("actor", []):
                actor_ref = actor.get("reference", "")
                if actor_ref.startswith("PractitionerRole/"):
                    schedules[actor_ref] = sched_ref

    result: list[dict[str, Any]] = []
    for pr in roles:
        pract_ref = pr.get("practitioner", {}).get("reference", "")
        pract_display = pr.get("practitioner", {}).get("display", pract_ref)
        pr_ref = f"PractitionerRole/{pr['id']}"

        sched_ref = schedules.get(pr_ref, "")
        if sched_ref in unavailable_schedules:
            continue

        booked = [
            a
            for a in appointments
            if any(
                p.get("actor", {}).get("reference") in (pract_ref, pr_ref)
                for p in a.get("participant", [])
            )
        ]

        specialty = ""
        if pr.get("specialty"):
            sp = pr["specialty"][0]
            specialty = sp.get("text") or (sp.get("coding", [{}])[0].get("display", ""))

        role_text = ""
        if pr.get("code"):
            role_text = pr["code"][0].get("text", "")

        booked_times = [
            {"start": a.get("start"), "end": a.get("end")} for a in booked if a.get("start")
        ]

        entry: dict[str, Any] = {
            "practitioner": pract_display,
            "practitioner_reference": pract_ref,
            "role_id": pr["id"],
            "role_text": role_text,
            "specialty": specialty,
            "appointments_on_date": len(booked),
            "booked_times": booked_times,
        }

        if start_time and end_time:
            window_ok = _is_available_in_window(
                booked_times,
                start_time,
                end_time,
            )
            entry["available_in_window"] = window_ok

        result.append(entry)

    return json.dumps(result, indent=2)


def _is_available_in_window(
    booked_times: list[dict[str, Any]],
    window_start: str,
    window_end: str,
) -> bool:
    """Check if a practitioner has no overlapping bookings in a time window."""
    try:
        ws = _parse_fhir_datetime(window_start)
        we = _parse_fhir_datetime(window_end)
    except ValueError:
        return True
    for bt in booked_times:
        try:
            bs = _parse_fhir_datetime(bt["start"])
            be = _parse_fhir_datetime(bt["end"])
        except (ValueError, KeyError):
            continue
        if bs < we and be > ws:
            return False
    return True


@mcp.tool(
    description=(
        "Get detailed information about a surgical case by appointment ID. "
        "Returns patient demographics, procedure, surgeon, OR room, care team, "
        "active flags, and devices.\n\n"
        "Parameters:\n"
        "- appointment_id: The numeric FHIR ID of the Appointment (e.g. '733'). "
        "Do NOT include the 'Appointment/' prefix. "
        "Find this via find_appointments (search by patient name or date).\n\n"
        "Returns: {appointment_id, status, start, end, service_type, patient: "
        "{id, name, gender, birthDate}, surgeon, or_room, participants, "
        "active_flags, devices_in_or}."
    )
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
        elif any(t.get("coding", [{}])[0].get("code") == "PPRF" for t in p.get("type", [])):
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
        all_flags = await _fhir_search("Flag", {"subject": patient_ref})
        active_flags = [f for f in all_flags if f.get("status") == "active"]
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
        service_type = st.get("text") or (st.get("coding", [{}])[0].get("display", ""))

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
