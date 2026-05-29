# SPDX-License-Identifier: Apache-2.0
"""Tests for the RunStateMachine wrapper."""

from __future__ import annotations

import pytest
from wardsim_contracts.run_state import VALID_TRANSITIONS
from wardsim_sim.state_machine import (
    IllegalResetError,
    IllegalTransitionError,
    RunStateMachine,
)

from wardsim_contracts import RunState


class TestValidTransitions:
    @pytest.mark.parametrize(
        "src,dst",
        [(src, dst) for src, dsts in VALID_TRANSITIONS.items() for dst in dsts],
    )
    def test_valid_transition_succeeds(self, src: RunState, dst: RunState) -> None:
        sm = RunStateMachine(initial=src)
        sm.transition(dst)
        assert sm.current is dst

    def test_idle_to_seeding(self) -> None:
        sm = RunStateMachine()
        sm.transition(RunState.SEEDING)
        assert sm.current is RunState.SEEDING

    def test_seeding_to_running(self) -> None:
        sm = RunStateMachine(initial=RunState.SEEDING)
        sm.transition(RunState.RUNNING)
        assert sm.current is RunState.RUNNING

    def test_running_to_paused(self) -> None:
        sm = RunStateMachine(initial=RunState.RUNNING)
        sm.transition(RunState.PAUSED)
        assert sm.current is RunState.PAUSED

    def test_paused_to_running(self) -> None:
        sm = RunStateMachine(initial=RunState.PAUSED)
        sm.transition(RunState.RUNNING)
        assert sm.current is RunState.RUNNING


class TestInvalidTransitions:
    def test_idle_to_running_fails(self) -> None:
        sm = RunStateMachine()
        with pytest.raises(IllegalTransitionError) as exc_info:
            sm.transition(RunState.RUNNING)
        assert exc_info.value.src is RunState.IDLE
        assert exc_info.value.dst is RunState.RUNNING

    def test_completed_blocks_all(self) -> None:
        sm = RunStateMachine(initial=RunState.COMPLETED)
        for target in RunState:
            if target is RunState.COMPLETED:
                continue
            with pytest.raises(IllegalTransitionError):
                sm.transition(target)

    def test_stopped_blocks_all(self) -> None:
        sm = RunStateMachine(initial=RunState.STOPPED)
        for target in RunState:
            if target is RunState.STOPPED:
                continue
            with pytest.raises(IllegalTransitionError):
                sm.transition(target)


class TestReset:
    @pytest.mark.parametrize("src", [s for s in RunState if s is not RunState.IDLE])
    def test_reset_succeeds_from_non_idle(self, src: RunState) -> None:
        sm = RunStateMachine(initial=src)
        sm.reset()
        assert sm.current is RunState.IDLE

    def test_reset_from_idle_fails(self) -> None:
        sm = RunStateMachine()
        with pytest.raises(IllegalResetError):
            sm.reset()


class TestCallback:
    def test_transition_calls_on_change(self) -> None:
        changes: list[tuple[RunState, RunState]] = []
        sm = RunStateMachine(on_change=lambda old, new: changes.append((old, new)))
        sm.transition(RunState.SEEDING)
        assert changes == [(RunState.IDLE, RunState.SEEDING)]

    def test_reset_calls_on_change(self) -> None:
        changes: list[tuple[RunState, RunState]] = []
        sm = RunStateMachine(
            initial=RunState.RUNNING,
            on_change=lambda old, new: changes.append((old, new)),
        )
        sm.reset()
        assert changes == [(RunState.RUNNING, RunState.IDLE)]


class TestTerminal:
    def test_completed_is_terminal(self) -> None:
        sm = RunStateMachine(initial=RunState.COMPLETED)
        assert sm.is_terminal

    def test_stopped_is_terminal(self) -> None:
        sm = RunStateMachine(initial=RunState.STOPPED)
        assert sm.is_terminal

    def test_running_is_not_terminal(self) -> None:
        sm = RunStateMachine(initial=RunState.RUNNING)
        assert not sm.is_terminal
