# SPDX-License-Identifier: Apache-2.0
"""A trial stack's HTTP face over the real engine in process, for the runner's end-to-end tests
(decision 409). Not part of any package; the ``engine_stack`` fixture in the root
``conftest.py`` makes one, so a test of the runner need not import the engine (part 4, rule 1).

It answers the operator's calls the trial runner's ``StackClient`` makes, and an attached
system's calls to the clock, by handing them to the engine's control face as the API and the
broker would: a run is made from the body the API forwards (``RunCreateRequest``, ``None``s left
out). It has no FHIR server and no broker: the record is kept in memory, and nothing is
published. A run with something attached starts only once its system has called, so a run that
ends quickly is never ``silent`` by a race.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from wardsim_api.models import RunCreateRequest
from wardsim_engine.build import build_identity
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_testing import wait_until

from wardsim_record import MemoryBackend

OPERATOR = {"id": "trial-runner", "role": "operator"}


class EngineStack:
    def __init__(self, content_dir: Path, runs_dir: Path) -> None:
        self.runs = runs_dir
        self.host = EngineHost(runs_dir=runs_dir, record_backend=MemoryBackend())
        self.control = ControlFace(self.host, content_dir=content_dir)
        self.build = build_identity()
        #: The labels attached to the run last asked for.
        self.labels: list[str] = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.api = f"http://127.0.0.1:{self.server.server_address[1]}"
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self._thread.join()
        self.host.close()

    # ------------------------------------------------------------------------ the calls

    def operator(self, action: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.control.handle(action, {**(body or {}), "caller": OPERATOR})

    def agent(self, action: str, body: dict[str, Any], agent: str, run: str) -> dict[str, Any]:
        label = self.labels[0] if self.labels else ""
        caller = {"id": f"{label}:{agent}", "role": "agent", "attachment": label, "run": run}
        return self.control.handle(action, {**body, "caller": caller})

    def called_in_this_run(self) -> bool:
        prefix = tuple(f"{label}:" for label in self.labels)
        return any(
            str(c.get("caller") or "").startswith(prefix) and c.get("runId") == self.host.run_id
            for c in self.control.calls
        )

    def answer(self, method: str, path: str, body: dict[str, Any], headers: Any) -> Any:
        if method == "GET" and path == "/api/observer/health":
            return {"build": self.build}
        if method == "GET" and path == "/api/sim/state":
            return self.control.state()
        if method == "GET" and path == "/api/sim/clock":
            return self.control.query("clock")
        if method == "POST" and path == "/api/sim/runs":
            payload = RunCreateRequest.model_validate(body).model_dump(
                by_alias=True, exclude_none=True
            )
            self.labels = sorted(str(a["label"]) for a in payload.get("attachments") or ())
            return self.operator("run_create", payload)
        if method == "POST" and path == "/api/sim/start":
            if self.labels:
                wait_until(self.called_in_this_run, what="the attached system's first call")
            return self.operator("start")
        if method == "POST" and path in ("/api/sim/stop", "/api/sim/reset"):
            return self.operator(path.rsplit("/", 1)[1])
        if method == "POST" and path == "/api/sim/notes":
            return self.operator("note", body)
        if method == "POST" and path == "/api/sim/drain":
            return {"drained": True}
        agent, run = headers.get("X-Agent", ""), headers.get("X-WardSim-Run", "")
        if method == "GET" and path == "/api/sim/clock/reading":
            return self.agent("clock_read", {}, agent, run)
        if method == "POST" and path == "/api/sim/work/start":
            return self.agent("work_start", body, agent, run)
        if method == "POST" and path == "/api/sim/work/finish":
            return self.agent("work_finish", body, agent, run)
        return None

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        stack = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_: Any) -> None:
                return

            def _serve(self) -> None:
                length = int(self.headers.get("content-length") or 0)
                body = json.loads(self.rfile.read(length)) if length else {}
                path = urlparse(self.path).path
                reply = stack.answer(self.command, path, body, self.headers)
                code = 404 if reply is None else 200
                if isinstance(reply, dict) and reply.get("status") == "error":
                    code = 409 if reply.get("code") == "stale" else 400
                self.send_response(code)
                self.send_header("content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(reply or {}).encode())

            do_GET = _serve
            do_POST = _serve

        return Handler
