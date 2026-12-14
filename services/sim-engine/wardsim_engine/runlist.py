# SPDX-License-Identifier: Apache-2.0
"""The list of runs — the only thing about a run kept in a database (Choice 3).

The run's log, measures and snapshots live in its bundle, a folder on disk. This table says which
runs exist and where their bundles are; it holds no log rows.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool


class _Base(DeclarativeBase):
    pass


class HospitalRunRow(_Base):
    __tablename__ = "hospital_runs"

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String)
    seed: Mapped[str] = mapped_column(String)  # a 63-bit seed does not fit every integer column
    bundle_path: Mapped[str] = mapped_column(String)
    resolved_parameters_hash: Mapped[str] = mapped_column(String, default="")


class RunList:
    """Which runs exist, and where their bundles are."""

    def __init__(self, db_url: str = "sqlite:///:memory:") -> None:
        if db_url.startswith("sqlite") and ":memory:" in db_url:
            # An in-memory SQLite database exists per connection; share one across threads.
            self._engine = create_engine(
                db_url, connect_args={"check_same_thread": False}, poolclass=StaticPool
            )
        else:
            self._engine = create_engine(db_url)
        _Base.metadata.create_all(self._engine)

    def add(self, run_id: str, *, seed: int, bundle_path: str, parameters_hash: str = "") -> None:
        with Session(self._engine) as session:
            session.add(
                HospitalRunRow(
                    run_id=run_id,
                    created_at=datetime.now(UTC),
                    state="SEEDING",
                    seed=str(seed),
                    bundle_path=bundle_path,
                    resolved_parameters_hash=parameters_hash,
                )
            )
            session.commit()

    def set_state(self, run_id: str, state: str) -> None:
        with Session(self._engine) as session:
            row = session.get(HospitalRunRow, run_id)
            if row is not None:
                row.state = state
                session.commit()

    def all(self) -> list[dict[str, Any]]:
        with Session(self._engine) as session:
            rows = session.scalars(select(HospitalRunRow).order_by(HospitalRunRow.created_at))
            return [
                {
                    "runId": r.run_id,
                    "createdAt": r.created_at.isoformat(),
                    "state": r.state,
                    "seed": int(r.seed),
                    "bundlePath": r.bundle_path,
                    "resolvedParametersHash": r.resolved_parameters_hash,
                }
                for r in rows
            ]

    def tables(self) -> list[str]:
        """The tables this store owns — there is exactly one, and it holds no log."""
        return sorted(_Base.metadata.tables)
