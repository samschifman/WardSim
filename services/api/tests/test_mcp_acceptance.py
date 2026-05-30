# SPDX-License-Identifier: Apache-2.0
"""MCP acceptance tests — verify tools/resources via the MCP SDK client.

Requires NATS and sim-engine running; skipped in default ``make ci``.
"""

from __future__ import annotations

import asyncio

import pytest

pytestmark = pytest.mark.integration


async def _run_mcp_listing() -> None:
    """Connect to the MCP server, list tools and resources, and verify
    the expected agent-facing surface is present.
    """
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    url = "http://localhost:8000/mcp/mcp"
    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            tool_names = {t.name for t in tools.tools}
            expected_tools = {
                "reschedule_appointment",
                "assign_alternate_rep",
                "swap_procedure_into_slot",
                "assign_staff",
                "send_communication",
                "cancel_appointment",
            }
            assert expected_tools.issubset(tool_names), (
                f"Missing tools: {expected_tools - tool_names}"
            )

            resources = await session.list_resources()
            resource_uris = {str(r.uri) for r in resources.resources}
            expected_resources = {
                "wardsim://sim/state",
                "wardsim://sim/clock",
                "wardsim://sim/metrics",
                "wardsim://scenarios",
                "wardsim://events",
            }
            assert expected_resources.issubset(resource_uris), (
                f"Missing resources: {expected_resources - resource_uris}"
            )

            templates = await session.list_resource_templates()
            template_uris = {
                str(t.uriTemplate) for t in templates.resourceTemplates
            }
            assert "fhir://{resource_type}/{resource_id}" in template_uris


def test_mcp_tool_and_resource_listing() -> None:
    asyncio.run(_run_mcp_listing())
