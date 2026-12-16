# SPDX-License-Identifier: Apache-2.0
"""H76's real-stack acceptance (part 4): run by hand, not by ``make ci``.

    uv run python trial/acceptance/h76_stack.py --out working/trial-h76 [--part all]

On a stack of its own (project ``wardsim-trial-h76``), never the development stack:

* **sameness** — runs made through the API from a run set have the simulation digest of the
  same runs made with no services: the fixture hospital (three seeds, run-set path, and the
  manifest path with the manifest's own tail), and the conditions hospital with a warm-up (three
  seeds).
* **clean** — two runs one after the other: the second's record and stored stream hold nothing
  of the first; the time to empty the FHIR server after a long run.
* **boundary** — from the attached system's side: the API answers; the FHIR server and the
  broker cannot be reached; a call with no credential is refused; an ``agent`` identity is
  refused on every operator's and observer's endpoint; with the event login on, it may read
  ``wardsim.event.>`` and nothing else.
* **timing** — a two-week conditions run on the stack with nothing attached.

It writes ``results.json`` into ``--out`` as it goes, and the development stack's containers and
volumes before and after.
"""

from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx
from wardsim_contracts.run_set import RunSet

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "trial"))

from wardsim_trial.outside import Simulator  # noqa: E402
from wardsim_trial.sameness import run_on_stack  # noqa: E402
from wardsim_trial.stack import ManagedStack, StackClient  # noqa: E402

FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
CONTENT = ROOT / "content"


def podman_state() -> dict[str, list[str]]:
    def lines(*args: str) -> list[str]:
        out = subprocess.run(["podman", *args], capture_output=True, text=True, check=False)
        return sorted(line for line in out.stdout.splitlines() if line)

    return {
        "containers": lines("ps", "-a", "--format", "{{.Names}}"),
        "volumes": lines("volume", "ls", "--format", "{{.Name}}"),
    }


class Results:
    def __init__(self, out: Path) -> None:
        self.path = out / "results.json"
        self.data: dict[str, Any] = json.loads(self.path.read_text()) if self.path.exists() else {}

    def put(self, key: str, value: Any) -> None:
        self.data[key] = value
        self.path.write_text(json.dumps(self.data, indent=2))
        print(f"{key}: {json.dumps(value)[:400]}", flush=True)


def sameness(
    results: Results, out: Path, name: str, content: Path, run_set: RunSet, *, manifest: bool
) -> None:
    sim = Simulator(["uv", "run", "wardsim"], content, out / f"{name}-headless", ROOT)
    index = sim.run_set(
        run_set, out / f"{name}-sets", env={"WARDSIM_WARM_UP_CACHE": str(out / "warm-ups")}
    )
    headless = {r.seed: r.simulation_digest for r in index.runs}
    stack = ManagedStack(
        repo=ROOT,
        content=content,
        runs=out / f"{name}-runs",
        warm_ups=out / "warm-ups",
        project=f"wardsim-trial-h76-{name}",
    )
    client = stack.up()
    found: dict[str, Any] = {"headless": headless, "build": index.build, "stack": {}}
    try:
        found["stackBuild"] = client.build()
        for seed in run_set.seeds:
            made = run_on_stack(client, run_set, seed, runs_dir=stack.runs)
            found["stack"][str(seed)] = {
                "simulationDigest": made.identity.simulation_digest,
                "same": made.identity.simulation_digest == headless[seed],
                "wallSeconds": made.wall_seconds,
                "madeSeconds": made.made_seconds,
            }
            results.put(f"sameness.{name}", found)
        if manifest:
            # The old way, with the manifest's own clock (its tail): pacing, not the run.
            seed = run_set.seeds[0]
            began = time.monotonic()
            run_id = client.create_from_manifest(run_set.manifest, seed)["runId"]
            client.start()
            client.wait_state({"COMPLETED", "FAILED", "STOPPED"}, timeout=3600, poll=2.0)
            from wardsim_trial.sameness import sealed_identity

            identity = sealed_identity(stack.runs / run_id, 600)
            client.reset()
            found["manifestPath"] = {
                "seed": seed,
                "simulationDigest": identity.simulation_digest,
                "wallSeconds": round(time.monotonic() - began, 1),
            }
            results.put(f"sameness.{name}", found)
    finally:
        client.close()
        stack.down()


def reachable(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=3):
            return True
    except OSError:
        return False


def boundary(results: Results, out: Path) -> None:
    agent = "agent-token-for-the-boundary-test"
    stack = ManagedStack(
        repo=ROOT,
        content=FIXTURES,
        runs=out / "boundary-runs",
        warm_ups=out / "warm-ups",
        project="wardsim-trial-h76-boundary",
        extra_identities={agent: {"id": "a-1", "role": "agent"}},
    )
    client = stack.up()
    found: dict[str, Any] = {}
    endpoints = (
        ("POST", "/api/sim/runs"),
        ("POST", "/api/sim/start"),
        ("POST", "/api/sim/reset"),
        ("POST", "/api/sim/clock"),
        ("GET", "/api/observer/health"),
        ("GET", "/api/observer/log"),
        ("GET", "/api/observer/truth"),
        ("GET", "/api/observer/runs"),
        ("GET", "/api/observer/playback"),
    )
    try:
        api = stack.api
        found["apiAnswers"] = httpx.get(f"{api}/healthz").status_code == 200
        found["published"] = stack.published()
        found["noCredential"] = {
            path: httpx.request(method, f"{api}{path}").status_code
            for method, path in (*endpoints, ("GET", "/fhir/Patient"))
        }
        found["agentOnOperatorAndObserver"] = {
            path: httpx.request(
                method, f"{api}{path}", headers={"Authorization": f"Bearer {agent}"}
            ).status_code
            for method, path in endpoints
        }
        found["fromContainer"] = _probe_from_container(stack)
    finally:
        client.close()
        stack.down()
    events = ManagedStack(
        repo=ROOT,
        content=FIXTURES,
        runs=out / "boundary-runs",
        warm_ups=out / "warm-ups",
        project="wardsim-trial-h76-events",
        event_login=True,
    )
    client = events.up()
    try:
        found["eventLogin"] = _event_login(events)
    finally:
        client.close()
        events.down()
    results.put("boundary", found)


def _probe_from_container(stack: ManagedStack) -> dict[str, Any]:
    network = f"{stack.project}_outside"
    script = (
        "import socket,urllib.request\n"
        "def can(h,p):\n"
        "  try:\n    socket.create_connection((h,p),timeout=3);return True\n"
        "  except OSError: return False\n"
        "print(can('api',8000),can('hapi',8080),can('nats',4222))\n"
    )
    done = subprocess.run(
        ["podman", "run", "--rm", "--network", network, "python:3.12-slim", "python", "-c", script],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    words = done.stdout.split()
    return {
        "api": words[0:1] == ["True"],
        "hapi": words[1:2] == ["True"],
        "nats": words[2:3] == ["True"],
        "raw": done.stdout.strip() or done.stderr[-300:],
    }


def _event_login(stack: ManagedStack) -> dict[str, Any]:
    import asyncio

    import nats

    async def probe() -> dict[str, Any]:
        url = f"nats://events:{stack.events_password}@127.0.0.1:{stack.events_port}"
        found: dict[str, Any] = {}
        nc = await nats.connect(url, connect_timeout=5)
        errors: list[str] = []

        async def on_error(exc: Exception) -> None:
            errors.append(str(exc))

        nc._error_cb = on_error
        await nc.subscribe("wardsim.event.>")
        await nc.flush()
        found["eventSubscribe"] = not errors
        for subject in ("wardsim.ctrl.start", "wardsim.query.state", "wardsim.gateway.started"):
            try:
                await nc.request(subject, b"{}", timeout=2)
                found[subject] = "answered"
            except Exception as exc:  # refused or no answer: what matters is no answer
                found[subject] = type(exc).__name__
        await nc.close()
        found["errors"] = errors[:5]
        return found

    return asyncio.run(probe())


def clean(results: Results, out: Path) -> None:
    """Two runs one after the other on one stack: nothing of the first in the second."""
    stack = ManagedStack(
        repo=ROOT,
        content=FIXTURES,
        runs=out / "clean-runs",
        warm_ups=out / "warm-ups",
        project="wardsim-trial-h76-clean",
    )
    client = stack.up()
    try:
        run_set = RunSet.model_validate(
            {
                "name": "clean",
                "manifest": "fixture",
                "seeds": [1, 2],
                "length": "6h",
                "disruptions": [],
            }
        )
        first = run_on_stack(client, run_set, 1, runs_dir=stack.runs)
        second_made = client.create_run(
            run_set.model_dump(mode="json", by_alias=True), 2, attempt="clean-2"
        )
        client.wait_made(second_made["runId"], 600)
        # The record of the second run, before it starts: only its own opening.
        first_patients = _patients(stack, first.run_id)
        found = {
            "firstRun": first.run_id,
            "secondRun": second_made["runId"],
            "firstRunPatientIdsInSecondRecord": len(first_patients & _record_ids(client)),
        }
        client.reset()
    finally:
        client.close()
        stack.down()
    results.put("clean", found)


def _patients(stack: ManagedStack, run_id: str) -> set[str]:
    ids: set[str] = set()
    log = stack.runs / run_id / "log.ndjson"
    if log.exists():
        for line in log.read_text().splitlines():
            if '"Patient/' in line:
                for part in line.split('"Patient/')[1:]:
                    ids.add(part.split('"')[0])
    return ids


def _record_ids(client: StackClient) -> set[str]:
    response = client.http.get("/fhir/Patient", params={"_count": "1000", "_elements": "id"})
    bundle = response.json()
    return {e["resource"]["id"] for e in bundle.get("entry", [])}


def timing(results: Results, out: Path) -> None:
    stack = ManagedStack(
        repo=ROOT,
        content=CONTENT,
        runs=out / "timing-runs",
        warm_ups=out / "warm-ups",
        project="wardsim-trial-h76-timing",
    )
    client = stack.up()
    try:
        run_set = RunSet.model_validate(
            {
                "name": "timing",
                "manifest": "hospital-two-weeks-conditions",
                "seeds": [11],
                "warmUp": "14d",
                "disruptions": [],
            }
        )
        made = run_on_stack(client, run_set, 11, runs_dir=stack.runs, limit=8 * 3600)
        began = time.monotonic()
        # Emptying the record server after a two-week run: making the next run empties it.
        second = client.create_run(
            run_set.model_dump(mode="json", by_alias=True), 11, attempt="timing-2"
        )
        client.wait_made(second["runId"], 3600)
        empty_and_make = round(time.monotonic() - began, 1)
        client.reset()
        began = time.monotonic()
        stack.recreate_record_server()
        recreate = round(time.monotonic() - began, 1)
        results.put(
            "timing",
            {
                "twoWeekRunWallSeconds": made.wall_seconds,
                "madeSeconds": made.made_seconds,
                "emptyRecordAndMakeNextSeconds": empty_and_make,
                "recreateRecordServerSeconds": recreate,
            },
        )
    finally:
        client.close()
        stack.down()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--part", default="all", choices=["all", "sameness", "boundary", "clean", "timing"]
    )
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    results = Results(out)
    results.put("devStackBefore", podman_state())
    parts = ["sameness", "boundary", "clean", "timing"] if args.part == "all" else [args.part]
    for part in parts:
        try:
            if part == "sameness":
                fixture = RunSet.model_validate(
                    {
                        "name": "h76-fixture",
                        "manifest": "fixture",
                        "seeds": [1, 2, 3],
                        "length": "8h",
                        "disruptions": [],
                        "parallel": 3,
                    }
                )
                sameness(results, out, "fixture", FIXTURES, fixture, manifest=True)
                conditions = RunSet.model_validate(
                    {
                        "name": "h76-conditions",
                        "manifest": "hospital-two-weeks-conditions",
                        "seeds": [11, 12, 13],
                        "warmUp": "14d",
                        "length": "2d",
                        "disruptions": [],
                        "parallel": 3,
                    }
                )
                sameness(results, out, "conditions", CONTENT, conditions, manifest=False)
            elif part == "boundary":
                boundary(results, out)
            elif part == "clean":
                clean(results, out)
            elif part == "timing":
                timing(results, out)
        except Exception as exc:
            results.put(f"{part}.error", repr(exc))
    after = podman_state()
    before = results.data["devStackBefore"]
    results.put(
        "devStackUntouched",
        {
            "containersBefore": [
                c for c in before["containers"] if not c.startswith("wardsim-trial")
            ],
            "containersAfter": [
                c for c in after["containers"] if not c.startswith("wardsim-trial")
            ],
            "same": [c for c in before["containers"] if not c.startswith("wardsim-trial")]
            == [c for c in after["containers"] if not c.startswith("wardsim-trial")]
            and [v for v in before["volumes"] if "wardsim-trial" not in v]
            == [v for v in after["volumes"] if "wardsim-trial" not in v],
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
