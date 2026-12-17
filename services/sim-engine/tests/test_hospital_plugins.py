# SPDX-License-Identifier: Apache-2.0
"""The engine starts with every plug-in at its simplest, and uses the ones bound (phase H7)."""

from __future__ import annotations

from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_plugins.interfaces import CallerView, RequestView

from wardsim_plugins import DEFAULT, INTERFACES, default_registry

OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}


def test_the_simulator_starts_with_every_plug_in_at_its_default() -> None:
    host = EngineHost()
    assert host.plugins.bound == dict.fromkeys(INTERFACES, DEFAULT)
    face = ControlFace(host)
    try:
        created = face.handle("run_create", {"caller": OPERATOR, "lengthSeconds": 60})
        assert created["status"] == "ok"
        assert face.handle("start", {"caller": OPERATOR})["status"] == "ok"
        assert host.kernel is not None
    finally:
        if host.clock is not None:
            host.clock.stop()


def test_a_bound_plug_in_is_the_one_the_engine_uses() -> None:
    class Stroll:
        def quiet_speed(self, requested: float | None) -> float | None:
            return 7.0

    class OperatorsOnly:
        def allowed(self, caller: CallerView | None, request: RequestView) -> bool:
            return caller is not None and caller.role == "operator"

    registry = default_registry()
    registry.register("clock_pacing", "stroll", Stroll)
    registry.register("access", "operators_only", OperatorsOnly)
    host = EngineHost(
        plugins=registry.resolve({"clock_pacing": "stroll", "access": "operators_only"})
    )
    face = ControlFace(host)
    try:
        face.handle("run_create", {"caller": OPERATOR, "lengthSeconds": 60})
        assert host.clock is not None and host.clock.settings.quiet_speed == 7.0
        refused = face.handle("clock_read", {"caller": AGENT})
        assert refused["status"] == "error" and refused["code"] == "forbidden"
        assert face.handle("clock_read", {"caller": OPERATOR})["status"] == "ok"
    finally:
        if host.clock is not None:
            host.clock.stop()


def test_the_run_bundle_records_which_implementations_were_bound(tmp_path) -> None:  # type: ignore[no-untyped-def]
    host = EngineHost(runs_dir=tmp_path)
    face = ControlFace(host)
    created = face.handle("run_create", {"caller": OPERATOR, "lengthSeconds": 60})
    assert host.bundle is not None
    plugins = host.bundle.provenance.manifest["plugins"]
    assert plugins == dict.fromkeys(INTERFACES, DEFAULT)
    assert created["runId"] == host.bundle.provenance.run_id
    face.handle("reset", {"caller": OPERATOR})
    host.close()
