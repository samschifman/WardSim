# SPDX-License-Identifier: Apache-2.0
"""The stack a trial runs on (part 4, H76; plan §4.6), and the operator's HTTP face to it.

The runner's own stack is four services under a project name of its own, with a real boundary:
only the API is published, on the loopback address, and it refuses a caller with no credential.
The runner makes an operator token for itself for each stack (WardSim's own secret, held in
memory, never written into the record), and the broker's passwords the same way.

A stack that is **given** is reached by its address and an operator token named by environment
variable. The runner never stops, resets or wipes a run on it that is not its own.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import socket
import subprocess
import tarfile
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

HERE = Path(__file__).resolve().parent
COMPOSE = HERE / "compose.yaml"
EVENTS = HERE / "events.yaml"


class StackError(RuntimeError):
    """The stack did not do what was asked of it."""


# ------------------------------------------------------------------------- the HTTP face


@dataclass
class StackClient:
    """The operator's face of a stack, by HTTP only (rule 1)."""

    api: str
    token: str
    timeout: float = 30.0
    _http: httpx.Client | None = field(default=None, repr=False)

    @property
    def http(self) -> httpx.Client:
        if self._http is None:
            self._http = httpx.Client(
                base_url=self.api.rstrip("/"),
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=self.timeout,
            )
        return self._http

    def close(self) -> None:
        if self._http is not None:
            self._http.close()
            self._http = None

    def _json(self, response: httpx.Response) -> dict[str, Any]:
        if response.status_code >= 400:
            raise StackError(
                f"{response.request.method} {response.request.url.path}: "
                f"{response.status_code} {response.text[:300]}"
            )
        body: dict[str, Any] = response.json() if response.content else {}
        return body

    def health(self) -> dict[str, Any]:
        return self._json(self.http.get("/api/observer/health"))

    def build(self) -> str:
        return str(self.health().get("build", ""))

    def state(self) -> dict[str, Any]:
        return self._json(self.http.get("/api/sim/state"))

    def clock(self) -> dict[str, Any]:
        """The run's clock: ``simSeconds`` and the rest (how far a run got, 0.10.2)."""
        return self._json(self.http.get("/api/sim/clock"))

    def create_run(
        self,
        run_set: dict[str, Any],
        seed: int,
        *,
        attempt: str,
        clock: dict[str, Any] | None = None,
        attachments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"runSet": run_set, "seed": seed, "attempt": attempt}
        if clock is not None:
            # Sent even when empty: the simulator's own clock, never the manifest's (decision 407).
            body["clock"] = clock
        if attachments:
            body["attachments"] = attachments
        return self._json(self.http.post("/api/sim/runs", json=body))

    def create_from_manifest(self, manifest: str, seed: int) -> dict[str, Any]:
        return self._json(
            self.http.post("/api/sim/runs", json={"manifest": manifest, "seed": seed}, timeout=600)
        )

    def start(self) -> None:
        self._json(self.http.post("/api/sim/start", timeout=150))

    def stop(self) -> None:
        self._json(self.http.post("/api/sim/stop"))

    def reset(self) -> None:
        self._json(self.http.post("/api/sim/reset"))

    def note(self, note: str, **detail: Any) -> None:
        """A note in the run log (part 4, H78): outside the simulation digest."""
        self._json(self.http.post("/api/sim/notes", json={"note": note, **detail}))

    def drain(self, timeout: float = 60.0) -> bool:
        """Wait until no write through the gateway is in hand (H78)."""
        body = self._json(
            self.http.post("/api/sim/drain", params={"timeout": timeout}, timeout=timeout + 10)
        )
        return bool(body.get("drained"))

    def hand_in_keys(self, label: str, keys: dict[str, Any]) -> None:
        """An attachment's public key set, read from the file it declared (H77)."""
        self._json(self.http.post(f"/api/sim/attachments/{label}/keys", json=keys))

    def wait_made(self, run_id: str, timeout: float) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while True:
            state = self.state()
            if state.get("runId") == run_id and state.get("made"):
                return state
            if state.get("error"):
                raise StackError(f"the run {run_id} was not made: {state['error']}")
            if time.monotonic() > deadline:
                raise StackError(f"the run {run_id} was not made within {timeout:.0f} s")
            time.sleep(0.5)

    def wait_state(self, states: set[str], timeout: float, poll: float = 1.0) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while True:
            state = self.state()
            if state.get("state") in states:
                return state
            if time.monotonic() > deadline:
                raise StackError(f"the run did not reach {sorted(states)} within {timeout:.0f} s")
            time.sleep(poll)

    def fetch_bundle(self, run_id: str, into: Path, timeout: float = 600.0) -> Path:
        """A sealed run's bundle, over HTTP: for a stack whose runs folder is not on this
        machine."""
        deadline = time.monotonic() + timeout
        while True:
            response = self.http.get(f"/api/observer/runs/{run_id}/bundle", timeout=timeout)
            if response.status_code != 409 or time.monotonic() > deadline:
                break
            time.sleep(1.0)
        if response.status_code != 200:
            raise StackError(f"bundle {run_id}: {response.status_code} {response.text[:200]}")
        into.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile() as handle:
            handle.write(response.content)
            handle.seek(0)
            with tarfile.open(fileobj=handle, mode="r:gz") as tar:
                tar.extractall(into, filter="data")
        return into / run_id


# ------------------------------------------------------------------------- the runner's own


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def nats_config(passwords: dict[str, str], *, event_login: bool) -> str:
    """The broker's configuration: a login each for the engine and the API, and, with the event
    login on, one that may read ``wardsim.event.>`` and the stored stream and nothing else."""
    users = [
        f'    {{user: engine, password: "{passwords["engine"]}"}}',
        f'    {{user: api, password: "{passwords["api"]}"}}',
    ]
    if event_login:
        stream = "WARDSIM_EVENTS"
        allowed = [
            f"$JS.API.CONSUMER.CREATE.{stream}",
            f"$JS.API.CONSUMER.CREATE.{stream}.>",
            f"$JS.API.CONSUMER.INFO.{stream}.>",
            f"$JS.API.CONSUMER.DELETE.{stream}.>",
            f"$JS.API.CONSUMER.MSG.NEXT.{stream}.>",
            f"$JS.API.STREAM.INFO.{stream}",
            f"$JS.ACK.{stream}.>",
        ]
        users.append(
            f'    {{user: events, password: "{passwords["events"]}", permissions: {{'
            f"publish: {{allow: {json.dumps(allowed)}}}, "
            'subscribe: {allow: ["wardsim.event.>", "_INBOX.>"]}}}'
        )
    return (
        "port: 4222\n"
        "jetstream { store_dir: /tmp/js }\n"
        "authorization {\n  users = [\n" + ",\n".join(users) + "\n  ]\n}\n"
    )


IMAGES = ("wardsim-trial-sim-engine", "wardsim-trial-api")


def image_tag_for(repo: Path) -> str:
    """The images' tag: the simulator build of the checkout they are made from."""
    from ..outside import run

    build = run(["uv", "run", "wardsim", "build"], cwd=repo).strip()
    return build.replace("+", "-")


def image_exists(name: str) -> bool:
    done = subprocess.run(["podman", "image", "exists", name], capture_output=True, check=False)
    return done.returncode == 0


def compose_command() -> list[str]:
    if shutil.which("podman") is None:
        raise StackError("podman is needed for the runner's own stack")
    return ["podman", "compose"]


@dataclass
class ManagedStack:
    """The runner's own stack, as containers built from a checkout (plan §4.6)."""

    repo: Path
    content: Path
    runs: Path
    warm_ups: Path
    project: str = "wardsim-trial"
    api_port: int = 0
    event_login: bool = False
    _workdir: Path | None = None
    _env: dict[str, str] = field(default_factory=dict, repr=False)
    token: str = field(default="", repr=False)
    events_password: str = field(default="", repr=False)
    events_port: int = 0
    #: The images' tag: the simulator build they are made from. Every trial stack of one build
    #: shares one pair of images, built once (a podman machine's disk is not endless).
    image_tag: str = ""
    #: More identities for the stack's table (tests: an ``agent`` token, say). Never recorded.
    extra_identities: dict[str, dict[str, str]] = field(default_factory=dict, repr=False)
    #: Start the viewer too (``--viewer``), with an observer's token in its proxy, and the
    #: trace link form from the specification.
    viewer: bool = False
    trace_link: str = ""
    viewer_port: int = 0

    @property
    def api(self) -> str:
        return f"http://127.0.0.1:{self.api_port}"

    def client(self) -> StackClient:
        return StackClient(self.api, self.token)

    def _files(self) -> list[str]:
        files = ["-f", str(COMPOSE)]
        if self.event_login:
            files += ["-f", str(EVENTS)]
        if self.viewer:
            files += ["--profile", "viewer"]
        return files

    @property
    def viewer_address(self) -> str | None:
        return f"http://127.0.0.1:{self.viewer_port}" if self.viewer else None

    def _compose(self, *args: str, timeout: float = 1800.0) -> str:
        command = [*compose_command(), "-p", self.project, *self._files(), *args]
        done = subprocess.run(
            command,
            env={**os.environ, **self._env},
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if done.returncode != 0:
            raise StackError(f"{' '.join(args)}: {done.stderr[-2000:]}")
        return done.stdout

    def up(self, *, build: bool = True, wait: float = 600.0) -> StackClient:
        """Bring the stack up, and wait until the API answers the operator."""
        if not self.project.startswith("wardsim-trial"):
            raise StackError("a trial stack's project name begins wardsim-trial")
        self.api_port = self.api_port or free_port()
        self.events_port = free_port()
        self.token = secrets.token_urlsafe(32)
        passwords = {k: secrets.token_urlsafe(24) for k in ("engine", "api", "events")}
        self.events_password = passwords["events"]
        self._workdir = Path(tempfile.mkdtemp(prefix=f"{self.project}-"))
        conf = self._workdir / "nats.conf"
        conf.write_text(nats_config(passwords, event_login=self.event_login))
        conf.chmod(0o644)
        for folder in (self.runs, self.warm_ups):
            folder.mkdir(parents=True, exist_ok=True)
        identities = {
            **self.extra_identities,
            self.token: {"id": "trial-runner", "role": "operator"},
        }
        viewer_token = secrets.token_urlsafe(32)
        if self.viewer:
            identities[viewer_token] = {"id": "trial-viewer", "role": "observer"}
            self.viewer_port = self.viewer_port or free_port()
        self._env = {
            "TRIAL_PROJECT": self.project,
            "TRIAL_REPO": str(self.repo),
            "TRIAL_CONTENT": str(self.content),
            "TRIAL_RUNS": str(self.runs),
            "TRIAL_WARM_UPS": str(self.warm_ups),
            "TRIAL_API_PORT": str(self.api_port),
            "TRIAL_EVENTS_PORT": str(self.events_port),
            "TRIAL_NATS_CONF": str(conf),
            # The login goes apart from the address, which the services log (second review, 2).
            "TRIAL_NATS_ENGINE_PASSWORD": passwords["engine"],
            "TRIAL_NATS_API_PASSWORD": passwords["api"],
            "TRIAL_IDENTITIES": json.dumps(identities),
            "TRIAL_VIEWER_TOKEN": viewer_token if self.viewer else "",
            "TRIAL_VIEWER_PORT": str(self.viewer_port or 0),
            "TRIAL_TRACE_LINK": self.trace_link,
        }
        self.image_tag = self.image_tag or image_tag_for(self.repo)
        self._env["TRIAL_IMAGE_TAG"] = self.image_tag
        images = (*IMAGES, "wardsim-trial-ui") if self.viewer else IMAGES
        if build and not all(image_exists(f"{n}:{self.image_tag}") for n in images):
            self._compose("build")
        self._compose("up", "-d")
        client = self.client()
        deadline = time.monotonic() + wait
        while True:
            try:
                # Ready: the API answers, the broker is connected and the FHIR server answers
                # its capability statement (HAPI takes a minute to start); and the engine answers.
                ready = httpx.get(f"{self.api}/readyz", timeout=10)
                if ready.status_code != 200:
                    raise StackError(ready.text[:200])
                client.health()
                return client
            except (httpx.HTTPError, StackError):
                if time.monotonic() > deadline:
                    raise StackError(f"the stack did not answer within {wait:.0f} s") from None
                time.sleep(2.0)

    def down(self) -> None:
        """Take the stack down with its volumes. Only this project's: never another's."""
        if self._env:
            self._compose("down", "-v", "--remove-orphans", timeout=300)
        if self._workdir is not None:
            shutil.rmtree(self._workdir, ignore_errors=True)
            self._workdir = None

    def clear(self) -> bool:
        """Take down what a runner that died left under this project; True if there was any."""
        if not self.containers():
            return False
        # The compose file names these; taking a project down uses none of their values.
        names = ("REPO", "CONTENT", "RUNS", "WARM_UPS", "NATS_CONF")
        self._env = {
            "TRIAL_PROJECT": self.project,
            **{f"TRIAL_{n}": "/dev/null" for n in names},
            "TRIAL_API_PORT": "1",
            "TRIAL_EVENTS_PORT": "1",
            "TRIAL_NATS_ENGINE_PASSWORD": "",
            "TRIAL_NATS_API_PASSWORD": "",
            "TRIAL_IDENTITIES": "",
            "TRIAL_IMAGE_TAG": "none",
        }
        self.down()
        return True

    def containers(self) -> list[str]:
        out = subprocess.run(
            [
                "podman",
                "ps",
                "-a",
                "--filter",
                f"label=io.podman.compose.project={self.project}",
                "--format",
                "{{.Names}}",
            ],
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        return sorted(line for line in out.splitlines() if line)

    def published(self) -> list[str]:
        """Every port this project's containers publish, as ``name ports``."""
        out = subprocess.run(
            [
                "podman",
                "ps",
                "--filter",
                f"label=io.podman.compose.project={self.project}",
                "--format",
                "{{.Names}} {{.Ports}}",
            ],
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        return sorted(line.strip() for line in out.splitlines() if line.strip())

    def recreate_record_server(self) -> None:
        """Throw the FHIR server's database away by recreating its container."""
        self._compose("up", "-d", "--force-recreate", "--no-deps", "hapi")


@contextmanager
def managed(stack: ManagedStack, *, build: bool = True) -> Iterator[StackClient]:
    client = stack.up(build=build)
    try:
        yield client
    finally:
        client.close()
        stack.down()
