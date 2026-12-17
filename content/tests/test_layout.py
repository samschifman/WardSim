# SPDX-License-Identifier: Apache-2.0
"""The layout a run's bundle gives the viewer, for the reference hospital (V1 of the review of
part 2; moved from the engine service's tests, which name no real content)."""

from __future__ import annotations

from pathlib import Path

from wardsim_engine.control import settings_from_manifest

from wardsim_content import ContentLibrary


def test_the_layout_gives_the_acuity_values_in_the_vocabularys_order(tmp_path: Path) -> None:
    import json

    from wardsim_engine.host import EngineHost

    from wardsim_record import MemoryBackend

    content = Path(__file__).resolve().parents[1]
    manifest = ContentLibrary(content).run_manifest("hospital-two-weeks-plain")
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    host.create_run(settings_from_manifest(content, manifest.model_copy(update={"seed": 1})))
    assert host.bundle is not None
    layout = json.loads((host.bundle.path / "layout.json").read_text())
    assert layout["acuity"] == "triage-level"
    assert layout["acuityValues"] == ["1", "2", "3", "4", "5"]
    host.reset()
    host.close()
