# SPDX-License-Identifier: Apache-2.0
"""sim-engine daemon — starts a scenario, connects to NATS, and runs to completion.

Reads configuration from environment variables (12-factor). When NATS is
available, events are published and commands are consumed over the bus.
Without NATS, the engine runs headless with in-process command injection only.
"""

from __future__ import annotations

import json as _json
import logging
import os
import signal
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

from wardsim_contracts import RunState

from .effects import DryRunFHIRBackend, FHIRBackend, LiveFHIRBackend
from .engine import SimEngine
from .health import start_health_server
from .nats_adapter import (
    make_event_publisher,
    start_command_subscriber,
    start_control_subscriber,
    start_query_responder,
)
from .nats_bridge import NatsBridge, NullBridge
from .scenario_runner import ScenarioRunner

logger = logging.getLogger(__name__)


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return _json.dumps(
            {
                "timestamp": datetime.fromtimestamp(
                    record.created, tz=UTC
                ).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "service": "sim-engine",
            }
        )


def _configure_logging() -> None:
    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
    log_format = os.environ.get("LOG_FORMAT", "text").lower()
    handler = logging.StreamHandler()
    if log_format == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
    logging.root.handlers.clear()
    logging.root.addHandler(handler)
    logging.root.setLevel(log_level)


_DEFAULT_SCENARIOS_DIR = str(
    Path(__file__).resolve().parents[2] / ".." / "scenarios"
)


def main() -> int:
    """Run the sim-engine daemon."""
    # Which engine this service hosts. The v0.5 engine is the default until it is retired
    # (docs/full-hospital/DEVELOPMENT_PLAN.md, phases H3 and H22).
    if os.environ.get("WARDSIM_ENGINE", "v05").lower() == "hospital":
        from wardsim_engine.main import main as hospital_main

        return hospital_main()

    _configure_logging()

    db_url = os.environ.get("WARDSIM_DB_URL", "sqlite:///:memory:")
    nats_url = os.environ.get("NATS_URL", "")
    fhir_base_url = os.environ.get("FHIR_BASE_URL", "")
    scenario = os.environ.get("WARDSIM_SCENARIO", "knee_replacement")
    scenarios_dir = Path(
        os.environ.get("WARDSIM_SCENARIOS_DIR", _DEFAULT_SCENARIOS_DIR)
    )
    factor = float(os.environ.get("WARDSIM_FACTOR", "60.0"))
    rng_seed_raw = os.environ.get("WARDSIM_RNG_SEED")
    rng_seed = int(rng_seed_raw) if rng_seed_raw else None
    auto_start = os.environ.get("WARDSIM_AUTO_START", "true").lower() == "true"
    health_port = int(os.environ.get("WARDSIM_HEALTH_PORT", "8081"))

    bridge: NatsBridge | NullBridge
    if nats_url:
        bridge = NatsBridge(nats_url)
        try:
            bridge.connect()
            logger.info("Connected to NATS at %s", nats_url)
        except Exception:
            logger.exception("Failed to connect to NATS at %s", nats_url)
            return 1
        on_event = make_event_publisher(bridge)
    else:
        logger.info("NATS_URL not set — running without NATS")
        bridge = NullBridge()
        on_event = None

    engine = SimEngine(db_url=db_url, factor=factor, on_event=on_event)

    recovered = engine.recover()
    if recovered:
        logger.info(
            "Recovered prior run %s in state %s",
            engine.run_id,
            engine.state.value,
        )

    backend: FHIRBackend
    if fhir_base_url:
        from wardsim_fhir import FHIRClient

        fhir_client = FHIRClient(base_url=fhir_base_url)
        backend = LiveFHIRBackend(fhir_client)
        logger.info("Using LiveFHIRBackend at %s", fhir_base_url)
    else:
        backend = DryRunFHIRBackend()
        logger.info("FHIR_BASE_URL not set — using DryRunFHIRBackend")
    runner = ScenarioRunner(
        engine=engine, backend=backend, scenarios_dir=scenarios_dir
    )

    if isinstance(bridge, NatsBridge):
        start_command_subscriber(bridge, runner)
        start_control_subscriber(bridge, runner, engine, scenarios_dir)
        start_query_responder(bridge, runner, engine, scenarios_dir)

    health_server = start_health_server("0.0.0.0", health_port, engine, bridge)

    stop_event = threading.Event()

    def _shutdown(signum: int, frame: object) -> None:
        logger.info("Received signal %s — shutting down", signum)
        stop_event.set()

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    if recovered and engine.state in (RunState.RUNNING, RunState.PAUSED):
        # Engine-level recovery restores clock + state only: the scenario
        # timeline, branches, and label refs are not re-loaded, so no further
        # timeline events fire and agent commands are rejected as unknown.
        # Operators should reset and start a fresh run.
        logger.warning(
            "Recovered run %s resumes the clock only — scenario timeline and "
            "command branches are NOT restored; reset and restart to continue "
            "scenario playback",
            engine.run_id,
        )
    elif auto_start:
        logger.info("Starting scenario %r (factor=%.1f)", scenario, factor)
        runner.load_and_start(
            scenario,
            factor=factor,
            rng_seed=rng_seed,
        )
    else:
        logger.info("Waiting for control commands (WARDSIM_AUTO_START=false)")

    while not stop_event.is_set():
        if auto_start and engine.state in (RunState.COMPLETED, RunState.STOPPED):
            logger.info("Run finished with state: %s", engine.state.value)
            break
        time.sleep(0.5)

    health_server.shutdown()
    bridge.close()
    engine.close()
    logger.info("sim-engine shut down cleanly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
