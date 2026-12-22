# SPDX-License-Identifier: Apache-2.0
"""A fake stack for the runner's tests: the operator's face in process, and a small HTTP face
the fake system calls. A run ends on an event, never after a length of time: when the system has
made ``run_calls`` calls in it, at once if nothing is attached, or, with ``run_polls``, when the
runner has asked for its state that many times. A lease still held ``hold_calls`` calls after it
was taken fires the longest hold. Its bundle is written with a sealed identity and a log holding
one entry per call the system made, as the simulator's would."""

from __future__ import annotations

import hashlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


class FakeStack:
    def __init__(
        self,
        runs: Path,
        *,
        run_calls: int = 5,
        run_polls: int | None = None,
        hold_calls: int = 3,
        build: str = "0.8.0+fake",
    ) -> None:
        self.runs = runs
        self.run_calls = run_calls
        self.run_polls = run_polls
        self.hold_calls = hold_calls
        self._polls = 0
        self.build_id = build
        self._state = "IDLE"
        self.run_id: str | None = None
        self.attempt: str | None = None
        self.made_for: dict[str, str] = {}
        self.calls: list[dict[str, Any]] = []
        self.notes: list[str] = []
        self.keys: dict[str, Any] = {}
        self._leases: dict[str, int] = {}
        self._holds = 0
        self._lock = threading.Lock()
        self.foreign: str | None = None
        self.foreign_attempt: str | None = None
        #: What the gateway's drain answers, and how often it was asked.
        self.drained = True
        self.drains = 0
        #: An engine "patched to differ": its runs are never the headless ones.
        self.differ = False
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.api = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.made: list[dict[str, Any]] = []
        #: What the clock answers ``simSeconds`` with, each time it is asked (0.10.2).
        self.sim_seconds: Any = None
        #: The measured part each run's identity names, when made, as the simulator's does.
        self.measured: tuple[float, float] | None = None

    def close(self) -> None:
        self.server.shutdown()

    # ----------------------------------------------------------------- the HTTP face

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        stack = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_: Any) -> None:
                return

            def _answer(self) -> None:
                length = int(self.headers.get("content-length") or 0)
                body = json.loads(self.rfile.read(length)) if length else {}
                agent = self.headers.get("X-Agent", "")
                run = self.headers.get("X-WardSim-Run", "")
                with stack._lock:
                    live = stack._state == "RUNNING" and run == stack.run_id
                    if live:
                        stack.calls.append(
                            {
                                "path": self.path,
                                "agent": agent,
                                "body": body,
                                "at": time.monotonic(),
                            }
                        )
                        stack._called(self.path, body)
                self.send_response(200 if live else 409)
                self.send_header("content-type", "application/json")
                self.end_headers()
                self.wfile.write(b"{}")

            do_GET = _answer
            do_POST = _answer

        return Handler

    # ----------------------------------------------------------------- the operator's

    def _called(self, path: str, body: dict[str, Any]) -> None:
        # Under the lock, for a call made in the running run.
        count = len(self.calls)
        if path.endswith("/work/start"):
            self._leases.setdefault(str(body.get("id")), count)
        for work, since in list(self._leases.items()):
            if count - since >= self.hold_calls:
                self._holds += 1
                del self._leases[work]
        if count >= self.run_calls:
            self._end(completed=True)

    def state(self) -> dict[str, Any]:
        with self._lock:
            if self._state == "RUNNING" and self.run_polls is not None:
                self._polls += 1
                if self._polls >= self.run_polls:
                    self._end(completed=True)
        if self.foreign is not None:
            return {
                "state": "RUNNING",
                "runId": self.foreign,
                "attempt": self.foreign_attempt or "someone-else",
            }
        reply: dict[str, Any] = {"state": self._state, "runId": self.run_id}
        if self.run_id is not None:
            reply.update(attempt=self.attempt, made=True)
        return reply

    def clock(self) -> dict[str, Any]:
        """The run's clock: the simulated seconds the test set (``sim_seconds``), if any."""
        with self._lock:
            seconds = self.sim_seconds() if self.sim_seconds is not None else None
        return {"simSeconds": seconds} if seconds is not None else {}

    def create_run(
        self,
        run_set: dict[str, Any],
        seed: int,
        *,
        attempt: str,
        clock: dict[str, Any] | None = None,
        attachments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        if attempt in self.made_for:
            return {"runId": self.made_for[attempt], "made": True, "again": True}
        if self._state != "IDLE":
            raise RuntimeError(f"a run is {self._state}")
        self.run_id = f"run-fake-{len(self.made_for) + 1}"
        self.attempt = attempt
        self.made_for[attempt] = self.run_id
        self._state = "SEEDING"
        self.made.append(
            {
                "runSet": run_set,
                "seed": seed,
                "attempt": attempt,
                "clock": clock,
                "attachments": attachments,
            }
        )
        self._seed, self._spec = seed, json.dumps(run_set, sort_keys=True)
        if self.measured is not None:
            # The simulator writes the identity when the run is made, measured part and all.
            bundle = self.runs / self.run_id
            bundle.mkdir(parents=True, exist_ok=True)
            (bundle / "identity.json").write_text(
                json.dumps({"measuredFrom": self.measured[0], "measuredTo": self.measured[1]})
            )
        return {"runId": self.run_id, "made": False}

    def wait_made(self, run_id: str, timeout: float) -> dict[str, Any]:
        return self.state()

    def start(self) -> None:
        with self._lock:
            self._state = "RUNNING"
            self._polls = 0
            if not (self.made and self.made[-1]["attachments"]):
                self._end(completed=True)  # nothing attached: nothing to wait for

    def stop(self) -> None:
        with self._lock:
            if self._state in ("RUNNING", "PAUSED", "SEEDING"):
                self._end(completed=False)

    def reset(self) -> None:
        with self._lock:
            self._state = "IDLE"
            self.run_id = None

    def build(self) -> str:
        return self.build_id

    def wait_state(self, states: set[str], timeout: float, poll: float = 1.0) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while True:
            state = self.state()
            if state["state"] in states or time.monotonic() > deadline:
                return state
            time.sleep(0.05)

    def note(self, note: str, **detail: Any) -> None:
        self.notes.append(note)

    def drain(self, timeout: float = 60.0) -> bool:
        self.drains += 1
        return self.drained

    def hand_in_keys(self, label: str, keys: dict[str, Any]) -> None:
        self.keys[label] = keys

    def _end(self, *, completed: bool) -> None:
        # Under the lock.
        assert self.run_id is not None
        self._state = "COMPLETED" if completed else "STOPPED"
        bundle = self.runs / self.run_id
        bundle.mkdir(parents=True, exist_ok=True)
        label = ""
        if self.made and self.made[-1]["attachments"]:
            label = self.made[-1]["attachments"][0]["label"]
        entries = []
        for n, call in enumerate(self.calls, start=1):
            entries.append(
                {
                    "seq": n,
                    "simTime": float(n),
                    "wallTime": call["at"],
                    "kind": "control",
                    "visibility": "internal",
                    "actor": f"{label}:{call['agent']}",
                    "payload": {"action": call["path"]},
                }
            )
        for _ in range(self._holds):
            entries.append(
                {
                    "seq": len(entries) + 1,
                    "simTime": 0.0,
                    "wallTime": 0.0,
                    "kind": "clock",
                    "visibility": "internal",
                    "actor": "",
                    "payload": {"event": "max_hold_reached"},
                }
            )
        (bundle / "log.ndjson").write_text("".join(json.dumps(e) + "\n" for e in entries))
        spec = {"seed": self._seed, "spec": self._spec}
        identity = {
            "bundleFormat": 3,
            "runId": self.run_id,
            "build": self.build_id,
            "runSpecDigest": hashlib.sha256(self._spec.encode()).hexdigest()[:16],
            "seed": self._seed,
            "runSpec": spec,
            "attached": [label] if label else [],
            "simulationDigest": simulation_digest(
                self._spec, self._seed, len(self.calls), self.differ
            ),
            "completed": completed,
        }
        if self.measured is not None:
            identity.update(measuredFrom=self.measured[0], measuredTo=self.measured[1])
        (bundle / "identity.json").write_text(json.dumps(identity))
        self.calls = []
        self._leases = {}
        self._holds = 0


def simulation_digest(spec: str, seed: int, calls: int, differ: bool = False) -> str:
    """What the fake simulator and the fake stack both call the run: the same for the same run
    set and seed with nothing attached, unless the stack's engine is patched to differ."""
    spec = json.dumps({k: v for k, v in json.loads(spec).items() if k != "name"}, sort_keys=True)
    text = spec + str(seed) + str(calls) + ("differ" if differ else "")
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def write_bundle(where: Path, run_id: str, run_set: dict[str, Any], seed: int, build: str) -> Path:
    """A bundle as the fake simulator writes one, headless: nothing attached, nothing called."""
    spec = json.dumps(run_set, sort_keys=True)
    bundle = where / run_id
    bundle.mkdir(parents=True, exist_ok=True)
    (bundle / "log.ndjson").write_text("")
    identity = {
        "bundleFormat": 3,
        "runId": run_id,
        "build": build,
        "runSpecDigest": hashlib.sha256(spec.encode()).hexdigest()[:16],
        "seed": seed,
        "runSpec": {"seed": seed, "spec": spec},
        "attached": [],
        "simulationDigest": simulation_digest(spec, seed, 0),
        "completed": True,
    }
    (bundle / "identity.json").write_text(json.dumps(identity))
    return bundle
