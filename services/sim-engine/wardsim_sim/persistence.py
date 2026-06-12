# SPDX-License-Identifier: Apache-2.0
"""SQLAlchemy 2.x persistence layer for simulation meta-state.

Stores run state, event log, and command audit in the ``wardsim`` PostgreSQL
database (ARCHITECTURE §9). Uses declarative mapping with ``Mapped[]``
annotations. No Alembic yet — ``create_tables()`` handles schema creation.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Float,
    Index,
    Integer,
    String,
    Text,
    create_engine,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool
from wardsim_fhir.tz import sim_timezone


class Base(DeclarativeBase):
    pass


class RunRow(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    state: Mapped[str] = mapped_column(String(20), nullable=False)
    scenario_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scenario_params: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    sim_time: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    speed_factor: Mapped[float] = mapped_column(Float, nullable=False, default=60.0)
    rng_seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class EventRow(Base):
    __tablename__ = "events"
    __table_args__ = (Index("ix_events_run_id_seq", "run_id", "seq"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    sim_time: Mapped[float] = mapped_column(Float, nullable=False)
    wall_time: Mapped[datetime] = mapped_column(nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    caused_by: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)


class CommandRow(Base):
    __tablename__ = "commands"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    body: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(nullable=False)
    applied_at: Mapped[datetime | None] = mapped_column(nullable=True)


class RunScorecardRow(Base):
    __tablename__ = "run_scorecards"

    run_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    scenario_id: Mapped[str] = mapped_column(String(255), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(nullable=False)
    run_score: Mapped[float] = mapped_column(Float, nullable=False)
    scorecard_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


def make_engine(db_url: str) -> Any:
    kwargs: dict[str, Any] = {}
    if db_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in db_url:
            kwargs["poolclass"] = StaticPool
    return create_engine(db_url, **kwargs)


def make_session_factory(engine: Any) -> sessionmaker[Session]:
    return sessionmaker(bind=engine)


def create_tables(engine: Any) -> None:
    Base.metadata.create_all(engine)


def new_run_id() -> str:
    return str(uuid.uuid4())


def new_event_id() -> str:
    return f"evt_{uuid.uuid4().hex[:16]}"


def new_command_id() -> str:
    return f"cmd_{uuid.uuid4().hex[:16]}"


def save_run(session: Session, run: RunRow) -> None:
    session.merge(run)
    session.commit()


def load_latest_run(session: Session) -> RunRow | None:
    stmt = select(RunRow).order_by(RunRow.created_at.desc()).limit(1)
    return session.execute(stmt).scalar_one_or_none()


def append_event(session: Session, event: EventRow) -> None:
    session.add(event)
    session.commit()


def next_event_seq(session: Session, run_id: str) -> int:
    stmt = select(func.coalesce(func.max(EventRow.seq), -1)).where(EventRow.run_id == run_id)
    result: int = session.execute(stmt).scalar_one()
    return result + 1


def append_command(session: Session, cmd: CommandRow) -> None:
    session.add(cmd)
    session.commit()


def query_events(
    session: Session,
    run_id: str,
    since_seq: int = 0,
    limit: int = 500,
) -> list[dict[str, Any]]:
    """Return events for *run_id* with ``seq >= since_seq`` as serializable dicts."""
    stmt = (
        select(EventRow)
        .where(EventRow.run_id == run_id, EventRow.seq >= since_seq)
        .order_by(EventRow.seq)
        .limit(limit)
    )
    rows = session.execute(stmt).scalars().all()
    return [
        {
            "id": r.id,
            "type": r.type,
            "simTime": datetime.fromtimestamp(r.sim_time, tz=sim_timezone()).isoformat(),
            "wallTime": r.wall_time.isoformat(),
            "payload": r.payload,
            "causedBy": r.caused_by,
            "seq": r.seq,
        }
        for r in rows
    ]


def save_scorecard(session: Session, scorecard: RunScorecardRow) -> None:
    session.merge(scorecard)
    session.commit()


def query_scorecards(
    session: Session,
    scenario_id: str,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Return scorecards newest first, optionally filtered to one scenario.

    An empty *scenario_id* means no filter (all scenarios).
    """
    stmt = (
        select(RunScorecardRow)
        .order_by(RunScorecardRow.completed_at.desc())
        .limit(limit)
    )
    if scenario_id:
        stmt = stmt.where(RunScorecardRow.scenario_id == scenario_id)
    rows = session.execute(stmt).scalars().all()
    return [r.scorecard_json for r in rows]
