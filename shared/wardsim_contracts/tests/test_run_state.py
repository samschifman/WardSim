# SPDX-License-Identifier: Apache-2.0
"""Tests for the run-state machine (ARCHITECTURE §10.3)."""

from __future__ import annotations

from wardsim_contracts import (
    TERMINAL_STATES,
    VALID_TRANSITIONS,
    RunState,
    can_reset,
    can_transition,
)


def test_all_states_present() -> None:
    assert {s.value for s in RunState} == {
        "IDLE",
        "SEEDING",
        "RUNNING",
        "PAUSED",
        "COMPLETED",
        "STOPPED",
        "FAILED",
    }


def test_happy_path_transitions() -> None:
    assert can_transition(RunState.IDLE, RunState.SEEDING)
    assert can_transition(RunState.SEEDING, RunState.RUNNING)
    assert can_transition(RunState.RUNNING, RunState.PAUSED)
    assert can_transition(RunState.PAUSED, RunState.RUNNING)
    assert can_transition(RunState.RUNNING, RunState.COMPLETED)


def test_illegal_transitions_rejected() -> None:
    assert not can_transition(RunState.IDLE, RunState.RUNNING)
    assert not can_transition(RunState.COMPLETED, RunState.RUNNING)
    assert not can_transition(RunState.STOPPED, RunState.RUNNING)
    assert not can_transition(RunState.IDLE, RunState.PAUSED)


def test_terminal_states_have_no_outgoing_flow() -> None:
    for state in TERMINAL_STATES:
        assert VALID_TRANSITIONS[state] == frozenset()


def test_reset_allowed_from_any_non_idle_state() -> None:
    assert not can_reset(RunState.IDLE)
    for state in RunState:
        if state is not RunState.IDLE:
            assert can_reset(state)


def test_transition_table_covers_every_state() -> None:
    assert set(VALID_TRANSITIONS) == set(RunState)
