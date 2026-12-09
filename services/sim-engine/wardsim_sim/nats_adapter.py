# SPDX-License-Identifier: Apache-2.0
"""NATS adapter — wires NatsBridge to SimEngine events and ScenarioRunner commands.

Provides factory functions that connect the bridge to the engine's
``on_event`` callback (event publishing), the runner's
``inject_command`` (command consumption via NATS request/reply),
and control/query subjects for remote operation by the API service.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from wardsim_contracts.commands import CommandAccepted
from wardsim_contracts.events import Event

from wardsim_contracts import RunState

from .engine import SimEngine
from .nats_bridge import EventBridge
from .pack_loader import discover_packs
from .scenario_runner import ScenarioRunner

logger = logging.getLogger(__name__)

SUBJECT_EVENT_PREFIX = "wardsim.event."
SUBJECT_CMD_PREFIX = "wardsim.cmd."
SUBJECT_CTRL_PREFIX = "wardsim.ctrl."
SUBJECT_QUERY_PREFIX = "wardsim.query."


def make_event_publisher(bridge: EventBridge) -> Callable[[Event], None]:
    """Return an ``on_event`` callback that publishes events to NATS.

    Uses fire-and-forget publishing — the DB is the source of truth;
    NATS is the distribution channel.
    """

    def on_event(event: Event) -> None:
        subject = f"{SUBJECT_EVENT_PREFIX}{event.type.value}"
        data = event.model_dump_json(by_alias=True).encode()
        logger.debug("Publishing event %s to %s", event.id, subject)
        bridge.publish(subject, data)

    return on_event


# How long the command subscriber waits for the apply-time outcome before
# falling back to an "accepted" reply. Must stay below the API's NATS
# request timeout (10s) so the reply always arrives.
COMMAND_RESULT_WAIT_SECONDS = 8.0


def start_command_subscriber(
    bridge: Any,
    runner: ScenarioRunner,
) -> None:
    """Subscribe to ``wardsim.cmd.*`` and route commands to the runner.

    Each incoming NATS request is parsed and injected into the runner's
    command queue. When the run is active, the handler waits briefly for
    the apply-time outcome and replies with it — so callers get the
    authoritative result (including validation rejections) instead of an
    optimistic acceptance. If the outcome isn't available in time (e.g.
    the sim is paused), the reply falls back to ``CommandAccepted``.
    """

    def handler(subject: str, data: bytes, reply: str | None) -> bytes | None:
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

        if runner.engine.state is RunState.RUNNING:
            result = runner.wait_for_result(cmd_id, timeout=COMMAND_RESULT_WAIT_SECONDS)
            if result is not None:
                return json.dumps({"commandId": cmd_id, **result}).encode()

        accepted = CommandAccepted(command_id=cmd_id)
        return accepted.model_dump_json(by_alias=True).encode()

    bridge.subscribe(f"{SUBJECT_CMD_PREFIX}*", handler)


def _reject_reply(reason: str) -> bytes:
    return json.dumps({"status": "rejected", "reason": reason}).encode()


class _ScenarioSelection:
    """Holds the scenario selection for the next ``start`` control command."""

    def __init__(self) -> None:
        self.pack_id: str = "knee_replacement"
        self.overrides: dict[str, Any] = {}
        self.factor: float | None = None
        self.rng_seed: int | None = None


def start_control_subscriber(
    bridge: Any,
    runner: ScenarioRunner,
    engine: SimEngine,
    scenarios_dir: Path,
) -> _ScenarioSelection:
    """Subscribe to ``wardsim.ctrl.*`` and dispatch control operations.

    Returns the mutable :class:`_ScenarioSelection` so callers can inspect
    or pre-populate the selected scenario.
    """
    selection = _ScenarioSelection()

    def handler(subject: str, data: bytes, reply: str | None) -> bytes | None:
        action = subject.removeprefix(SUBJECT_CTRL_PREFIX)
        if not action or action == subject:
            return _error_reply("Unknown control subject")

        try:
            body: dict[str, Any] = json.loads(data) if data else {}
        except (json.JSONDecodeError, ValueError):
            return _error_reply("Invalid JSON body")

        try:
            return _dispatch_control(action, body, runner, engine, selection, scenarios_dir)
        except Exception as exc:
            logger.exception("Control handler error on %s", subject)
            return _error_reply(str(exc))

    bridge.subscribe(f"{SUBJECT_CTRL_PREFIX}*", handler)
    return selection


def _dispatch_control(
    action: str,
    body: dict[str, Any],
    runner: ScenarioRunner,
    engine: SimEngine,
    selection: _ScenarioSelection,
    scenarios_dir: Path,
) -> bytes:
    if action == "select_scenario":
        selection.pack_id = body.get("scenario", selection.pack_id)
        selection.overrides = body.get("overrides", {})
        selection.factor = body.get("factor")
        selection.rng_seed = body.get("rngSeed")
        return _ok_reply()

    if action == "start":
        run_id = runner.load_and_start(
            selection.pack_id,
            overrides=selection.overrides or None,
            factor=selection.factor,
            rng_seed=selection.rng_seed,
        )
        return _ok_reply(runId=run_id)

    if action == "stop":
        engine.stop()
        return _ok_reply()

    if action == "pause":
        engine.pause()
        return _ok_reply()

    if action == "resume":
        engine.resume()
        return _ok_reply()

    if action == "step":
        advanced = engine.step()
        return _ok_reply(advanced=advanced)

    if action == "reset":
        engine.reset()
        runner.reset()
        return _ok_reply()

    if action == "set_factor":
        factor = body.get("factor")
        if factor is None:
            return _error_reply("Missing 'factor' in body")
        engine.set_factor(float(factor))
        return _ok_reply()

    return _error_reply(f"Unknown control action: {action}")


def start_query_responder(
    bridge: Any,
    runner: ScenarioRunner,
    engine: SimEngine,
    scenarios_dir: Path,
) -> None:
    """Subscribe to ``wardsim.query.*`` and return engine/runner state."""

    def handler(subject: str, data: bytes, reply: str | None) -> bytes | None:
        query = subject.removeprefix(SUBJECT_QUERY_PREFIX)
        if not query or query == subject:
            return _error_reply("Unknown query subject")

        try:
            body: dict[str, Any] = json.loads(data) if data else {}
        except (json.JSONDecodeError, ValueError):
            body = {}

        try:
            return _dispatch_query(query, body, runner, engine, scenarios_dir)
        except Exception as exc:
            logger.exception("Query handler error on %s", subject)
            return _error_reply(str(exc))

    bridge.subscribe(f"{SUBJECT_QUERY_PREFIX}*", handler)


def _dispatch_query(
    query: str,
    body: dict[str, Any],
    runner: ScenarioRunner,
    engine: SimEngine,
    scenarios_dir: Path,
) -> bytes:
    if query == "state":
        manifest = runner.manifest
        return json.dumps(
            {
                "state": engine.state.value,
                "runId": engine.run_id,
                "scenarioId": manifest.id if manifest else None,
                "scenarioName": manifest.name if manifest else None,
            }
        ).encode()

    if query == "clock":
        from datetime import datetime

        from wardsim_fhir.tz import sim_timezone

        sim_time_val = engine.sim_time
        tz = sim_timezone()
        return json.dumps(
            {
                "simTime": datetime.fromtimestamp(sim_time_val, tz=tz).isoformat(),
                "factor": engine._factor,
                "running": engine.state.value == "RUNNING",
                "timezone": str(tz),
            }
        ).encode()

    if query == "metrics":
        snapshot = runner.metrics.snapshot
        return snapshot.model_dump_json(by_alias=True).encode()

    if query == "scenarios":
        packs = discover_packs(scenarios_dir)
        return json.dumps({"scenarios": packs}).encode()

    if query == "events":
        run_id = engine.run_id
        if run_id is None:
            return json.dumps({"events": []}).encode()
        since_seq = int(body.get("since", 0))
        limit = int(body.get("limit", 5000))
        events = engine.get_events(run_id, since_seq=since_seq, limit=limit)
        return json.dumps({"events": events}).encode()

    if query == "scorecards":
        from .persistence import query_scorecards

        scenario_id = body.get("scenarioId", "")
        limit = int(body.get("limit", 20))
        with engine._db_lock:  # noqa: SLF001
            cards = query_scorecards(
                engine._session,
                scenario_id,
                limit=limit,  # noqa: SLF001
            )
        return json.dumps({"scorecards": cards}).encode()

    return _error_reply(f"Unknown query: {query}")


def _ok_reply(**extra: Any) -> bytes:
    return json.dumps({"status": "ok", **extra}).encode()


def _error_reply(reason: str) -> bytes:
    return json.dumps({"status": "error", "reason": reason}).encode()
