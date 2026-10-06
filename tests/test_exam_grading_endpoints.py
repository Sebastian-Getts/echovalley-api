"""PR 4: /api/v1/exam-grading endpoints + /api/v1/miniprogram/exam/{id}/result."""
import json

import pytest
from fastapi.testclient import TestClient

from app.core.constants import (
    GRADING_STATUS_COMPLETED,
    GRADING_STATUS_IN_PROGRESS,
    GRADING_STATUS_RELEASED,
)
from app.core.security import get_current_user
from app.api.v1.endpoints import miniprogram as miniprogram_endpoint
from app.main import app
from app.models.answer_record import AnswerRecord
from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.practice_session import PracticeSession
from app.models.question import Question
from app.models.student import StudentUser


def _seed_student(db_session, sid: str = "s_test", name: str = "Tester") -> int:
    student = StudentUser(student_id=sid, password_hash="x", real_name=name)
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    return student.id


def _seed_paper(db_session) -> int:
    paper = ExamPaper(
        name="PR4-端到端卷",
        section_config={
            f"section{index}": {"count": 1} for index in range(1, 5)
        },
        time_limit=1200,
        total_score=70,
        is_active=True,
    )
    db_session.add(paper)
    db_session.commit()
    db_session.refresh(paper)
    return paper.id


def _seed_question(db_session, qt: int, title: str) -> int:
    q = Question(
        question_type=qt,
        usage_type=2,
        difficulty=3,
        title=title,
        content_json={},
        is_active=True,
    )
    db_session.add(q)
    db_session.commit()
    db_session.refresh(q)
    return q.id


def _seed_exam_session(db_session, paper_id: int, student_id: int,
                       submitted: bool = True) -> int:
    s = PracticeSession(
        user_id=student_id,
        mode=0,
        exam_paper_id=paper_id,
        status=1 if submitted else 0,
    )
    db_session.add(s)
    db_session.commit()
    db_session.refresh(s)
    return s.id


def _seed_record(db_session, session_id: int, user_id: int, qt: int,
                 question_id: int, audio_count: int = 1) -> int:
    r = AnswerRecord(
        session_id=session_id,
        user_id=user_id,
        question_id=question_id,
        question_type=qt,
        answer_detail=json.dumps([
            {"audio_url": f"audio-{i}.mp3", "duration": 1}
            for i in range(audio_count)
        ]),
    )
    db_session.add(r)
    db_session.commit()
    db_session.refresh(r)
    return r.id


def _put_score(record_id: int, score: float, max_score: float = 10.0) -> None:
    client = TestClient(app)
    client.put(
        f"/api/v1/student-answers/{record_id}/score",
        json={"score": score, "max_score": max_score},
    )


def test_list_paper_sessions_shows_section_progress(db_session):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    session_id = _seed_exam_session(db_session, paper_id, student_id)
    q1 = _seed_question(db_session, 1, "q1")
    q2 = _seed_question(db_session, 2, "q2")
    db_session.add(PaperQuestion(paper_id=paper_id, question_id=q1,
                                  question_type=1, section=1, order_num=1, max_score=10))
    db_session.add(PaperQuestion(paper_id=paper_id, question_id=q2,
                                  question_type=2, section=2, order_num=1, max_score=15))
    db_session.commit()
    rid1 = _seed_record(db_session, session_id, student_id, 1, q1)
    rid2 = _seed_record(db_session, session_id, student_id, 2, q2, audio_count=6)
    _put_score(rid1, 8)

    client = TestClient(app)
    response = client.get(f"/api/v1/exam-grading/papers/{paper_id}/sessions")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    data = body["data"]
    assert data["total"] == 1
    item = data["items"][0]
    assert item["session_id"] == session_id
    assert item["grading_status"] == GRADING_STATUS_IN_PROGRESS
    progress_by_type = {p["question_type"]: p for p in item["section_progress"]}
    assert progress_by_type[1]["graded_required"] == 1
    assert progress_by_type[1]["section_score"] == 8
    assert progress_by_type[2]["graded_required"] == 0
    assert data["paper"]["total_score"] == 70


def test_complete_requires_every_record_scored(db_session):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    session_id = _seed_exam_session(db_session, paper_id, student_id)
    q1 = _seed_question(db_session, 1, "q1")
    db_session.add(PaperQuestion(paper_id=paper_id, question_id=q1,
                                  question_type=1, section=1, order_num=1, max_score=10))
    db_session.commit()
    rid1 = _seed_record(db_session, session_id, student_id, 1, q1)
    # Don't score it.
    response = TestClient(app).post(
        f"/api/v1/exam-grading/sessions/{session_id}/complete",
        json={"overall_feedback": "好"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] != 200
    assert "评分未完成" in body["message"]


def test_complete_release_withdraw_flow(db_session):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    session_id = _seed_exam_session(db_session, paper_id, student_id)
    q1 = _seed_question(db_session, 1, "q1")
    db_session.add(PaperQuestion(paper_id=paper_id, question_id=q1,
                                  question_type=1, section=1, order_num=1, max_score=10))
    db_session.commit()
    rid1 = _seed_record(db_session, session_id, student_id, 1, q1)
    _put_score(rid1, 8)

    client = TestClient(app)
    r1 = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/complete",
        json={"overall_feedback": "整体流畅"},
    )
    assert r1.json()["code"] == 200
    assert r1.json()["data"]["grading_status"] == GRADING_STATUS_COMPLETED
    assert r1.json()["data"]["total_score"] == 8.0

    # Release
    r2 = client.post(f"/api/v1/exam-grading/sessions/{session_id}/release")
    assert r2.json()["code"] == 200
    assert r2.json()["data"]["grading_status"] == GRADING_STATUS_RELEASED

    # Re-release should be 409
    r3 = client.post(f"/api/v1/exam-grading/sessions/{session_id}/release")
    assert r3.json()["code"] != 200

    # Withdraw
    r4 = client.post(f"/api/v1/exam-grading/sessions/{session_id}/withdraw")
    assert r4.json()["code"] == 200

    # Withdraw again should be 409
    r5 = client.post(f"/api/v1/exam-grading/sessions/{session_id}/withdraw")
    assert r5.json()["code"] != 200


def test_student_result_endpoint_hides_score_until_released(db_session):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    session_id = _seed_exam_session(db_session, paper_id, student_id)
    q1 = _seed_question(db_session, 1, "q1")
    db_session.add(PaperQuestion(paper_id=paper_id, question_id=q1,
                                  question_type=1, section=1, order_num=1, max_score=10))
    db_session.commit()
    rid1 = _seed_record(db_session, session_id, student_id, 1, q1)
    _put_score(rid1, 8)

    student = db_session.query(StudentUser).get(student_id)
    app.dependency_overrides[miniprogram_endpoint.get_current_student] = lambda: student

    client = TestClient(app)
    try:
        response = client.get(f"/api/v1/miniprogram/exam/{paper_id}/result")
        assert response.status_code == 200
        body = response.json()
        assert body["is_released"] is False
        assert body["total_score"] is None

        # Complete + release
        client.post(
            f"/api/v1/exam-grading/sessions/{session_id}/complete",
            json={"overall_feedback": "ok"},
        )
        client.post(f"/api/v1/exam-grading/sessions/{session_id}/release")

        response = client.get(f"/api/v1/miniprogram/exam/{paper_id}/result")
        body = response.json()
        assert body["is_released"] is True
        assert body["total_score"] == 8.0
        assert body["paper_total_score"] == 70
    finally:
        app.dependency_overrides.pop(miniprogram_endpoint.get_current_student, None)