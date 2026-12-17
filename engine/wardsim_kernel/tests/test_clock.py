# SPDX-License-Identifier: Apache-2.0
"""The kernel clock: every edge of the state diagram in ARCHITECTURE §5.1 (phase H2)."""

from __future__ import annotations

import threading
from typing import Any

import pytest
from wardsim_kernel.clock import ClockEvent, ClockSettings, ClockState, KernelClock
from wardsim_kernel.testing import FakeWall
from wardsim_testing import wait_until


def make(**settings: Any) -> tuple[KernelClock, FakeWall, list[ClockEvent]]:
    wall = FakeWall()
    base: dict[str, Any] = {"tail_seconds": 2.0, "max_hold_seconds": 60.0}
    base.update(settings)
    clock = KernelClock(ClockSettings(**base), wall=wall)
    events: list[ClockEvent] = []
    clock.add_listener(events.append)
    return clock, wall, events


def run_until(clock: KernelClock, condition: Any, limit: int = 500) -> None:
    for _ in range(limit):
        if condition():
            return
        if not clock.tick():
            break
    assert condition(), "the clock never reached the expected condition"


def kinds(events: list[ClockEvent]) -> list[str]:
    return [e.kind for e in events]


# ------------------------------------------------------------------- jumping


def test_jumps_straight_to_the_next_event_with_no_wall_clock_wait() -> None:
    clock, wall, _ = make()
    seen: list[float] = []
    clock.schedule(3600.0, lambda: seen.append(clock.now))
    clock.schedule(86400.0, lambda: seen.append(clock.now))
    start = wall.t
    run_until(clock, lambda: len(seen) == 2)
    assert seen == [3600.0, 86400.0]
    assert wall.t == start  # a simulated day cost no real time
    assert clock.state is ClockState.JUMPING


def test_two_events_at_one_instant_both_run_before_the_in_flight_set_is_looked_at() -> None:
    clock, _, _ = make()
    order: list[str] = []

    def first() -> None:
        order.append("first")
        clock.start_work("agent-1")  # work starts in the middle of the instant

    clock.schedule(10.0, first)
    clock.schedule(10.0, lambda: order.append("second"))
    clock.add_settle_hook(lambda _t: order.append("settled") is not None and False)
    run_until(clock, lambda: clock.state is ClockState.HOLDING)
    assert order == ["first", "second", "settled"]
    assert clock.now == 10.0


def test_an_event_scheduled_during_an_instant_for_the_same_instant_runs_in_it() -> None:
    clock, _, _ = make()
    order: list[str] = []
    clock.schedule(5.0, lambda: (order.append("a"), clock.schedule(0.0, lambda: order.append("b"))))
    clock.schedule(6.0, lambda: order.append("c"))
    run_until(clock, lambda: len(order) == 3)
    assert order == ["a", "b", "c"]


def test_events_at_one_instant_run_in_the_order_they_were_scheduled() -> None:
    clock, _, _ = make()
    order: list[int] = []
    for i in range(20):
        clock.schedule(7.0, lambda i=i: order.append(i))
    run_until(clock, lambda: len(order) == 20)
    assert order == list(range(20))


# ------------------------------------------------------------ holding and tail


def test_holds_while_work_is_in_flight_and_moves_after_the_tail() -> None:
    clock, wall, events = make(tail_seconds=2.0)
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    clock.start_work("agent-1", ttl=1000.0)

    clock.tick()
    assert clock.state is ClockState.HOLDING
    assert clock.read().holding is True
    assert clock.now == 0.0 and not fired  # refused to advance

    assert clock.finish_work("agent-1") is True
    finished_at = wall.t
    run_until(clock, lambda: clock.state is ClockState.TAIL)
    assert clock.read().holding is True
    assert not fired
    run_until(clock, lambda: bool(fired))
    assert fired == [100.0]
    assert wall.t - finished_at == pytest.approx(2.0)  # exactly one tail
    assert "lease_started" in kinds(events) and "lease_finished" in kinds(events)


def test_work_arriving_during_the_tail_returns_the_clock_to_holding() -> None:
    clock, _, _ = make(tail_seconds=5.0)
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    clock.start_work("a", ttl=1000.0)
    clock.tick()
    clock.finish_work("a")
    run_until(clock, lambda: clock.state is ClockState.TAIL)
    clock.start_work("b", ttl=1000.0)
    run_until(clock, lambda: clock.state is ClockState.HOLDING)
    assert not fired
    clock.finish_work("b")
    run_until(clock, lambda: bool(fired))


def test_a_lease_never_finished_expires_and_the_run_continues() -> None:
    clock, wall, events = make(tail_seconds=1.0)
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    clock.start_work("crashed-reporter", ttl=30.0)
    start = wall.t
    run_until(clock, lambda: bool(fired))
    assert wall.t - start == pytest.approx(31.0)  # the lease's life, then one tail
    expired = [e for e in events if e.kind == "lease_expired"]
    assert [e.detail["work_id"] for e in expired] == ["crashed-reporter"]
    assert clock.finish_work("crashed-reporter") is False


def test_renewing_a_lease_extends_it() -> None:
    clock, wall, _ = make()
    clock.start_work("a", ttl=10.0)
    clock.tick()
    wall.advance(8.0)
    clock.start_work("a", ttl=10.0)
    wall.advance(8.0)
    clock.tick()
    assert clock.in_flight() == ["a"]


def test_maximum_hold_stops_a_stuck_set_freezing_the_run_and_is_recorded() -> None:
    clock, wall, events = make(max_hold_seconds=60.0, tail_seconds=0.0)
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    start = wall.t

    def keep_alive() -> bool:
        # A reporter that starts the same work again the moment it is abandoned: left to itself
        # the lease would never end.
        if "stuck" not in clock.in_flight():
            clock.start_work("stuck", ttl=1000.0)
        return bool(fired)

    run_until(clock, keep_alive, limit=5000)
    assert fired == [100.0]  # the clock moved on although the work was reported again at once
    hits = [e for e in events if e.kind == "max_hold_reached"]
    assert hits and hits[0].detail["abandoned"] == ["stuck"]
    assert hits[0].wall_time - start >= 60.0
    assert clock.in_flight() == ["stuck"]  # and it will hold again after this instant
    clock.tick()
    clock.tick()
    assert clock.state is ClockState.HOLDING


def test_an_observable_publish_starts_a_tail_so_agents_can_report_work() -> None:
    clock, wall, _ = make(tail_seconds=2.0)
    fired: list[float] = []
    clock.schedule(10.0, lambda: fired.append(clock.now))
    clock.schedule(20.0, lambda: fired.append(clock.now))
    clock.add_settle_hook(lambda sim_time: sim_time == 10.0)  # publishes at t=10 only
    start = wall.t
    run_until(clock, lambda: len(fired) == 1)
    run_until(clock, lambda: clock.state is ClockState.TAIL)
    run_until(clock, lambda: len(fired) == 2)
    assert wall.t - start == pytest.approx(2.0)


def test_no_tail_after_a_publish_when_the_setting_is_off() -> None:
    clock, wall, _ = make(tail_seconds=2.0, tail_after_publish=False)
    fired: list[float] = []
    clock.schedule(10.0, lambda: fired.append(clock.now))
    clock.schedule(20.0, lambda: fired.append(clock.now))
    clock.add_settle_hook(lambda _t: True)
    start = wall.t
    run_until(clock, lambda: len(fired) == 2)
    assert wall.t == start


# ------------------------------------------------------------------ injection


def test_renewing_a_lease_does_not_restart_the_hold_limit() -> None:
    """Published in the attaching guide (decision 408): the hold limit counts from the first
    lease of an unbroken hold; a renewal moves its lease's expiry, never the hold's start."""
    clock, wall, events = make(max_hold_seconds=60.0, tail_seconds=0.0)
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    start = wall.t
    clock.start_work("thinking", ttl=20.0)

    def renewed_until_abandoned() -> bool:
        if "thinking" in clock.in_flight():
            wall.advance(10.0)  # ten seconds of thinking, then the lease renewed: never expired
            clock.start_work("thinking", ttl=20.0)
        return any(e.kind == "max_hold_reached" for e in events)

    run_until(clock, renewed_until_abandoned, limit=5000)
    hit = next(e for e in events if e.kind == "max_hold_reached")
    assert "lease_renewed" in kinds(events)
    assert hit.detail["abandoned"] == ["thinking"]
    assert 60.0 <= hit.wall_time - start < 80.0  # the limit from the first lease, not a renewal


def test_an_injected_action_runs_at_the_current_instant_while_the_clock_holds() -> None:
    clock, _, _ = make()
    clock.schedule(50.0, lambda: clock.start_work("agent"))
    clock.schedule(500.0, lambda: None)
    run_until(clock, lambda: clock.state is ClockState.HOLDING)
    seen: list[float] = []
    clock.inject(lambda: seen.append(clock.now))
    run_until(clock, lambda: bool(seen))
    assert seen == [50.0]  # at the held instant, not at the next event
    assert clock.state is ClockState.HOLDING or clock.in_flight() == ["agent"]


# --------------------------------------------------------------------- timers


def test_a_timer_fires_at_the_right_simulated_time_and_does_not_hold_the_clock() -> None:
    clock, wall, events = make()
    fired: list[tuple[str, str, float]] = []
    clock.add_timer_listener(lambda topic, who, t: fired.append((topic, who, t)) is not None)
    clock.wake_at(14.5 * 3600, "agents.bed-manager", requester="agent-9")
    assert clock.in_flight() == []
    start = wall.t
    run_until(clock, lambda: bool(fired))
    assert fired == [("agents.bed-manager", "agent-9", 14.5 * 3600)]
    assert "timer_fired" in kinds(events)
    assert wall.t - start <= 2.0  # at most the tail after its publish; never a hold


def test_a_timer_set_in_the_past_fires_now() -> None:
    clock, _, _ = make()
    clock.schedule(100.0, lambda: clock.wake_at(10.0, "late"))
    fired: list[float] = []
    clock.add_timer_listener(lambda _topic, _who, t: fired.append(t) is not None and False)
    run_until(clock, lambda: bool(fired))
    assert fired == [100.0]


# ------------------------------------------------------------ operator control


def test_operator_pause_from_jumping_and_from_holding() -> None:
    clock, _, events = make()
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))

    clock.tick()
    assert clock.state is ClockState.JUMPING
    clock.pause()
    for _ in range(10):
        clock.tick()
    assert clock.state is ClockState.PAUSED and not fired
    clock.resume()
    run_until(clock, lambda: bool(fired))
    fired.clear()
    clock.schedule(100.0, lambda: fired.append(clock.now))

    clock.start_work("agent", ttl=1000.0)
    run_until(clock, lambda: clock.state is ClockState.HOLDING)
    clock.pause()
    run_until(clock, lambda: clock.state is ClockState.PAUSED)
    clock.resume()
    run_until(clock, lambda: clock.state is ClockState.HOLDING)
    clock.finish_work("agent")
    run_until(clock, lambda: bool(fired))
    changes = [
        (e.detail["previous"], e.detail["state"]) for e in events if e.kind == "state_changed"
    ]
    assert ("jumping", "paused") in changes
    assert ("paused", "jumping") in changes
    assert ("holding", "paused") in changes
    assert ("paused", "holding") in changes


def test_agents_have_no_way_to_move_the_clock() -> None:
    public = {name for name in dir(KernelClock) if not name.startswith("_")}
    assert not public & {"step", "set_time", "advance", "set_factor", "jump_to"}


# ------------------------------------------------------------ horizon and stop


def test_the_run_finishes_at_its_horizon() -> None:
    clock, _, events = make()
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    clock.schedule(900.0, lambda: fired.append(clock.now))
    clock.set_horizon(500.0)
    while clock.tick():
        pass
    assert fired == [100.0]
    assert clock.now == 500.0
    assert clock.state is ClockState.FINISHED
    assert "horizon_reached" in kinds(events)


def test_quiet_speed_paces_the_gap_between_events() -> None:
    clock, wall, _ = make(quiet_speed=60.0)  # one simulated minute per real second
    fired: list[float] = []
    clock.schedule(600.0, lambda: fired.append(clock.now))
    start = wall.t
    run_until(clock, lambda: bool(fired))
    assert wall.t - start == pytest.approx(10.0)


# ------------------------------------------------------- events as data


def test_registered_events_are_data_and_survive_a_restore() -> None:
    clock, _, _ = make()
    seen: list[tuple[str, float]] = []
    clock.register_handler("test.note", lambda payload: seen.append((payload["text"], clock.now)))
    clock.schedule_event(10.0, "test.note", {"text": "a"})
    clock.schedule_event(30.0, "test.note", {"text": "c"})
    clock.schedule_event(30.0, "test.note", {"text": "d"})
    clock.schedule_event(20.0, "test.note", {"text": "b"})
    run_until(clock, lambda: len(seen) == 1)
    saved_time, saved = clock.now, clock.pending_events()
    assert [e.payload["text"] for e in saved] == ["b", "c", "d"]
    assert not clock.has_transient_events()

    fresh, _, _ = make()
    replay: list[tuple[str, float]] = []
    fresh.register_handler("test.note", lambda p: replay.append((p["text"], fresh.now)))
    fresh.restore(saved_time, saved)
    run_until(fresh, lambda: len(replay) == 3)
    run_until(clock, lambda: len(seen) == 4)
    assert replay == seen[1:] == [("b", 20.0), ("c", 30.0), ("d", 30.0)]


def test_an_event_can_be_cancelled() -> None:
    clock, _, _ = make()
    seen: list[str] = []
    clock.register_handler("test.note", lambda payload: seen.append(payload["text"]))
    keep = clock.schedule_event(10.0, "test.note", {"text": "keep"})
    drop = clock.schedule_event(5.0, "test.note", {"text": "drop"})
    assert clock.cancel(drop) is True
    run_until(clock, lambda: bool(seen))
    assert seen == ["keep"]
    assert clock.cancel(keep) is False


def test_scheduling_an_unregistered_kind_is_refused() -> None:
    clock, _, _ = make()
    with pytest.raises(KeyError):
        clock.schedule_event(1.0, "nobody.home")
    with pytest.raises(ValueError):
        clock.register_handler("kernel.mine", lambda _p: None)
    with pytest.raises(ValueError):
        clock.schedule_event(-1.0, "kernel.timer")


def test_a_plain_callback_is_flagged_as_not_snapshot_safe() -> None:
    clock, _, _ = make()
    clock.schedule(10.0, lambda: None)
    assert clock.has_transient_events()


# --------------------------------------------------------- the real thread


def test_runs_on_its_own_thread_and_holds_for_a_lease_from_another_thread() -> None:
    clock = KernelClock(ClockSettings(tail_seconds=0.05, max_hold_seconds=5.0))
    fired = threading.Event()
    clock.schedule(3600.0, fired.set)
    clock.start_work("agent", ttl=5.0)
    clock.start()
    try:
        wait_until(lambda: clock.read().state is ClockState.HOLDING, what="the clock holding")
        assert not fired.is_set()  # holding: an hour of simulated time does not pass
        assert clock.read().holding is True
        clock.finish_work("agent")
        assert fired.wait(120)
        assert clock.now == 3600.0
    finally:
        clock.stop()
    assert clock.join(120)
    assert clock.state is ClockState.STOPPED


# --------------------------------------------------------------------- probes


def test_a_probe_holds_the_clock_without_anyone_reporting_work() -> None:
    clock, wall, events = make(tail_seconds=1.0)
    outstanding = {"n": 2}
    clock.add_in_flight_probe("bus", lambda: outstanding["n"])
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    for _ in range(5):
        clock.tick()
    assert clock.state is ClockState.HOLDING and not fired
    assert clock.read().in_flight == 2 and clock.in_flight() == []  # no lease was ever started
    outstanding["n"] = 0
    released_at = wall.t
    run_until(clock, lambda: bool(fired))
    assert wall.t - released_at == pytest.approx(1.0)  # the same tail as a lease ending
    assert [e.kind for e in events if e.kind.startswith("probe_")] == [
        "probe_holding",
        "probe_released",
    ]


def test_the_maximum_hold_applies_to_a_probe_that_never_clears() -> None:
    clock, wall, events = make(max_hold_seconds=10.0, tail_seconds=0.0)
    clock.add_in_flight_probe("bus", lambda: 1)
    fired: list[float] = []
    clock.schedule(100.0, lambda: fired.append(clock.now))
    start = wall.t
    run_until(clock, lambda: bool(fired), limit=5000)
    hit = next(e for e in events if e.kind == "max_hold_reached")
    assert hit.detail["abandoned"] == ["probe:bus"]
    assert 10.0 <= wall.t - start < 11.0


def test_work_handed_in_while_paused_runs_at_that_instant_and_time_does_not_move() -> None:
    clock, _, _ = make()
    later: list[float] = []
    clock.schedule(100.0, lambda: later.append(clock.now))
    settled: list[float] = []
    clock.add_settle_hook(lambda now: settled.append(now) or False)
    clock.tick()  # it has decided to jump to 100
    clock.pause()
    clock.tick()
    assert clock.state is ClockState.PAUSED
    ran: list[float] = []
    clock.inject(lambda: ran.append(clock.now))
    for _ in range(5):
        clock.tick()
    assert ran == [0.0] and settled == [0.0] and not later and clock.now == 0.0
    clock.resume()
    run_until(clock, lambda: bool(later))
    assert later == [100.0]
