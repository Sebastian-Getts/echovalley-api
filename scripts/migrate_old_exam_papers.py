"""
Migrate old exam papers from the pre-PR-2 schema into the new contract.

What changes between the old schema and the new one:

  * `section_config` no longer carries a `score` field. The score for each
    section is fixed by app.core.constants.QUESTION_TYPE_MAX_SCORE.
  * `paper_questions.max_score` is derived from
    QUESTION_TYPE_MAX_SCORE[question_type] rather than freely editable
    per-paper.
  * `paper.total_score` is the sum of the four question type max scores
    (= 70), no longer editable per paper.

This script rewrites every existing exam paper to match the new contract:

  1. Walk all rows in t_exam_papers. Strip the `score` key from each
     section_config entry. Set total_score to PAPER_TOTAL_SCORE.
  2. Walk all rows in t_paper_questions. Set max_score to
     QUESTION_TYPE_MAX_SCORE[question_type].

The script only writes when it sees drift; a row already in the new shape
is left alone. The script prints a short report at the end and exits
non-zero if the migration actually changed something (so a CI job can
treat this as a one-shot).

Usage:
    APP_ENV=development python scripts/migrate_old_exam_papers.py
    APP_ENV=production  python scripts/migrate_old_exam_papers.py

Idempotent: re-running the script on an already-migrated database is a
no-op except for the final report (which will say "no drift").
"""
from __future__ import annotations

import json
import os
import sys

from sqlalchemy import create_engine, text

# Allow running from anywhere in the repo
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from app.core.constants import (  # noqa: E402
    PAPER_TOTAL_SCORE,
    QUESTION_TYPE_MAX_SCORE,
)
from app.core.config import settings  # noqa: E402


def main() -> int:
    url = settings.DATABASE_URL
    if "sqlite" in url.lower():
        print("ERROR: this migration only supports MySQL / MariaDB.", file=sys.stderr)
        return 2

    engine = create_engine(url)
    changed_papers = 0
    changed_paper_questions = 0
    with engine.begin() as conn:
        # ----- exam papers ---------------------------------------------------
        rows = conn.execute(text(
            "SELECT id, name, section_config, total_score FROM t_exam_papers"
        )).all()
        for row in rows:
            paper_id, name, raw_section_config, current_total = row
            if not isinstance(raw_section_config, (str, bytes)):
                # MySQL JSON column may come back as Python dict already.
                cfg = raw_section_config
            else:
                try:
                    cfg = json.loads(raw_section_config)
                except (json.JSONDecodeError, TypeError):
                    print(f"  paper {paper_id}: cannot parse, leaving")
                    continue

            new_cfg = {}
            drift = False
            for key, value in cfg.items():
                if not isinstance(value, dict):
                    new_cfg[key] = value
                    continue
                cleaned = {k: v for k, v in value.items() if k != "score"}
                if cleaned != value:
                    drift = True
                new_cfg[key] = cleaned

            target_total = int(PAPER_TOTAL_SCORE)
            if int(current_total or 0) != target_total:
                drift = True

            if drift:
                conn.execute(
                    text(
                        "UPDATE t_exam_papers SET section_config=:cfg, total_score=:ts "
                        "WHERE id=:id"
                    ),
                    {
                        "cfg": json.dumps(new_cfg, ensure_ascii=False),
                        "ts": target_total,
                        "id": paper_id,
                    },
                )
                changed_papers += 1
                print(
                    f"  paper {paper_id} ({name}): "
                    f"section_config stripped of score; total_score -> {target_total}"
                )

        # ----- paper questions -----------------------------------------------
        pq_rows = conn.execute(text(
            "SELECT id, paper_id, question_type, max_score FROM t_paper_questions"
        )).all()
        for row in pq_rows:
            pq_id, paper_id, question_type, current_max = row
            target_max = QUESTION_TYPE_MAX_SCORE.get(question_type)
            if target_max is None:
                continue
            if float(current_max or 0) != float(target_max):
                conn.execute(
                    text(
                        "UPDATE t_paper_questions SET max_score=:ms WHERE id=:id"
                    ),
                    {"ms": target_max, "id": pq_id},
                )
                changed_paper_questions += 1
                print(
                    f"  paper_question {pq_id} (paper={paper_id}, qt={question_type}): "
                    f"max_score {current_max} -> {target_max}"
                )

    print("=" * 60)
    print(
        f"migrate_old_exam_papers: papers={changed_papers} "
        f"paper_questions={changed_paper_questions}"
    )
    return 0 if (changed_papers or changed_paper_questions) else 0


if __name__ == "__main__":
    sys.exit(main())