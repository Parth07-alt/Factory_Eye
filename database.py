"""
Database layer: PostgreSQL via SQLAlchemy with automatic SQLite fallback.

Observations capture factory safety events for dashboard and reporting.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine, func, text
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

Base = declarative_base()

# Canonical UI / domain values
HAZARD_TYPES = ("PPE Violation", "Unsafe Act", "Unsafe Condition", "Zone Breach")
SEVERITY_LEVELS = ("Low", "Medium", "High", "Critical")
STATUS_VALUES = ("Open", "Closed")
SOURCE_VALUES = ("Manual", "Camera", "Voice")


class Observation(Base):
    """Single safety observation row."""

    __tablename__ = "observations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    reporter = Column(String(255), nullable=False, default="")
    department = Column(String(255), nullable=False, default="")
    hazard_type = Column(String(128), nullable=False, default="Unsafe Condition")
    description = Column(Text, nullable=False, default="")
    severity = Column(String(32), nullable=False, default="Low")
    status = Column(String(32), nullable=False, default="Open")
    source = Column(String(32), nullable=False, default="Manual")


def _try_postgres_engine(url: str):
    """Verify Postgres accepts connections; raise if not."""
    eng = create_engine(url, pool_pre_ping=True)
    with eng.connect() as conn:
        conn.execute(text("SELECT 1"))
    return eng


def _build_engine():
    """
    Use DATABASE_URL when it looks like Postgres and is reachable.
    Otherwise fall back to SQLite file safety.db next to the working directory.
    """
    db_url = (os.getenv("DATABASE_URL") or "").strip()
    if db_url.startswith("postgresql"):
        try:
            return _try_postgres_engine(db_url), "postgresql"
        except Exception:
            pass
    sqlite_engine = create_engine(
        "sqlite:///safety.db",
        connect_args={"check_same_thread": False},
    )
    return sqlite_engine, "sqlite"


engine, ACTIVE_BACKEND = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def _row_to_dict(row: Observation) -> dict[str, Any]:
    return {
        "id": row.id,
        "timestamp": row.timestamp,
        "reporter": row.reporter,
        "department": row.department,
        "hazard_type": row.hazard_type,
        "description": row.description,
        "severity": row.severity,
        "status": row.status,
        "source": row.source,
    }


def add_observation(data: dict[str, Any]) -> int | None:
    """
    Persist one observation. Keys: reporter, department, hazard_type, description,
    severity, status, source (optional timestamp).

    Returns new primary key or None on failure.
    """
    init_db()
    session = SessionLocal()
    try:
        obs = Observation(
            reporter=str(data.get("reporter", "")),
            department=str(data.get("department", "")),
            hazard_type=str(data.get("hazard_type", "Unsafe Condition")),
            description=str(data.get("description", "")),
            severity=str(data.get("severity", "Low")),
            status=str(data.get("status", "Open")),
            source=str(data.get("source", "Manual")),
        )
        if data.get("timestamp"):
            obs.timestamp = data["timestamp"]
        session.add(obs)
        session.commit()
        session.refresh(obs)
        return obs.id
    except Exception:
        session.rollback()
        return None
    finally:
        session.close()


def get_all_observations() -> list[dict[str, Any]]:
    """Return all observations as dicts ordered by time ascending."""
    init_db()
    session = SessionLocal()
    try:
        rows = session.query(Observation).order_by(Observation.timestamp.asc()).all()
        return [_row_to_dict(r) for r in rows]
    except Exception:
        return []
    finally:
        session.close()


def get_stats_for_dashboard() -> dict[str, Any]:
    """
    Aggregates for the IE dashboard: totals, counts by hazard_type and status,
    and worst severity seen per hazard bucket (for coloring charts).
    """
    init_db()
    session = SessionLocal()
    try:
        total = session.query(func.count(Observation.id)).scalar() or 0
        open_cnt = (
            session.query(func.count(Observation.id))
            .filter(Observation.status == "Open")
            .scalar()
            or 0
        )
        critical_cnt = (
            session.query(func.count(Observation.id))
            .filter(Observation.severity == "Critical")
            .scalar()
            or 0
        )

        hazard_rows = (
            session.query(Observation.hazard_type, func.count(Observation.id))
            .group_by(Observation.hazard_type)
            .all()
        )
        by_hazard = {h: int(c) for h, c in hazard_rows}

        status_rows = (
            session.query(Observation.status, func.count(Observation.id))
            .group_by(Observation.status)
            .all()
        )
        by_status = {s: int(c) for s, c in status_rows}

        rank = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
        pairs = session.query(Observation.hazard_type, Observation.severity).all()
        worst_by_hazard: dict[str, str] = {}
        for hz, sev in pairs:
            prev = worst_by_hazard.get(hz)
            if prev is None or rank.get(str(sev), 0) > rank.get(prev, 0):
                worst_by_hazard[str(hz)] = str(sev)

        return {
            "by_hazard": by_hazard,
            "by_status": by_status,
            "total": int(total),
            "open": int(open_cnt),
            "critical": int(critical_cnt),
            "worst_severity_by_hazard": worst_by_hazard,
        }
    except Exception:
        return {
            "by_hazard": {},
            "by_status": {},
            "total": 0,
            "open": 0,
            "critical": 0,
            "worst_severity_by_hazard": {},
        }
    finally:
        session.close()

def update_observation_status(obs_id: int, new_status: str) -> bool:
    """Update the status of a specific observation."""
    session = SessionLocal()
    try:
        obs = session.query(Observation).filter(Observation.id == obs_id).first()
        if obs:
            obs.status = new_status
            session.commit()
            return True
        return False
    except Exception:
        session.rollback()
        return False
    finally:
        session.close()


init_db()
