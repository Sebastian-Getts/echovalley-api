"""Schema drift check tests."""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.db.schema_check import (
    REQUIRED_TABLES,
    check_required_tables,
    check_schema_drift,
)
from app import models as _models  # noqa: F401 - register all model metadata


def _sqlite_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return engine, Session()


def test_schema_drift_empty_when_db_matches_model():
    engine, session = _sqlite_session()
    try:
        Base.metadata.create_all(bind=engine)
        assert check_schema_drift(session) == {}
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_schema_drift_reports_missing_columns():
    engine, session = _sqlite_session()
    try:
        Base.metadata.create_all(bind=engine)
        # Drop one of the grading_status columns added in PR 1.
        session.execute(text(
            "ALTER TABLE t_practice_sessions DROP COLUMN grading_status"
        ))
        session.execute(text(
            "ALTER TABLE t_practice_sessions DROP COLUMN released_at"
        ))
        session.commit()
        drift = check_schema_drift(session)
        assert "t_practice_sessions" in drift
        assert "grading_status" in drift["t_practice_sessions"]
        assert "released_at" in drift["t_practice_sessions"]
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_required_tables_reports_missing_required_tables():
    engine, session = _sqlite_session()
    try:
        # Only create a subset of the required tables.
        Base.metadata.tables["t_users"].create(bind=engine)
        missing = check_required_tables(session)
        assert set(REQUIRED_TABLES) - {"t_users"} <= set(missing)
        assert "t_users" not in missing
    finally:
        session.close()
        engine.dispose()