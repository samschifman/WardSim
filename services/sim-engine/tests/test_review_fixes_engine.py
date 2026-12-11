# SPDX-License-Identifier: Apache-2.0
"""Defects found by the reviews of part 2, at the engine service (CHANGES_NEEDED §9, §10)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError
from wardsim_content.schema import Books, MemorySection
from wardsim_engine.control import settings_from_manifest

from wardsim_content import ContentLibrary

FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"


def test_e11_how_long_answered_messages_are_kept_is_a_run_setting() -> None:
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    assert settings_from_manifest(FIXTURES, base).answered_kept_seconds == 6 * 3600.0
    kept = base.model_copy(update={"memory": MemorySection(answered_messages_kept="90m")})
    assert settings_from_manifest(FIXTURES, kept).answered_kept_seconds == 90 * 60.0


def test_e11_booking_into_sessions_needs_a_planned_length_from_content() -> None:
    with pytest.raises(ValidationError, match="planned length"):
        Books(place="x", duration="zero", sessions=("param:s",))
    Books(place="x", duration="param:d", sessions=("param:s",))


# ------------------------------------------- E16: a record server that refuses mid-run


def test_e16_a_record_server_that_fails_mid_run_fails_the_run_out_loud(tmp_path: Path) -> None:
    import time

    from wardsim_engine.host import EngineHost
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_contracts import RunState
    from wardsim_record import MemoryBackend

    class Refusing(MemoryBackend):
        def __init__(self) -> None:
            super().__init__()
            self.calls = 0

        def write(self, bundles):  # type: ignore[no-untyped-def]
            self.calls += 1
            if self.calls > 3:
                raise ConnectionError("the record server went away")
            return super().write(bundles)

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5}))
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = EngineHost(runs_dir=tmp_path, record_backend=Refusing())
    events: list[dict[str, object]] = []
    host.add_entry_listener(lambda e: events.append(e.to_dict()))
    host.create_run(settings)
    host.start()
    deadline = time.monotonic() + 30
    while host.state is RunState.RUNNING and time.monotonic() < deadline:
        time.sleep(0.02)
    assert host.state is RunState.FAILED
    failed = [e for e in events if e["payload"].get("event") == "failed"]
    assert failed and "went away" in str(failed[0]["payload"]["reason"])
    assert host.record is not None and host.record.pending() > 0  # kept, not dropped
    host.reset()
    assert host.state is RunState.IDLE


# -------------------------------- A18: reading the clock as the run reaches its end


def test_a18_reading_the_clock_as_the_run_ends_does_not_deadlock() -> None:
    import threading
    import time

    from wardsim_engine.host import EngineHost, RunSettings
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_contracts import RunState

    host = EngineHost()
    readers: list[threading.Thread] = []

    def at_the_end(event):  # type: ignore[no-untyped-def]
        if event.kind == "horizon_reached":
            # Someone reads the clock just then, from another thread, as the viewer does.
            reader = threading.Thread(target=host.read_clock, daemon=True)
            reader.start()
            readers.append(reader)
            time.sleep(0.2)

    host.add_clock_listener(at_the_end)
    host.create_run(RunSettings(length_seconds=1.0, clock=UNATTENDED))
    host.start()
    deadline = time.monotonic() + 10
    while host.state is not RunState.COMPLETED and time.monotonic() < deadline:
        time.sleep(0.02)
    assert host.state is RunState.COMPLETED
    readers[0].join(timeout=5)
    assert not readers[0].is_alive()


# ---------------------------------------- A6: a bus that fails does not stop the run


def test_a6_a_failing_bus_does_not_reach_the_run(tmp_path: Path) -> None:
    import time

    from wardsim_engine.host import EngineHost
    from wardsim_engine.live import LiveView
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_contracts import RunState
    from wardsim_record import MemoryBackend

    class Broken:
        def publish_sync(self, subject: str, data: bytes) -> None:
            raise ConnectionError("the bus is down")

    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(
        FIXTURES, base.model_copy(update={"seed": 5, "length": "6h", "disruptions": ()})
    )
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    live = LiveView(host, Broken())  # type: ignore[arg-type]
    host.create_run(settings)
    host.start()
    deadline = time.monotonic() + 60
    while host.state is RunState.RUNNING and time.monotonic() < deadline:
        time.sleep(0.05)
    assert host.state is RunState.COMPLETED
    assert live.dropped > 0 and live.published == 0


# ------------------------------- A3: stop and reset answer at once; the bundle closes after


def test_a3_stop_answers_at_once_and_the_bundle_closes_after(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    import wardsim_kernel.view as view_module
    from wardsim_engine.host import EngineHost
    from wardsim_engine.warmup import UNATTENDED

    from wardsim_record import MemoryBackend

    real = view_module.build

    def slow(bundle, **kwargs):  # type: ignore[no-untyped-def]
        time.sleep(2.0)  # as a long run's index takes
        return real(bundle, **kwargs)

    monkeypatch.setattr(view_module, "build", slow)
    base = ContentLibrary(FIXTURES).run_manifest("fixture")
    settings = settings_from_manifest(FIXTURES, base.model_copy(update={"seed": 5}))
    settings = type(settings)(**{**settings.__dict__, "clock": UNATTENDED})
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings)
    path = host.bundle.path if host.bundle else None
    host.start()
    time.sleep(0.3)
    began = time.monotonic()
    host.stop()
    assert time.monotonic() - began < 1.0
    assert host.bundle is not None  # still closing
    deadline = time.monotonic() + 30
    while host.bundle is not None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert host.bundle is None and path is not None
    assert (path / "measures.json").is_file() and (path / "view" / "index.json").is_file()
    assert len(list(path.glob("*.parquet"))) <= 1
