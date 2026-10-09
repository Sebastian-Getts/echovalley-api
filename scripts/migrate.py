#!/usr/bin/env python3
"""Apply versioned SQL migrations without starting the web application."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import sys

import pymysql
from pymysql.constants import CLIENT
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import settings  # noqa: E402
MIGRATIONS = [
    "001_users.sql",
    "002_students.sql",
    "003_question_types.sql",
    "004_questions.sql",
    "010_exam_papers.sql",
    "014_add_exam_paper_category.sql",
    "011_paper_questions.sql",
    "012_practice_sessions.sql",
    "013_add_grading_fields.sql",
    "009_student_answers.sql",
    "015_add_student_class_no.sql",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--baseline-through",
        choices=MIGRATIONS,
        help="record existing migrations through this version, then apply later versions",
    )
    args = parser.parse_args()
    url = make_url(settings.DATABASE_URL)
    if url.drivername not in {"mysql", "mysql+pymysql"}:
        raise SystemExit("migrate.py supports mysql+pymysql DATABASE_URL only")

    connection = pymysql.connect(
        host=url.host or "127.0.0.1",
        port=url.port or 3306,
        user=url.username,
        password=url.password,
        database=url.database,
        charset="utf8mb4",
        autocommit=False,
        client_flag=CLIENT.MULTI_STATEMENTS,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """CREATE TABLE IF NOT EXISTS schema_migrations (
                    version VARCHAR(128) PRIMARY KEY,
                    checksum CHAR(64) NOT NULL,
                    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""
            )
        connection.commit()

        baseline_index = MIGRATIONS.index(args.baseline_through) if args.baseline_through else -1
        for migration_index, name in enumerate(MIGRATIONS):
            path = ROOT / "sql" / "schemas" / name
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode()).hexdigest()
            with connection.cursor() as cursor:
                cursor.execute("SELECT checksum FROM schema_migrations WHERE version=%s", (name,))
                row = cursor.fetchone()
                if row:
                    if row[0] != checksum:
                        raise RuntimeError(f"applied migration changed: {name}")
                    print(f"skip {name}")
                    continue
                baseline = migration_index <= baseline_index
                if not baseline:
                    cursor.execute(sql)
                    while cursor.nextset():
                        pass
                cursor.execute(
                    "INSERT INTO schema_migrations(version, checksum) VALUES (%s, %s)",
                    (name, checksum),
                )
            connection.commit()
            print(f"{'baseline' if baseline else 'applied'} {name}")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
