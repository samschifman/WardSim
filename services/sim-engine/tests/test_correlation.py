# SPDX-License-Identifier: Apache-2.0
"""Part 4, H78: the run log says who did what, from which trace, and when the system was
prepared; none of it changes what the run was."""

from __future__ import annotations

from pathlib import Path

from wardsim_contracts.bundle import open_identity, read_entries
from wardsim_contracts.run_state import RunState
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_testing import wait_until

from wardsim_record import MemoryBackend

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
OPERATOR = {"id": "trial-runner", "role": "operator"}
AGENT = {"id": "sys:case-7", "role": "agent"}
TRACE = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"


def run(tmp_path: Path, *, with_notes: bool) -> Path:
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    made = control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 4})
    assert made["status"] == "ok", made
    assert host.bundle is not None and host.clock is not None
    host.clock.set_horizon(86400.0)  # a day of the fixture hospital is a whole run for this
    bundle = host.bundle.path
    if with_notes:
        assert (
            control.handle("note", {"caller": OPERATOR, "note": "prepared", "label": "sys"})[
                "status"
            ]
            == "ok"
        )
    control.handle("settings", {"caller": OPERATOR})
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    if with_notes:
        answer = control.handle(
            "work_start",
            {"caller": AGENT, "id": "case-7/w1", "ttlSeconds": 5, "traceparent": TRACE},
        )
        assert answer["status"] == "ok", answer
        control.handle("work_finish", {"caller": AGENT, "id": "case-7/w1", "traceparent": TRACE})
        control.handle("note", {"caller": OPERATOR, "note": "ready", "label": "sys"})
    wait_until(lambda: host.state is RunState.COMPLETED and host.bundle is None)
    return bundle


def test_notes_and_trace_context_are_in_the_log_and_change_nothing_of_the_run(
    tmp_path: Path,
) -> None:
    noted = run(tmp_path / "noted", with_notes=True)
    plain = run(tmp_path / "plain", with_notes=False)
    entries = list(read_entries(noted / "log.ndjson"))
    notes = [e for e in entries if e["kind"] == "run" and e["payload"].get("event") == "note"]
    assert [n["payload"]["note"] for n in notes] == ["prepared", "ready"]
    assert all(n["payload"]["label"] == "sys" for n in notes)
    work = [
        e
        for e in entries
        if e["kind"] == "control" and e["payload"].get("action") in ("work_start", "work_finish")
    ]
    assert work and all(e["actor"] == "sys:case-7" for e in work)
    assert all(e["payload"]["body"]["traceparent"] == TRACE for e in work)
    # A lease, a note and trace context are execution details: the run is the same run.
    assert open_identity(noted).simulation_digest == open_identity(plain).simulation_digest
