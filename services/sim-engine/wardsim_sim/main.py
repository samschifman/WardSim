# SPDX-License-Identifier: Apache-2.0
"""sim-engine entrypoint (stub).

Proves the shared contracts import cleanly into the service. Real behavior (clock, scenario
playback, FHIR mutation, event emission) lands in DEVELOPMENT_PLAN Phases 3–5.
"""

from __future__ import annotations

from wardsim_contracts import RunState


def initial_state() -> RunState:
    """The run state a freshly-started engine occupies (ARCHITECTURE §7)."""
    return RunState.IDLE


def main() -> int:
    print(f"wardsim sim-engine (stub) — initial run state: {initial_state().value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
