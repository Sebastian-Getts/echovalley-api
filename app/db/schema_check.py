"""
Schema drift check.

Compares the SQLAlchemy model metadata against the actual database schema
and reports columns that are defined in code but missing in the database.

This is a check, not a migration runner. The application never modifies the
schema here — it only logs a loud warning so the next operator run is
forced to look at the SQL files under ``sql/schemas/`` and apply them by
hand (or through an external migration runner such as Alembic).
"""
from typing import Dict, List

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.database import Base
import app.models  # noqa: F401 - register all model metadata


# Tables the application must have for the core flows. Used to make sure we
# are running against the right database, not against a stale sqlite or a
# half-initialized dev DB.
REQUIRED_TABLES = {
    "t_users",
    "t_students",
    "t_questions",
    "t_question_types",
    "t_exam_papers",
    "t_paper_questions",
    "t_practice_sessions",
    "t_answer_records",
}


def _introspect_columns(session: Session, table_name: str) -> set:
    """Return the set of column names that exist in ``table_name``."""
    bind = session.get_bind()
    if bind.dialect.name == "sqlite":
        rows = session.execute(
            text(f"PRAGMA table_info({table_name})")
        ).fetchall()
        return {row[1] for row in rows}
    inspector = inspect(bind)
    if table_name not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns(table_name)}


def check_schema_drift(session: Session) -> Dict[str, List[str]]:
    """Return ``{table_name: [missing_columns]}`` for every model that has at
    least one column declared in code but not present in the database.

    Empty dict means the live schema matches the model metadata for all
    registered tables.
    """
    drift: Dict[str, List[str]] = {}
    for table in Base.metadata.sorted_tables:
        table_name = table.name
        actual = _introspect_columns(session, table_name)
        expected = {column.name for column in table.columns}
        missing = sorted(expected - actual)
        if missing:
            drift[table_name] = missing
    return drift


def check_required_tables(session: Session) -> List[str]:
    """Return the list of required tables that are missing from the DB."""
    bind = session.get_bind()
    inspector = inspect(bind)
    existing = set(inspector.get_table_names())
    return sorted(REQUIRED_TABLES - existing)


def run_startup_schema_checks(session: Session) -> bool:
    """Run schema drift + required-table checks. Print a clear log line and
    return True if everything matches, False otherwise.

    Never raises — the application must still start so an operator can hit
    ``/docs`` and ``/health`` while diagnosing.
    """
    missing_tables = check_required_tables(session)
    drift = check_schema_drift(session)
    if not missing_tables and not drift:
        return True

    print("=" * 60)
    print("⚠ Schema drift detected: SQLAlchemy model is ahead of the DB")
    if missing_tables:
        print(f"  Missing tables: {', '.join(missing_tables)}")
    for table_name, missing_columns in drift.items():
        print(f"  {table_name}: missing columns {', '.join(missing_columns)}")
    print("  Apply pending migrations under sql/schemas/ before serving traffic.")
    print("=" * 60)
    return False