"""PR 7 — Integration tests for the whole-paper scoring lifecycle.

Spans the entire flow with a real FastAPI TestClient against an in-memory
SQLite. Each test seeds its own admin teacher, students, paper, and answer
records, and then drives the lifecycle through every endpoint. The point is
not unit granularity — it's that **once the contract is broken, several
end-to-end scenarios fall over at the same time**.

Scenarios:

  A) Happy path
       admin creates paper (PR 2 contract)
       student records 4 sub-answers (1 imitation / 6 listening / 4 answering /
         3 retelling)
       student completes exam (PR 1 contract 1/6/4/3 completeness check)
       teacher scores each record (PR 3 contract — grading_status 0 -> 1)
       teacher calls /complete (PR 4 contract — grading_status 1 -> 2)
       teacher calls /release (PR 4 contract — grading_status 2 -> 3)
       student calls /result and sees total_score / paper_total_score /
         overall_feedback (PR 4 + PR 6)
       teacher calls /withdraw (PR 4 contract — grading_status 3 -> 4)
       student calls /result and sees is_released=false

  B) Cannot complete until everything is scored
  C) Cannot release before completing
  D) Released session cannot be re-scored (PR 3 409 contract)
  E) Withdrawing without release fails (409)

  F) Practice-mode scoring remains untouched
       student records a practice answer, teacher scores it.
       Session's grading_status / graded_by must NOT change.
"""
import json
from typing import Tuple

import pytest
from fastapi.testclient import TestClient

from app.core.constants import (
    GRADING_STATUS_COMPLETED,
    GRADING_STATUS_IN_PROGRESS,
    GRADING_STATUS_RELEASED,
    GRADING_STATUS_WITHDRAWN,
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
from app.models.user import User


# ---------- shared seeding helpers -----------------------------------------

def _seed_admin(db_session, username: str = "teacher_jane") -> int:
    user = User(username=username, hashed_password="x", full_name=username, is_active=True)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user.id


def _seed_student(db_session, sid: str = "2026001", name: str = "小明") -> int:
    student = StudentUser(student_id=sid, password_hash="x", real_name=name)
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    return student.id


def _seed_paper(db_session) -> int:
    paper = ExamPaper(
        name="集成测试卷",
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


def _seed_four_questions(db_session, paper_id: int) -> Tuple[int, int, int, int]:
    q_ids: list[int] = []
    for qt in (1, 2, 3, 4):
        q = Question(
            question_type=qt, usage_type=2, difficulty=3,
            title=f"qtype-{qt}", content_json={}, is_active=True,
        )
        db_session.add(q)
        db_session.flush()
        db_session.add(PaperQuestion(
            paper_id=paper_id, question_id=q.id, question_type=qt,
            section=qt, order_num=1, max_score=[10, 15, 20, 25][qt - 1],
        ))
        q_ids.append(q.id)
    db_session.commit()
    return tuple(q_ids)


def _seed_session(db_session, paper_id: int, student_id: int, mode: int = 0,
                 status: int = 1) -> int:
    s = PracticeSession(
        user_id=student_id, mode=mode, exam_paper_id=paper_id
        if mode == 0 else None, status=status,
    )
    db_session.add(s)
    db_session.commit()
    db_session.refresh(s)
    return s.id


def _seed_record(db_session, session_id: int, user_id: int, qt: int,
                 question_id: int, audio_count: int = 1) -> int:
    r = AnswerRecord(
        session_id=session_id, user_id=user_id, question_id=question_id,
        question_type=qt,
        answer_detail=json.dumps(
            [{"audio_url": f"audio-{question_id}-{i}.mp3", "duration": 1}
             for i in range(audio_count)]),
    )
    db_session.add(r)
    db_session.commit()
    db_session.refresh(r)
    return r.id


def _put_score(client: TestClient, token: str, record_id: int,
               score: float, max_score: float) -> dict:
    response = client.put(
        f"/api/v1/student-answers/{record_id}/score",
        json={"score": score, "max_score": max_score},
        headers={"Authorization": f"Bearer {token}"},
    )
    return response.json()


def _admin_token(username: str = "teacher_jane") -> str:
    # Tokens are stateless JWTs; the dependency override ignores the token
    # contents, so any non-empty string works.
    return f"fake-jwt-for-{username}"


# ---------- the integration tests -----------------------------------------

def test_full_lifecycle_happy_path(db_session, client):
    # ----- seed ---------------------------------------------------------
    admin_id = _seed_admin(db_session)
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    q_imitation, q_listening, q_answering, q_retelling = _seed_four_questions(db_session, paper_id)

    # Student starts an exam session
    student_obj = db_session.query(StudentUser).get(student_id)
    app.dependency_overrides[miniprogram_endpoint.get_current_student] = lambda: student_obj
    app.dependency_overrides[get_current_user] = lambda: "teacher_jane"

    # /session starts the exam
    start_resp = client.post(
        f"/api/v1/miniprogram/exam/{paper_id}/session",
        headers={"Authorization": f"Bearer student_student_for_unit"},
    )
    assert start_resp.status_code == 200
    session_id = start_resp.json()["session_id"]

    # Student records four answer records (1/6/4/3 sub-answers)
    r_imitation = _seed_record(db_session, session_id, student_id, 1, q_imitation, 1)
    r_listening = _seed_record(db_session, session_id, student_id, 2, q_listening, 6)
    r_answering = _seed_record(db_session, session_id, student_id, 3, q_answering, 4)
    r_retelling = _seed_record(db_session, session_id, student_id, 4, q_retelling, 3)

    # Student calls /complete — must pass the 1/6/4/3 completeness check
    complete = client.post(
        f"/api/v1/miniprogram/exam/{paper_id}/complete?session_id={session_id}",
        headers={"Authorization": f"Bearer student_student_for_unit"},
    )
    assert complete.status_code == 200
    assert complete.json()["status"] == "completed"

    session = db_session.query(PracticeSession).get(session_id)
    assert session.status == 1  # student-side: submitted
    assert session.grading_status == 0  # teacher-side: not yet scored

    # ----- teacher scores each record ------------------------------------
    scores = [
        (r_imitation, 8, 10),
        (r_listening, 13, 15),
        (r_answering, 18, 20),
        (r_retelling, 23, 25),
    ]
    for rid, score, mx in scores:
        body = _put_score(client, _admin_token(), rid, score, mx)
        assert body["code"] == 200, body

    db_session.refresh(session)
    assert session.grading_status == GRADING_STATUS_IN_PROGRESS
    assert session.graded_by == admin_id
    # total_score carries the column default 0.00 until /complete fires;
    # the actual aggregate (62.0) is only stamped in /complete.
    assert float(session.total_score or 0) == 0.0

    # ----- /complete ------------------------------------------------------
    complete_body = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/complete",
        json={"overall_feedback": "整体流畅，注意模仿朗读的语调"},
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert complete_body["code"] == 200
    assert complete_body["data"]["grading_status"] == GRADING_STATUS_COMPLETED
    assert complete_body["data"]["total_score"] == 62.0  # 8+13+18+23

    db_session.refresh(session)
    assert session.graded_at is not None
    assert float(session.total_score) == 62.0
    assert session.overall_feedback == "整体流畅，注意模仿朗读的语调"

    # ----- /release ------------------------------------------------------
    release_body = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/release",
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert release_body["code"] == 200
    assert release_body["data"]["grading_status"] == GRADING_STATUS_RELEASED

    # ----- student sees the result --------------------------------------
    result = client.get(
        f"/api/v1/miniprogram/exam/{paper_id}/result",
        headers={"Authorization": f"Bearer student_student_for_unit"},
    ).json()
    assert result["is_released"] is True
    assert result["grading_status"] == GRADING_STATUS_RELEASED
    assert result["total_score"] == 62.0
    assert result["paper_total_score"] == 70
    assert result["overall_feedback"] == "整体流畅，注意模仿朗读的语调"

    # ----- /withdraw -----------------------------------------------------
    withdraw = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/withdraw",
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert withdraw["code"] == 200
    assert withdraw["data"]["grading_status"] == GRADING_STATUS_WITHDRAWN

    # student sees no more score
    result2 = client.get(
        f"/api/v1/miniprogram/exam/{paper_id}/result",
        headers={"Authorization": f"Bearer student_student_for_unit"},
    ).json()
    assert result2["is_released"] is False
    assert result2["total_score"] is None


def test_cannot_complete_until_every_record_is_scored(db_session, client):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    q1, _, _, _ = _seed_four_questions(db_session, paper_id)
    session_id = _seed_session(db_session, paper_id, student_id)

    # Only seed 1 record for q1; leave the rest missing.
    _seed_record(db_session, session_id, student_id, 1, q1, 1)
    # The other three questions never get an answer record. The
    # /miniprogram/exam/{id}/complete check would normally catch them,
    # but we are constructing the session as already status=1 to skip
    # that step and exercise the grading endpoint directly.

    body = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/complete",
        json={"overall_feedback": "too early"},
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert body["code"] != 200
    assert "评分未完成" in body["message"]


def test_cannot_release_before_complete(db_session, client):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    q1, _, _, _ = _seed_four_questions(db_session, paper_id)
    session_id = _seed_session(db_session, paper_id, student_id)
    _seed_record(db_session, session_id, student_id, 1, q1, 1)
    # Don't call /complete — go straight to /release.
    body = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/release",
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert body["code"] != 200
    assert body["code"] == 409


def test_released_session_blocks_re_score(db_session, client):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    q1, q2, q3, q4 = _seed_four_questions(db_session, paper_id)
    session_id = _seed_session(db_session, paper_id, student_id)

    # Seed and score all four, then complete + release.
    for qt, q in zip((1, 2, 3, 4), (q1, q2, q3, q4)):
        n = [1, 6, 4, 3][qt - 1]
        rid = _seed_record(db_session, session_id, student_id, qt, q, n)
        body = _put_score(client, _admin_token(), rid, [8, 13, 18, 23][qt - 1], [10, 15, 20, 25][qt - 1])
        assert body["code"] == 200

    complete = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/complete",
        json={"overall_feedback": "ok"},
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert complete["code"] == 200

    release = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/release",
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert release["code"] == 200

    # Now try to re-score — must be rejected with 409.
    rescore = _put_score(client, _admin_token(), _seed_record(
        db_session, session_id, student_id, 1, q1, 1,
    ), 9, 10)
    assert rescore["code"] == 409
    assert "已发布" in rescore["message"]


def test_cannot_withdraw_unreleased_session(db_session, client):
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    q1, _, _, _ = _seed_four_questions(db_session, paper_id)
    session_id = _seed_session(db_session, paper_id, student_id)
    _seed_record(db_session, session_id, student_id, 1, q1, 1)
    # We never released — withdraw should be 409.
    body = client.post(
        f"/api/v1/exam-grading/sessions/{session_id}/withdraw",
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert body["code"] != 200
    assert body["code"] == 409


def test_practice_mode_scoring_does_not_touch_grading_status(db_session, client):
    student_id = _seed_student(db_session)
    q1 = Question(question_type=1, usage_type=0, difficulty=3,
                  title="practice-q1", content_json={}, is_active=True)
    db_session.add(q1); db_session.commit(); db_session.refresh(q1)
    session_obj = PracticeSession(user_id=student_id, mode=1, exam_paper_id=None, status=1)
    db_session.add(session_obj); db_session.commit(); db_session.refresh(session_obj)
    rid = _seed_record(db_session, session_obj.id, student_id, 1, q1.id, 1)

    body = _put_score(client, _admin_token(), rid, 7, 10)
    assert body["code"] == 200

    db_session.refresh(session_obj)
    assert session_obj.grading_status == 0
    assert session_obj.graded_by is None


def test_paper_endpoint_rejects_old_section_config_with_score(db_session, client):
    """PR 2 contract: section_config.sectionN.score is forbidden."""
    created = client.post(
        "/api/v1/exam-papers/",
        json={
            "name": "应当被拒",
            "time_limit": 1200,
            "section_config": {
                "section1": {"count": 1, "score": 10},
            },
        },
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert created["code"] != 200
    assert "score" in created["message"]


def test_per_section_progress_in_listing_matches_submitted_records(db_session, client):
    """The list endpoint must aggregate progress across sub-answers."""
    paper_id = _seed_paper(db_session)
    student_id = _seed_student(db_session)
    q1, q2, _, _ = _seed_four_questions(db_session, paper_id)
    session_id = _seed_session(db_session, paper_id, student_id)

    r_imitation = _seed_record(db_session, session_id, student_id, 1, q1, 1)
    _seed_record(db_session, session_id, student_id, 2, q2, 6)
    # Score only the imitation record.
    _put_score(client, _admin_token(), r_imitation, 9, 10)

    listing = client.get(
        f"/api/v1/exam-grading/papers/{paper_id}/sessions",
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert listing["code"] == 200
    items = listing["data"]["items"]
    assert len(items) == 1
    item = items[0]
    assert item["grading_status"] == GRADING_STATUS_IN_PROGRESS
    progress_by_qt = {p["question_type"]: p for p in item["section_progress"]}
    assert progress_by_qt[1]["graded_required"] == 1
    assert progress_by_qt[1]["section_score"] == 9
    assert progress_by_qt[2]["graded_required"] == 0
    assert progress_by_qt[2]["section_score"] == 0


def test_session_detail_exposes_audio_urls_to_admin(db_session, client):
    paper_id = _seed_paper(db_session)
    student_id = _seed_student(db_session)
    q1, _, _, _ = _seed_four_questions(db_session, paper_id)
    session_id = _seed_session(db_session, paper_id, student_id)
    _seed_record(db_session, session_id, student_id, 1, q1, 3)

    detail = client.get(
        f"/api/v1/exam-grading/sessions/{session_id}",
        headers={"Authorization": f"Bearer {_admin_token()}"},
    ).json()
    assert detail["code"] == 200
    section = detail["data"]["sections"][0]
    question = section["questions"][0]
    assert len(question["audio_urls"]) == 3
    assert question["audio_urls"][0].endswith("-0.mp3")


def test_release_then_withdraw_then_release_again(db_session, client):
    """Withdraw resets grading_status to 4 (withdrawn); a re-release after
    re-scoring should be allowed."""
    student_id = _seed_student(db_session)
    paper_id = _seed_paper(db_session)
    q1, q2, q3, q4 = _seed_four_questions(db_session, paper_id)
    session_id = _seed_session(db_session, paper_id, student_id)

    for qt, q in zip((1, 2, 3, 4), (q1, q2, q3, q4)):
        n = [1, 6, 4, 3][qt - 1]
        rid = _seed_record(db_session, session_id, student_id, qt, q, n)
        _put_score(client, _admin_token(), rid, [8, 13, 18, 23][qt - 1], [10, 15, 20, 25][qt - 1])

    def complete():
        return client.post(
            f"/api/v1/exam-grading/sessions/{session_id}/complete",
            json={"overall_feedback": "ok"},
            headers={"Authorization": f"Bearer {_admin_token()}"},
        ).json()

    def release():
        return client.post(
            f"/api/v1/exam-grading/sessions/{session_id}/release",
            headers={"Authorization": f"Bearer {_admin_token()}"},
        ).json()

    def withdraw():
        return client.post(
            f"/api/v1/exam-grading/sessions/{session_id}/withdraw",
            headers={"Authorization": f"Bearer {_admin_token()}"},
        ).json()

    # First pass.
    assert complete()["code"] == 200
    assert release()["code"] == 200
    assert withdraw()["code"] == 200

    # Re-score to leave status 1 (since score is now allowed: status went
    # 3 -> 4 -> now re-scoring brings it back to 1).
    r1 = db_session.query(AnswerRecord).filter(
        AnswerRecord.session_id == session_id,
        AnswerRecord.question_type == 1,
    ).first()
    body = _put_score(client, _admin_token(), r1.id, 7, 10)
    assert body["code"] == 200
    session = db_session.query(PracticeSession).get(session_id)
    assert session.grading_status == GRADING_STATUS_IN_PROGRESS

    # Second pass: complete + release.
    assert complete()["code"] == 200
    assert release()["code"] == 200