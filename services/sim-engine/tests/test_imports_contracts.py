# SPDX-License-Identifier: Apache-2.0
"""Phase 0 acceptance: the shared contracts import cleanly into sim-engine."""

from __future__ import annotations

from wardsim_sim.engine import SimEngine

from wardsim_contracts import RunState


def test_engine_starts_idle() -> None:
    engine = SimEngine(db_url="sqlite:///:memory:")
    assert engine.state is RunState.IDLE
    engine.close()
