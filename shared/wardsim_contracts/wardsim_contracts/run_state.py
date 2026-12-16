# SPDX-License-Identifier: Apache-2.0
"""The WardSim simulation run-state machine.

The run lifecycle of the control face (``docs/full-hospital/ARCHITECTURE.md`` §10.3):

    IDLE → SEEDING → RUNNING ⇄ PAUSED → (COMPLETED | STOPPED)

`reset` returns to IDLE from any non-IDLE state and is modeled separately from the
scheduled-flow transitions (it is an operator action, not part of the normal progression).
"""

from __future__ import annotations

from enum import StrEnum


class RunState(StrEnum):
    """Lifecycle state of a simulation run."""

    IDLE = "IDLE"
    SEEDING = "SEEDING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    STOPPED = "STOPPED"
    #: The run could not go on — the record server refused a write, say (E16). The reason is in
    #: the run log; only ``reset`` leaves it.
    FAILED = "FAILED"


#: Allowed scheduled-flow transitions (does not include the operator `reset`; see ``can_reset``).
VALID_TRANSITIONS: dict[RunState, frozenset[RunState]] = {
    RunState.IDLE: frozenset({RunState.SEEDING}),
    RunState.SEEDING: frozenset({RunState.RUNNING, RunState.STOPPED}),
    RunState.RUNNING: frozenset(
        {RunState.PAUSED, RunState.COMPLETED, RunState.STOPPED, RunState.FAILED}
    ),
    RunState.PAUSED: frozenset(
        {RunState.RUNNING, RunState.COMPLETED, RunState.STOPPED, RunState.FAILED}
    ),
    RunState.COMPLETED: frozenset(),
    RunState.STOPPED: frozenset(),
    RunState.FAILED: frozenset(),
}

#: States from which a run cannot progress further (only `reset` can leave them).
TERMINAL_STATES: frozenset[RunState] = frozenset(
    {RunState.COMPLETED, RunState.STOPPED, RunState.FAILED}
)


def can_transition(src: RunState, dst: RunState) -> bool:
    """Return ``True`` if ``src → dst`` is a valid scheduled-flow transition.

    The operator `reset` action (→ ``IDLE``) is handled by :func:`can_reset`, not here.
    """
    return dst in VALID_TRANSITIONS[src]


def can_reset(src: RunState) -> bool:
    """Return ``True`` if a `reset` is allowed from ``src`` (any state except ``IDLE``)."""
    return src is not RunState.IDLE
