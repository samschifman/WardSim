# SPDX-License-Identifier: Apache-2.0
"""The second review of part 4 (findings/part4-code-review-2.md), the engine's side: a key set
is never written down (1); a request is applied only in the run it named (6); an observer never
writes (4b)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from wardsim_contracts.bundle import read_entries
from wardsim_contracts.run_set import RunSet
from wardsim_contracts.run_state import RunState
from wardsim_engine.control import ControlFace
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost

from wardsim_record import MemoryBackend

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
OPERATOR = {"id": "trial-runner", "role": "operator"}
MARK = "MARK-of-a-private-key-sent-by-mistake"


def attached(tmp_path: Path) -> tuple[EngineHost, ControlFace]:
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    run_set = RunSet.model_validate(
        {"name": "r", "manifest": "fixture", "seeds": [5], "length": "1h", "attached": ["sys"]}
    )
    answer = control.handle(
        "run_create",
        {
            "caller": OPERATOR,
            "runSet": run_set.model_dump(mode="json", by_alias=True),
            "seed": 5,
            "attachments": [{"label": "sys", "issuer": "x", "keys": "keys.json"}],
        },
    )
    assert answer["status"] == "ok", answer
    deadline = time.monotonic() + 120
    while not control.state().get("made"):
        assert time.monotonic() < deadline and not control.state().get("error")
        time.sleep(0.02)
    return host, control


def test_review2_1_a_refused_private_key_is_written_nowhere(tmp_path: Path) -> None:
    host, control = attached(tmp_path)
    assert host.bundle is not None
    bundle = host.bundle.path
    sent = {"keys": [{"kty": "RSA", "kid": "k1", "n": "x", "e": "AQAB", "d": MARK}]}
    answer = control.handle("attachment_keys", {"caller": OPERATOR, "label": "sys", "keys": sent})
    assert answer["status"] == "error"
    good = {"keys": [{"kty": "RSA", "kid": "k2", "n": "x", "e": "AQAB"}]}
    assert (
        control.handle("attachment_keys", {"caller": OPERATOR, "label": "sys", "keys": good})[
            "status"
        ]
        == "ok"
    )
    # The run is let run to its end: stopping a run made and not started can close its log
    # before the stop itself is recorded (CHANGES_NEEDED 25.5).
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    deadline = time.monotonic() + 120
    while not (host.state is RunState.COMPLETED and host.bundle is None):
        assert time.monotonic() < deadline
        time.sleep(0.05)
    assert MARK not in json.dumps(control.calls)
    assert control.calls[-2]["body"]["keys"] == {"members": 1, "kids": ["k2"]}
    entries = list(read_entries(bundle / "log.ndjson"))
    assert entries and MARK not in json.dumps(entries)


def test_review2_6_a_request_is_applied_only_in_the_run_it_named(tmp_path: Path) -> None:
    host, control = attached(tmp_path)
    # Made, not started: the run is in hand, and nothing can end it under the test.
    gateway = GatewayFace(host)
    other = {"id": "sys:a", "role": "agent", "attachment": "sys", "run": "run-of-before"}
    answer = gateway.started({"requestId": "r1", "path": "/fhir/Task", "caller": other})
    assert answer["code"] == "stale"
    lease = control.handle("work_start", {"caller": other, "id": "w", "after": 1})
    assert lease["status"] == "error" and lease["code"] == "stale"
    mine = {**other, "run": host.run_id}
    # The run it named passes the run check, and meets the next one: not started yet.
    answer = gateway.started({"requestId": "r2", "path": "/fhir/Task", "caller": mine})
    assert answer["code"] == "not_started"


def test_review2_4b_an_observer_never_writes(tmp_path: Path) -> None:
    host, control = attached(tmp_path)
    gateway = GatewayFace(host)
    viewer = {"id": "trial-viewer", "role": "observer"}
    answer = gateway.started({"requestId": "r1", "path": "/fhir/Task", "caller": viewer})
    assert answer["code"] == "forbidden"
