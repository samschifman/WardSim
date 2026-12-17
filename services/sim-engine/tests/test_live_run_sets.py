# SPDX-License-Identifier: Apache-2.0
"""Part 4, H75: a live run made from a run set is the run ``wardsim run set`` makes, made
behind an answer given at once, and idempotent by its attempt id."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.bundle import open_identity
from wardsim_contracts.run_set import RunSet
from wardsim_contracts.run_state import RunState
from wardsim_engine.control import ControlFace, manifest_for
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost
from wardsim_engine.runner import predicted_spec, resolved_attach_options, run_one
from wardsim_kernel.bundle import content_hash
from wardsim_testing import wait_until

from wardsim_record import MemoryBackend

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
OPERATOR = {"id": "sam", "role": "operator"}


def a_run_set(**extra: object) -> RunSet:
    base: dict[str, object] = {
        "name": "live",
        "manifest": "fixture",
        "seeds": [3],
        "length": "4h",
        "warmUp": "6h",
        "overrides": {"population/walk-in-per-day/value": 110},
        "disruptions": ["fixture-rush"],
    }
    return RunSet.model_validate({**base, **extra})


def wait_made(control: ControlFace, timeout: float = 120.0) -> dict[str, Any]:
    wait_until(lambda: control.state().get("made") or control.state().get("error"), timeout)
    return control.state()


def run_to_end(control: ControlFace, host: EngineHost) -> None:
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    wait_until(lambda: host.state is RunState.COMPLETED and host.bundle is None)


def test_a_live_run_from_a_run_set_is_the_run_the_runner_predicts_and_makes(
    tmp_path: Path,
) -> None:
    run_set = a_run_set()
    predicted = content_hash(
        predicted_spec(
            FIXTURES, manifest_for(FIXTURES, run_set), (), resolved_attach_options(run_set)
        )
    )
    host = EngineHost(runs_dir=tmp_path / "live", record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    body = {"caller": OPERATOR, "runSet": run_set.model_dump(mode="json", by_alias=True)}
    made = control.handle("run_create", {**body, "seed": 3, "attempt": "a-1"})
    assert made["status"] == "ok" and made["made"] is False
    state = wait_made(control)
    assert state == {"state": "SEEDING", "runId": made["runId"], "attempt": "a-1", "made": True}
    assert host.bundle is not None
    bundle = host.bundle.path
    assert open_identity(bundle).run_spec_digest == predicted
    run_to_end(control, host)
    alone = run_one(FIXTURES, run_set, 3, tmp_path / "alone")
    assert alone.run_spec_digest == predicted
    assert open_identity(bundle).simulation_digest == alone.simulation_digest


def test_making_a_run_with_a_long_warm_up_answers_at_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The warm-up is held until the answer is in hand: had the answer waited for it, the
    answer would never have come (the warm-up is let go only after it)."""
    import wardsim_engine.control as control_module

    real, release = control_module.settings_for_run_set, threading.Event()

    def held(*args: Any, **kwargs: Any) -> Any:
        assert release.wait(120), "the answer never came"
        return real(*args, **kwargs)

    monkeypatch.setattr(control_module, "settings_for_run_set", held)
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    run_set = a_run_set(warmUp="6h", length="1h")
    made = control.handle(
        "run_create",
        {"caller": OPERATOR, "runSet": run_set.model_dump(mode="json", by_alias=True), "seed": 1},
    )
    assert made["status"] == "ok"
    assert control.state()["state"] == "SEEDING" and control.state()["made"] is False
    # Nothing else may be made or started meanwhile.
    assert control.handle("start", {"caller": OPERATOR})["code"] == "lifecycle"
    assert control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture"})["code"] == (
        "lifecycle"
    )
    # That it is made later, and is the run predicted, is the first test's.
    release.set()
    assert wait_made(control)["made"] is True


def test_one_attempt_id_makes_one_run(tmp_path: Path) -> None:
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    body = {
        "caller": OPERATOR,
        "runSet": a_run_set().model_dump(mode="json", by_alias=True),
        "seed": 3,
        "attempt": "trial-x/a-7",
    }
    first = control.handle("run_create", body)
    again = control.handle("run_create", body)
    assert again["runId"] == first["runId"] and again["again"] is True
    wait_made(control)
    third = control.handle("run_create", body)
    assert third["runId"] == first["runId"] and third["made"] is True
    assert control.state()["attempt"] == "trial-x/a-7"
    assert len(list(tmp_path.iterdir())) == 1


def test_a_write_between_made_and_started_is_refused(tmp_path: Path) -> None:
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    gateway = GatewayFace(host)
    control.handle(
        "run_create",
        {
            "caller": OPERATOR,
            "runSet": a_run_set().model_dump(mode="json", by_alias=True),
            "seed": 3,
        },
    )
    write = {
        "requestId": "r1",
        "method": "POST",
        "path": "/Task",
        "caller": {"id": "x", "role": "agent"},
    }
    assert gateway.started(write)["code"] == "not_started"  # while it is being made
    wait_made(control)
    assert gateway.started(write)["code"] == "not_started"  # made, not started
    assert host.record is not None and len(host.record) >= 0


def test_attached_runs_carry_their_clock_and_digests_unattended_ones_do_not(
    tmp_path: Path,
) -> None:
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    run_set = a_run_set(attached=["sys"], warmUp="2h")
    control.handle(
        "run_create",
        {
            "caller": OPERATOR,
            "runSet": run_set.model_dump(mode="json", by_alias=True),
            "seed": 3,
            "clock": {"tailSeconds": 0.2},
            "attachments": [{"label": "sys", "declaration": "d1", "options": "o1"}],
        },
    )
    wait_made(control)
    assert host.bundle is not None
    identity = open_identity(host.bundle.path)
    assert identity.attached == ("sys",)
    assert identity.run_spec["attachOptions"] == {"sys": {"declaration": "d1", "options": "o1"}}
    assert identity.run_spec["clock"]["tailSeconds"] == 0.2
    unattended = predicted_spec(FIXTURES, manifest_for(FIXTURES, a_run_set()), ())
    assert "clock" not in unattended and "attachOptions" not in unattended


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        # A trial's hold limit is the clock's, and part of the run's identity (decision 408).
        ({"maxHoldSeconds": 1800.0}, {"maxHoldSeconds": 1800.0}),
        # Given empty, the simulator's own clock: never the manifest's, which is written for runs
        # with nobody to wait for (decision 407).
        ({}, {}),
    ],
)
def test_an_attached_run_has_the_clock_it_was_given_and_the_simulators_for_the_rest(
    tmp_path: Path,
    make_host: Any,
    given: dict[str, float],
    expected: dict[str, float],
) -> None:
    from wardsim_kernel.clock import ClockSettings

    host = make_host(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    run_set = a_run_set(attached=["sys"], warmUp="2h")
    manifest = manifest_for(FIXTURES, run_set)
    assert manifest.clock.tail_seconds == 0  # the fixture's manifest has no tail
    answer = control.handle(
        "run_create",
        {
            "caller": OPERATOR,
            "runSet": run_set.model_dump(mode="json", by_alias=True),
            "seed": 3,
            "clock": given,
            "attachments": [{"label": "sys", "declaration": "d1", "options": "o1"}],
        },
    )
    assert answer["status"] == "ok", answer
    assert wait_made(control).get("made")
    simulator = ClockSettings()
    want = {
        "tailSeconds": simulator.tail_seconds,
        "maxHoldSeconds": simulator.max_hold_seconds,
        "defaultLeaseTtlSeconds": simulator.default_lease_ttl_seconds,
        "tailAfterPublish": simulator.tail_after_publish,
        **expected,
    }
    assert host.clock is not None
    assert host.clock.settings.max_hold_seconds == want["maxHoldSeconds"]
    assert host.clock.settings.tail_seconds == want["tailSeconds"]
    assert host.bundle is not None
    assert open_identity(host.bundle.path).run_spec["clock"] == want
