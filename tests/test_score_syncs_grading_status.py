"""PR 3: PUT /student-answers/{id}/score extension.

Covers:
  * practice record: score_detail only; session fields untouched.
  * exam record, fresh session: grading_status 0 -> 1, graded_by written.
  * exam record, already released: ConflictException, score_detail untouched.
"""
import json

import pytest
from fastapi.testclient import TestClient

from app.core.constants import (
    GRADING_STATUS_IN_PROGRESS,
    GRADING_STATUS_RELEASED,
)
from app.core.security import get_current_user
from app.main import app
from app.models.answer_record import AnswerRecord
from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.practice_session import PracticeSession
from app.models.question import Question
from app.models.student import StudentUser
from app.models.user import User


def _seed_admin(db_session) -> int:
    user = User(
        username="teacher_a",
        hashed_password="x",
        full_name="Teacher A",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user.id


def _seed_practice_record(db_session, student_id: int) -> int:
    session = PracticeSession(
        user_id=student_id, mode=1, exam_paper_id=None, status=0
    )
    db_session.add(session)
    db_session.flush()
    question = Question(
        question_type=1,
        usage_type=0,
        difficulty=3,
        title="practice question",
        content_json={},
        is_active=True,
    )
    db_session.add(question)
    db_session.flush()
    record = AnswerRecord(
        session_id=session.id,
        user_id=student_id,
        question_id=question.id,
        question_type=1,
        answer_detail=json.dumps([{"audio_url": "a.mp3", "duration": 1}]),
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)
    db_session.refresh(session)
    return record.id


def _seed_exam_record(db_session, student_id: int) -> tuple:
    """Return (record_id, session_id, question_id, paper_id)."""
    paper = ExamPaper(
        name="exam fixtures",
        section_config={
            f"section{index}": {"count": 1} for index in range(1, 5)
        },
        time_limit=1200,
        total_score=70,
        is_active=True,
    )
    db_session.add(paper)
    db_session.flush()
    question = Question(
        question_type=1,
        usage_type=2,
        difficulty=3,
        title="exam question",
        content_json={},
        is_active=True,
    )
    db_session.add(question)
    db_session.flush()
    db_session.add(PaperQuestion(
        paper_id=paper.id,
        question_id=question.id,
        question_type=1,
        section=1,
        order_num=1,
        max_score=10,
    ))
    session = PracticeSession(
        user_id=student_id, mode=0, exam_paper_id=paper.id, status=1
    )
    db_session.add(session)
    db_session.flush()
    record = AnswerRecord(
        session_id=session.id,
        user_id=student_id,
        question_id=question.id,
        question_type=1,
        answer_detail=json.dumps([{"audio_url": "b.mp3", "duration": 1}]),
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)
    db_session.refresh(session)
    return record.id, session.id, question.id, paper.id


def _put_score(record_id: int, score: float = 8, max_score: float = 10,
               feedback: str | None = None) -> dict:
    client = TestClient(app)
    response = client.put(
        f"/api/v1/student-answers/{record_id}/score",
        json={"score": score, "max_score": max_score, "feedback": feedback},
    )
    return response.json()


def test_practice_record_score_does_not_touch_exam_fields(
    db_session, client
):
    student = StudentUser(student_id="s_p1", password_hash="x", real_name="P")
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)

    record_id = _seed_practice_record(db_session, student.id)
    session_id = (
        db_session.query(AnswerRecord)
        .filter(AnswerRecord.id == record_id)
        .one()
        .session_id
    )

    response = client.put(
        f"/api/v1/student-answers/{record_id}/score",
        json={"score": 8, "max_score": 10},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200

    session = db_session.query(PracticeSession).get(session_id)
    assert session.grading_status == 0
    assert session.graded_by is None


def test_exam_record_score_promotes_grading_status_and_writes_graded_by(
    db_session, client
):
    student = StudentUser(student_id="s_e1", password_hash="x", real_name="E")
    db_session.add(student)
    teacher_id = _seed_admin(db_session)
    db_session.refresh(student)

    record_id, session_id, _, _ = _seed_exam_record(db_session, student.id)
    assert db_session.query(PracticeSession).get(session_id).grading_status == 0

    app.dependency_overrides[get_current_user] = lambda: "teacher_a"
    try:
        response = client.put(
            f"/api/v1/student-answers/{record_id}/score",
            json={"score": 8, "max_score": 10, "feedback": "ok"},
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200

    session = db_session.query(PracticeSession).get(session_id)
    assert session.grading_status == GRADING_STATUS_IN_PROGRESS
    assert session.graded_by == teacher_id
    assert session.graded_at is None  # not yet completed


def test_exam_record_score_rejects_when_already_released(
    db_session, client
):
    student = StudentUser(student_id="s_e2", password_hash="x", real_name="E2")
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)

    record_id, session_id, _, _ = _seed_exam_record(db_session, student.id)
    # Manually mark the session as released, simulating a teacher who already
    # published the paper.
    session = db_session.query(PracticeSession).get(session_id)
    session.grading_status = GRADING_STATUS_RELEASED
    db_session.commit()

    response = client.put(
        f"/api/v1/student-answers/{record_id}/score",
        json={"score": 8, "max_score": 10},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 409
    assert "已发布" in body["message"]

    record = db_session.query(AnswerRecord).get(record_id)
    assert record.score_detail is None  # not written


def test_withdrawn_session_promotes_back_to_in_progress_on_rescore(
    db_session, client
):
    """A previously published and then withdrawn session (grading_status=4)
    should be promoted back to 评分中 (1) when the teacher starts
    re-scoring, so the workflow can complete → release again."""
    from app.core.constants import GRADING_STATUS_WITHDRAWN
    student = StudentUser(student_id="s_e3", password_hash="x", real_name="E3")
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)

    record_id, session_id, _, _ = _seed_exam_record(db_session, student.id)
    session = db_session.query(PracticeSession).get(session_id)
    session.grading_status = GRADING_STATUS_WITHDRAWN
    db_session.commit()

    response = client.put(
        f"/api/v1/student-answers/{record_id}/score",
        json={"score": 7, "max_score": 10},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200

    db_session.refresh(session)
    assert session.grading_status == 1  # back to 评分中