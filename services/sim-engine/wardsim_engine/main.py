# SPDX-License-Identifier: Apache-2.0
"""Entry point of the full-hospital engine service.

Reads its configuration from environment variables, connects to NATS, answers the control,
gateway and observer faces, and waits. A small HTTP server answers ``/healthz`` and ``/readyz``
on ``WARDSIM_HEALTH_PORT`` (8081).
"""

from __future__ import annotations

import logging
import os
import signal
import threading

from wardsim_contracts.attachment import without_login
from wardsim_contracts.cloud_events import STREAM_NAME, STREAM_SUBJECTS

from .control import ControlFace, start_control_subscriber
from .events import EventPublisher
from .gateway import GatewayFace, start_gateway_subscriber
from .health import start_health_server
from .host import EngineHost, default_runs_dir
from .live import LiveView
from .nats_bridge import NatsBridge
from .observer import ObserverFace, start_observer_subscriber
from .runlist import RunList

logger = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    nats_url = os.environ.get("NATS_URL", "")
    if not nats_url:
        logger.error("NATS_URL is not set; the engine has nothing to answer")
        return 1
    bridge = NatsBridge(nats_url)
    try:
        bridge.connect()
    except Exception:
        logger.exception("could not connect to NATS at %s", without_login(nats_url))
        return 1

    run_list = RunList(os.environ.get("WARDSIM_DB_URL", "sqlite:///:memory:"))
    host = EngineHost(runs_dir=default_runs_dir(), run_list=run_list)
    face = ControlFace(host)
    start_control_subscriber(bridge, face)
    # The event stream: stored by JetStream so a late or reconnecting client can catch up.
    try:
        bridge.ensure_stream(STREAM_NAME, STREAM_SUBJECTS)
    except Exception:
        logger.warning("JetStream is not available; events are published but not stored")
    else:

        def empty_the_stream() -> None:
            # Part 4, H76: a client that catches up on the stored stream must never be given the
            # last run's events in the next one.
            try:
                bridge.ensure_stream(STREAM_NAME, STREAM_SUBJECTS, purge=True)
            except Exception:
                logger.exception("the stored event stream was not emptied")

        host.add_clean_listener(empty_the_stream)
    EventPublisher(bridge, host)
    start_gateway_subscriber(bridge, GatewayFace(host))
    start_observer_subscriber(bridge, ObserverFace(host, live=LiveView(host, bridge)))
    health = start_health_server(
        "0.0.0.0", int(os.environ.get("WARDSIM_HEALTH_PORT", "8081")), host, bridge
    )
    logger.info("engine ready; answering the control face on %s", without_login(nats_url))

    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    stop.wait()

    health.shutdown()
    if host.clock is not None:
        host.clock.stop()
    bridge.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
