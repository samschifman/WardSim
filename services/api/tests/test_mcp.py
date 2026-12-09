# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the MCP server — tools, resources, and FHIR template.

Uses mocked NATS and httpx so no external services are needed.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from wardsim_api import mcp_server


def _run(coro: Any) -> Any:
    return asyncio.run(coro)


def _mock_nc(reply_data: dict[str, Any]) -> AsyncMock:
    nc = AsyncMock()
    msg = MagicMock()
    msg.data = json.dumps(reply_data).encode()
    nc.request.return_value = msg
    return nc


def _with_nc(reply_data: dict[str, Any]) -> AsyncMock:
    nc = _mock_nc(reply_data)
    mcp_server.set_nats(nc)
    return nc


class TestTools:
    def teardown_method(self) -> None:
        mcp_server.set_nats(None)

    def test_reschedule_appointment(self) -> None:
        nc = _with_nc({"commandId": "cmd_1", "status": "accepted"})

        result = _run(
            mcp_server.reschedule_appointment(
                "Appt/1",
                new_start="2026-06-12T07:30:00",
            )
        )

        subject = nc.request.call_args[0][0]
        assert subject == "wardsim.cmd.reschedule_appointment"
        body = json.loads(nc.request.call_args[0][1])
        assert body["appointmentId"] == "Appt/1"
        assert body["newStart"] == "2026-06-12T07:30:00"
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_1"

    def test_assign_alternate_rep(self) -> None:
        nc = _with_nc({"commandId": "cmd_2", "status": "accepted"})

        result = _run(mcp_server.assign_alternate_rep("Appt/1", organization_id="Org/3"))

        body = json.loads(nc.request.call_args[0][1])
        assert body["appointmentId"] == "Appt/1"
        assert body["organizationId"] == "Org/3"
        assert "practitionerId" not in body
        parsed = json.loads(result)
        assert parsed["status"] == "accepted"

    def test_swap_procedure_into_slot(self) -> None:
        nc = _with_nc({"commandId": "cmd_3", "status": "accepted"})

        result = _run(mcp_server.swap_procedure_into_slot("Slot/1", "Appt/1"))

        body = json.loads(nc.request.call_args[0][1])
        assert body["slotId"] == "Slot/1"
        assert body["appointmentId"] == "Appt/1"
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_3"

    def test_assign_staff(self) -> None:
        nc = _with_nc({"commandId": "cmd_4", "status": "accepted"})

        result = _run(mcp_server.assign_staff("Appt/1", "PractRole/5"))

        body = json.loads(nc.request.call_args[0][1])
        assert body["appointmentId"] == "Appt/1"
        assert body["practitionerRoleId"] == "PractRole/5"
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_4"

    def test_send_communication(self) -> None:
        nc = _with_nc({"commandId": "cmd_5", "status": "accepted"})

        result = _run(mcp_server.send_communication("Practitioner/1", "Please report to OR 2"))

        body = json.loads(nc.request.call_args[0][1])
        assert body["recipientRef"] == "Practitioner/1"
        assert body["payload"] == "Please report to OR 2"
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_5"

    def test_cancel_appointment(self) -> None:
        nc = _with_nc({"commandId": "cmd_6", "status": "accepted"})

        result = _run(mcp_server.cancel_appointment("Appt/1", "Patient request"))

        body = json.loads(nc.request.call_args[0][1])
        assert body["appointmentId"] == "Appt/1"
        assert body["reason"] == "Patient request"
        parsed = json.loads(result)
        assert parsed["commandId"] == "cmd_6"

    def test_tool_returns_error_when_nats_disconnected(self) -> None:
        mcp_server.set_nats(None)

        result = _run(mcp_server.reschedule_appointment("Appt/1", "Slot/2"))

        parsed = json.loads(result)
        assert parsed["status"] == "error"
        assert "NATS not connected" in parsed["reason"]


class TestResources:
    def teardown_method(self) -> None:
        mcp_server.set_nats(None)

    def test_sim_state(self) -> None:
        nc = _with_nc({"state": "RUNNING", "runId": "run_1"})

        result = _run(mcp_server.sim_state())

        subject = nc.request.call_args[0][0]
        assert subject == "wardsim.query.state"
        parsed = json.loads(result)
        assert parsed["state"] == "RUNNING"
        assert parsed["runId"] == "run_1"

    def test_sim_clock(self) -> None:
        nc = _with_nc(
            {
                "simTime": "2026-06-01T12:00:00+00:00",
                "factor": 60.0,
                "running": True,
            }
        )

        result = _run(mcp_server.sim_clock())

        subject = nc.request.call_args[0][0]
        assert subject == "wardsim.query.clock"
        parsed = json.loads(result)
        assert parsed["factor"] == 60.0

    def test_sim_metrics(self) -> None:
        nc = _with_nc({"caseStatus": "on_track", "cancellations": 0})

        result = _run(mcp_server.sim_metrics())

        subject = nc.request.call_args[0][0]
        assert subject == "wardsim.query.metrics"
        parsed = json.loads(result)
        assert parsed["caseStatus"] == "on_track"

    def test_scenarios(self) -> None:
        nc = _with_nc({"scenarios": ["knee_replacement", "hip"]})

        result = _run(mcp_server.scenarios())

        subject = nc.request.call_args[0][0]
        assert subject == "wardsim.query.scenarios"
        parsed = json.loads(result)
        assert "knee_replacement" in parsed["scenarios"]

    def test_events(self) -> None:
        nc = _with_nc({"events": [{"id": "evt_1"}]})

        result = _run(mcp_server.events())

        subject = nc.request.call_args[0][0]
        assert subject == "wardsim.query.events"
        parsed = json.loads(result)
        assert len(parsed["events"]) == 1


class TestFHIRTemplate:
    def test_fhir_resource_proxy(self) -> None:
        mcp_server.set_fhir_base_url("http://localhost:8080/fhir")

        mock_resp = MagicMock()
        mock_resp.text = json.dumps({"resourceType": "Patient", "id": "123"})

        with patch("wardsim_api.mcp_server.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get.return_value = mock_resp
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = _run(mcp_server.fhir_resource("Patient", "123"))

        mock_client.get.assert_called_once_with(
            "http://localhost:8080/fhir/Patient/123", timeout=30.0
        )
        parsed = json.loads(result)
        assert parsed["resourceType"] == "Patient"
        assert parsed["id"] == "123"
