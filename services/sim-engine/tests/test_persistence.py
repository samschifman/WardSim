# SPDX-License-Identifier: Apache-2.0
"""Tests for the persistence layer using SQLite in-memory."""

from __future__ import annotations

from datetime import UTC, datetime

from wardsim_sim.persistence import (
    EventRow,
    RunRow,
    RunScorecardRow,
    append_event,
    create_tables,
    load_latest_run,
    make_engine,
    make_session_factory,
    new_event_id,
    new_run_id,
    next_event_seq,
    query_scorecards,
    save_run,
    save_scorecard,
)


def _make_session():  # type: ignore[no-untyped-def]
    engine = make_engine("sqlite:///:memory:")
    create_tables(engine)
    factory = make_session_factory(engine)
    return factory()


class TestRunCRUD:
    def test_save_and_load_run(self) -> None:
        session = _make_session()
        run_id = new_run_id()
        run = RunRow(
            id=run_id,
            state="IDLE",
            sim_time=0.0,
            speed_factor=60.0,
        )
        save_run(session, run)

        loaded = load_latest_run(session)
        assert loaded is not None
        assert loaded.id == run_id
        assert loaded.state == "IDLE"
        assert loaded.sim_time == 0.0
        assert loaded.speed_factor == 60.0

    def test_load_returns_most_recent(self) -> None:
        session = _make_session()

        r1 = RunRow(
            id=new_run_id(),
            state="COMPLETED",
            sim_time=100.0,
            speed_factor=60.0,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
        save_run(session, r1)

        r2 = RunRow(
            id=new_run_id(),
            state="RUNNING",
            sim_time=50.0,
            speed_factor=30.0,
            created_at=datetime(2026, 1, 2, tzinfo=UTC),
        )
        save_run(session, r2)

        loaded = load_latest_run(session)
        assert loaded is not None
        assert loaded.state == "RUNNING"

    def test_load_returns_none_when_empty(self) -> None:
        session = _make_session()
        assert load_latest_run(session) is None

    def test_update_run_state(self) -> None:
        session = _make_session()
        run_id = new_run_id()
        run = RunRow(id=run_id, state="IDLE", sim_time=0.0, speed_factor=60.0)
        save_run(session, run)

        run.state = "RUNNING"
        run.sim_time = 42.0
        save_run(session, run)

        loaded = load_latest_run(session)
        assert loaded is not None
        assert loaded.state == "RUNNING"
        assert loaded.sim_time == 42.0


class TestEventCRUD:
    def test_append_and_sequence(self) -> None:
        session = _make_session()
        run_id = new_run_id()

        seq0 = next_event_seq(session, run_id)
        assert seq0 == 0

        e1 = EventRow(
            id=new_event_id(),
            run_id=run_id,
            type="sim.started",
            sim_time=0.0,
            wall_time=datetime.now(UTC),
            payload={},
            seq=seq0,
        )
        append_event(session, e1)

        seq1 = next_event_seq(session, run_id)
        assert seq1 == 1

    def test_events_isolated_by_run(self) -> None:
        session = _make_session()
        r1 = new_run_id()
        r2 = new_run_id()

        e1 = EventRow(
            id=new_event_id(),
            run_id=r1,
            type="sim.started",
            sim_time=0.0,
            wall_time=datetime.now(UTC),
            payload={},
            seq=0,
        )
        append_event(session, e1)

        assert next_event_seq(session, r1) == 1
        assert next_event_seq(session, r2) == 0


class TestScorecards:
    def _scorecard(self, run_id: str, scenario_id: str) -> RunScorecardRow:
        return RunScorecardRow(
            run_id=run_id,
            scenario_id=scenario_id,
            completed_at=datetime.now(UTC),
            run_score=0.5,
            scorecard_json={"runId": run_id, "scenarioId": scenario_id},
        )

    def test_empty_filter_returns_all_scenarios(self) -> None:
        session = _make_session()
        save_scorecard(session, self._scorecard(new_run_id(), "scenario_a"))
        save_scorecard(session, self._scorecard(new_run_id(), "scenario_b"))

        cards = query_scorecards(session, "")
        assert len(cards) == 2

    def test_scenario_filter_narrows_results(self) -> None:
        session = _make_session()
        save_scorecard(session, self._scorecard(new_run_id(), "scenario_a"))
        save_scorecard(session, self._scorecard(new_run_id(), "scenario_b"))

        cards = query_scorecards(session, "scenario_a")
        assert len(cards) == 1
        assert cards[0]["scenarioId"] == "scenario_a"
