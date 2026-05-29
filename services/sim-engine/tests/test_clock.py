# SPDX-License-Identifier: Apache-2.0
"""Tests for the SimClock SimPy wrapper."""

from __future__ import annotations

import time

from wardsim_sim.clock import SimClock


class TestBasicClock:
    def test_initial_time(self) -> None:
        clock = SimClock(initial_time=100.0)
        assert clock.now == 100.0

    def test_default_initial_time(self) -> None:
        clock = SimClock()
        assert clock.now == 0.0

    def test_factor_property(self) -> None:
        clock = SimClock(factor=120.0)
        assert clock.factor == 120.0

    def test_set_factor(self) -> None:
        clock = SimClock(factor=60.0)
        clock.set_factor(120.0)
        assert clock.factor == 120.0


class TestDeterministicRNG:
    def test_same_seed_produces_same_sequence(self) -> None:
        c1 = SimClock(rng_seed=42)
        c2 = SimClock(rng_seed=42)
        seq1 = [c1.rng.random() for _ in range(10)]
        seq2 = [c2.rng.random() for _ in range(10)]
        assert seq1 == seq2

    def test_different_seed_produces_different_sequence(self) -> None:
        c1 = SimClock(rng_seed=42)
        c2 = SimClock(rng_seed=99)
        seq1 = [c1.rng.random() for _ in range(10)]
        seq2 = [c2.rng.random() for _ in range(10)]
        assert seq1 != seq2

    def test_rng_seed_stored(self) -> None:
        clock = SimClock(rng_seed=42)
        assert clock.rng_seed == 42


class TestScheduleAndStep:
    def test_step_advances_to_next_event(self) -> None:
        clock = SimClock()
        results: list[float] = []
        clock.schedule(10.0, lambda: results.append(clock.now))
        clock.step()
        assert clock.now == 10.0
        assert results == [10.0]

    def test_step_returns_false_on_empty(self) -> None:
        clock = SimClock()
        assert clock.step() is False

    def test_multiple_steps(self) -> None:
        clock = SimClock()
        times: list[float] = []
        clock.schedule(5.0, lambda: times.append(clock.now))
        clock.schedule(15.0, lambda: times.append(clock.now))
        clock.step()
        clock.step()
        assert times == [5.0, 15.0]


class TestStartStop:
    def test_start_and_stop(self) -> None:
        clock = SimClock(factor=1000.0)
        results: list[float] = []
        clock.schedule(1.0, lambda: results.append(clock.now))
        clock.start()
        time.sleep(0.1)
        clock.stop()
        assert results == [1.0]

    def test_is_running(self) -> None:
        clock = SimClock(factor=1000.0)
        assert not clock.is_running
        clock.start()
        assert clock.is_running
        clock.stop()
        assert not clock.is_running


class TestPauseResume:
    def test_pause_stops_advancement(self) -> None:
        clock = SimClock(factor=1000.0)
        results: list[float] = []
        clock.schedule(100.0, lambda: results.append(clock.now))
        clock.start()
        time.sleep(0.05)
        clock.pause()
        assert clock.is_paused
        paused_time = clock.now
        time.sleep(0.1)
        assert clock.now == paused_time
        clock.stop()

    def test_resume_continues(self) -> None:
        clock = SimClock(factor=10000.0)
        results: list[float] = []
        clock.schedule(1.0, lambda: results.append(clock.now))
        clock.start()
        time.sleep(0.01)
        clock.pause()
        clock.resume()
        time.sleep(0.1)
        clock.stop()
        assert results == [1.0]
