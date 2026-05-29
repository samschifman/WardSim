# SPDX-License-Identifier: Apache-2.0
"""NATS adapter — wires NatsBridge to SimEngine events and ScenarioRunner commands.

Provides factory functions that connect the bridge to the engine's
``on_event`` callback (event publishing) and the runner's
``inject_command`` (command consumption via NATS request/reply).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

from wardsim_contracts.commands import CommandAccepted
from wardsim_contracts.events import Event

from .nats_bridge import EventBridge
from .scenario_runner import ScenarioRunner

logger = logging.getLogger(__name__)

SUBJECT_EVENT_PREFIX = "wardsim.event."
SUBJECT_CMD_PREFIX = "wardsim.cmd."


def make_event_publisher(bridge: EventBridge) -> Callable[[Event], None]:
    """Return an ``on_event`` callback that publishes events to NATS.

    Uses fire-and-forget publishing — the DB is the source of truth;
    NATS is the distribution channel.
    """

    def on_event(event: Event) -> None:
        subject = f"{SUBJECT_EVENT_PREFIX}{event.type.value}"
        data = event.model_dump_json(by_alias=True).encode()
        bridge.publish(subject, data)

    return on_event


def start_command_subscriber(
    bridge: Any,
    runner: ScenarioRunner,
) -> None:
    """Subscribe to ``wardsim.cmd.*`` and route commands to the runner.

    Each incoming NATS request is parsed, injected into the runner's
    command queue, and replied to with a ``CommandAccepted`` envelope
    containing the assigned command ID.
    """

    def handler(
        subject: str, data: bytes, reply: str | None
    ) -> bytes | None:
        name = subject.removeprefix(SUBJECT_CMD_PREFIX)
        if not name or name == subject:
            logger.warning("Invalid command subject: %s", subject)
            return _reject_reply("Invalid command subject")

        try:
            body: dict[str, Any] = json.loads(data) if data else {}
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("Bad command body on %s: %s", subject, exc)
            return _reject_reply(f"Invalid JSON body: {exc}")

        cmd_id = runner.inject_command(name, body)
        accepted = CommandAccepted(command_id=cmd_id)
        return accepted.model_dump_json(by_alias=True).encode()

    bridge.subscribe(f"{SUBJECT_CMD_PREFIX}*", handler)


def _reject_reply(reason: str) -> bytes:
    return json.dumps({"status": "rejected", "reason": reason}).encode()
