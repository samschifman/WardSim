# SPDX-License-Identifier: Apache-2.0
"""Watching a run in progress (H47; ``VIEWER_DESIGN.md`` §7.4).

``LiveView`` follows the run's log as it is made: it keeps a partial view index in the bundle
(chunks, keys and record bodies written as each simulated hour closes), answers "the state now"
for the observer face, and publishes every entry — in the form a chunk holds it, with a record
write's body alongside — on :data:`SUBJECT_OBSERVER_LOG`. That stream is for observers: the API
serves it only on the observer face, closed to agents.

A client that joins mid-run subscribes to the stream first, then asks for the state now, and
applies every streamed entry whose ``seq`` is greater than the state's.
"""

from __future__ import annotations

import json
import logging
import threading
from typing import Any

from wardsim_kernel.view import LiveBuilder

from wardsim_kernel import LogEntry

from .events import Bus
from .host import EngineHost

#: Every log entry of the run in progress, for observers only. Not under ``wardsim.observer.``,
#: whose subjects are the observer face's requests.
SUBJECT_OBSERVER_LOG = "wardsim.observerlog.entry"

logger = logging.getLogger(__name__)


class LiveView:
    def __init__(self, host: EngineHost, bus: Bus | None = None) -> None:
        self._host = host
        self._bus = bus
        self._lock = threading.Lock()
        self._builder: LiveBuilder | None = None
        self._run: str | None = None
        self.published = 0
        #: Entries the bus would not take: observers fill the gap from disk (A6, A7).
        self.dropped = 0
        host.add_entry_listener(self.on_entry)

    def on_entry(self, entry: LogEntry) -> None:
        data = entry.to_dict()
        payload = data.get("payload") or {}
        with self._lock:
            if data.get("kind") == "run" and payload.get("event") == "created":
                bundle = self._host.bundle
                self._run = str(payload.get("runId") or "")
                self._builder = LiveBuilder(bundle.path, self._run) if bundle is not None else None
            if self._builder is None:
                return
            try:
                reduced = self._builder.take(data)
            except Exception:  # a broken live index must never stop the run
                logger.exception("the live view index failed; it is dropped for this run")
                self._builder = None
                return
        if self._bus is not None:
            message = {"runId": self._run, "entry": reduced}
            if "resource" in payload:
                message["body"] = payload["resource"]
            try:
                self._bus.publish_sync(SUBJECT_OBSERVER_LOG, json.dumps(message).encode())
            except Exception:
                # The bus is for watchers; the run does not wait on it or fail with it (A6).
                if self.dropped == 0:
                    logger.warning("the observer stream could not be published", exc_info=True)
                self.dropped += 1
                return
            self.published += 1

    def now(self) -> dict[str, Any]:
        """The state of the run in progress as of its last entry, or an error if there is none."""
        with self._lock:
            if self._builder is None or self._host.bundle is None:
                return {"status": "error", "reason": "no run is in progress", "code": "not_found"}
            return {"status": "ok", "runId": self._run, "key": self._builder.now()}
