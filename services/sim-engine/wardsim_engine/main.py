# SPDX-License-Identifier: Apache-2.0
"""Entry point of the full-hospital engine service.

Selected by ``WARDSIM_ENGINE=hospital`` (see ``wardsim_sim.main``). Reads its configuration from
environment variables, connects to NATS, answers the control face, and waits.
"""

from __future__ import annotations

import logging
import os
import signal
import threading

from wardsim_contracts.cloud_events import STREAM_NAME, STREAM_SUBJECTS

from .control import ControlFace, start_control_subscriber
from .events import EventPublisher
from .gateway import GatewayFace, start_gateway_subscriber
from .host import EngineHost, default_runs_dir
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
        logger.exception("could not connect to NATS at %s", nats_url)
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
    EventPublisher(bridge, host)
    start_gateway_subscriber(bridge, GatewayFace(host))
    start_observer_subscriber(bridge, ObserverFace(host))
    logger.info("full-hospital engine ready; answering the control face on %s", nats_url)

    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    stop.wait()

    if host.clock is not None:
        host.clock.stop()
    bridge.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
