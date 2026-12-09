# SPDX-License-Identifier: Apache-2.0
"""One setting chooses which engine the service hosts (phase H3; removed in H22)."""

from __future__ import annotations

import pytest
from wardsim_sim import main as v05_main


def test_the_hospital_engine_is_selected_by_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[str] = []
    monkeypatch.setenv("WARDSIM_ENGINE", "hospital")
    monkeypatch.setattr("wardsim_engine.main.main", lambda: called.append("hospital") or 0)
    assert v05_main.main() == 0
    assert called == ["hospital"]


def test_the_hospital_engine_refuses_to_start_with_no_bus(monkeypatch: pytest.MonkeyPatch) -> None:
    from wardsim_engine.main import main

    monkeypatch.delenv("NATS_URL", raising=False)
    assert main() == 1


def test_the_v05_engine_is_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WARDSIM_ENGINE", raising=False)
    monkeypatch.setattr("wardsim_engine.main.main", lambda: pytest.fail("wrong engine"))
    monkeypatch.setattr(
        v05_main, "_configure_logging", lambda: (_ for _ in ()).throw(SystemExit(7))
    )
    with pytest.raises(SystemExit) as stopped:
        v05_main.main()
    assert stopped.value.code == 7  # it went down the v0.5 path
