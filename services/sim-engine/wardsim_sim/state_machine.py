# SPDX-License-Identifier: Apache-2.0
"""Run-state machine wrapper around wardsim_contracts transitions.

Provides a stateful object with transition validation and an optional
callback on every state change (used by SimEngine to persist + emit events).
"""

from __future__ import annotations

from collections.abc import Callable

from wardsim_contracts.run_state import TERMINAL_STATES, can_reset, can_transition

from wardsim_contracts import RunState


class IllegalTransitionError(Exception):
    """Raised when a requested state transition is not allowed."""

    def __init__(self, src: RunState, dst: RunState) -> None:
        self.src = src
        self.dst = dst
        super().__init__(f"Cannot transition from {src.value} to {dst.value}")


class IllegalResetError(Exception):
    """Raised when reset is attempted from IDLE."""

    def __init__(self) -> None:
        super().__init__("Cannot reset from IDLE")


class RunStateMachine:
    """Stateful run-state machine using wardsim_contracts transitions."""

    def __init__(
        self,
        initial: RunState = RunState.IDLE,
        on_change: Callable[[RunState, RunState], None] | None = None,
    ) -> None:
        self._state = initial
        self._on_change = on_change

    @property
    def current(self) -> RunState:
        return self._state

    @property
    def is_terminal(self) -> bool:
        return self._state in TERMINAL_STATES

    def transition(self, target: RunState) -> None:
        if not can_transition(self._state, target):
            raise IllegalTransitionError(self._state, target)
        old = self._state
        self._state = target
        if self._on_change:
            self._on_change(old, target)

    def reset(self) -> None:
        if not can_reset(self._state):
            raise IllegalResetError()
        old = self._state
        self._state = RunState.IDLE
        if self._on_change:
            self._on_change(old, RunState.IDLE)
