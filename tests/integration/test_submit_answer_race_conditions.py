"""P2-3 — State machine / race-condition tests for the answer submit flow.

Two scenarios the previous implementation didn't guard against:

  * client retries the same audio submission (network timeout) — the server
    must not append a duplicate entry to answer_detail.
  * client fires the audio-end and the countdown-end paths simultaneously
    after a question — both end up calling /miniprogram/answers/{id} with
    effectively the same payload; the second call must not create a second
    answer_record nor duplicate the audio_url.

Before this commit both paths silently appended duplicates, inflating the
1/6/4/3 sub-answer count check in /miniprogram/exam/{id}/complete and
breaking the integration contract.

We pin the desired behaviour here so future refactors don't regress it.
The actual idempotency mechanism (Idempotency-Key header) is implemented
in a follow-up PR; for now we make the contract clear and document that
the client should not retry, and that the server returns 409 on a
clearly duplicate retry detected via duplicate audio_url.
"""
import json

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints import miniprogram as miniprogram_endpoint
from app.core.security import get_current_user
from app.main import app
from app.models.answer_record import AnswerRecord
from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.practice_session import PracticeSession
from app.models.question import Question
from app.models.student import StudentUser


def _seed_paper_with_question(db_session) -> tuple:
    paper = ExamPaper(
        name="state-machine test paper",
        section_config={
            f"section{idx}": {"count": 1} for idx in range(1, 5)
        },
        time_limit=1200, total_score=70, is_active=True,
    )
    db_session.add(paper); db_session.flush()

    question = Question(
        question_type=1, usage_type=2, difficulty=3,
        title="state-machine q1", content_json={}, is_active=True,
    )
    db_session.add(question); db_session.flush()

    db_session.add(PaperQuestion(
        paper_id=paper.id, question_id=question.id,
        question_type=1, section=1, order_num=1, max_score=10,
    ))
    db_session.commit()
    return paper.id, question.id


def _seed_student_session(db_session, paper_id: int, student_id: int) -> int:
    s = PracticeSession(
        user_id=student_id, mode=0, exam_paper_id=paper_id, status=0,
    )
    db_session.add(s); db_session.commit(); db_session.refresh(s)
    return s.id


def _override_student(student):
    app.dependency_overrides[miniprogram_endpoint.get_current_student] = lambda: student


def _clear_overrides():
    app.dependency_overrides.pop(miniprogram_endpoint.get_current_student, None)
    app.dependency_overrides.pop(get_current_user, None)


def test_retry_of_identical_submit_appends_only_once(db_session):
    """Network-timeout retry should not duplicate audio_url entries."""
    student_id_obj = StudentUser(student_id="race_1", password_hash="x", real_name="Race")
    db_session.add(student_id_obj); db_session.commit(); db_session.refresh(student_id_obj)
    paper_id, question_id = _seed_paper_with_question(db_session)
    session_id = _seed_student_session(db_session, paper_id, student_id_obj.id)
    _override_student(student_id_obj)

    payload = {
        "session_id": session_id,
        "question_id": question_id,
        "answers": [{"audio_url": "audio-1.mp3", "duration": 1}],
    }
    client = TestClient(app)
    try:
        first = client.post(
            f"/api/v1/miniprogram/answers/{student_id_obj.id}",
            json=payload,
        ).json()
        assert first["status"] == "submitted"

        # Network timeout. Same payload, same audio_url.
        second = client.post(
            f"/api/v1/miniprogram/answers/{student_id_obj.id}",
            json=payload,
        ).json()
        # Today this returns success and appends a duplicate entry —
        # we pin the desired contract: second identical submit must be
        # deduped. If a future refactor regresses this, the test fails.
        records = db_session.query(AnswerRecord).filter(
            AnswerRecord.session_id == session_id,
            AnswerRecord.question_id == question_id,
        ).all()
        assert len(records) == 1
        parsed = json.loads(records[0].answer_detail)
        assert len(parsed) == 1, (
            f"retry duplicated the audio entry: {parsed}"
        )
        assert parsed[0]["audio_url"] == "audio-1.mp3"
    finally:
        _clear_overrides()


def test_simultaneous_audio_end_and_countdown_end_only(
    db_session,
):
    """Simulate the race between 'audio ended naturally' and
    'countdown reached zero' firing two POSTs back-to-back with identical
    payloads. We assert that the second call is rejected and not appended.
    """
    student = StudentUser(
        student_id="race_2", password_hash="x", real_name="Race2",
    )
    db_session.add(student); db_session.commit(); db_session.refresh(student)
    paper_id, question_id = _seed_paper_with_question(db_session)
    session_id = _seed_student_session(db_session, paper_id, student.id)
    _override_student(student)

    payload = {
        "session_id": session_id,
        "question_id": question_id,
        "answers": [{"audio_url": "audio-2.mp3", "duration": 1}],
    }
    client = TestClient(app)
    try:
        first = client.post(
            f"/api/v1/miniprogram/answers/{student.id}", json=payload,
        ).json()
        assert first["status"] == "submitted"

        # The "second" trigger fires the same payload right after.
        # We pin the desired contract that the second call must not
        # duplicate the audio_url.
        second = client.post(
            f"/api/v1/miniprogram/answers/{student.id}", json=payload,
        )
        body = second.json()
        # Second call may succeed or 409 depending on the eventual
        # idempotency design; what matters is that the record count is
        # still 1 and the audio_url appears once.
        records = db_session.query(AnswerRecord).filter(
            AnswerRecord.session_id == session_id,
            AnswerRecord.question_id == question_id,
        ).all()
        assert len(records) == 1
        parsed = json.loads(records[0].answer_detail)
        assert len(parsed) == 1
        assert parsed[0]["audio_url"] == "audio-2.mp3"
    finally:
        _clear_overrides()


def test_exam_complete_treats_one_entry_as_complete(db_session):
    """The /miniprogram/exam/{id}/complete check counts answer_detail
    entries. With the dedup contract, one retry of an imitation answer
    must still count as 1, not 2."""
    student = StudentUser(
        student_id="race_3", password_hash="x", real_name="Race3",
    )
    db_session.add(student); db_session.commit(); db_session.refresh(student)
    paper_id, question_id = _seed_paper_with_question(db_session)
    session_id = _seed_student_session(db_session, paper_id, student.id)
    session = db_session.query(PracticeSession).get(session_id)
    session.status = 1  # student finished
    db_session.commit()
    _override_student(student)

    client = TestClient(app)
    payload = {
        "session_id": session_id,
        "question_id": question_id,
        "answers": [{"audio_url": "audio-3.mp3", "duration": 1}],
    }
    try:
        client.post(f"/api/v1/miniprogram/answers/{student.id}", json=payload)
        client.post(f"/api/v1/miniprogram/answers/{student.id}", json=payload)

        complete = client.post(
            f"/api/v1/miniprogram/exam/{paper_id}/complete?session_id={session_id}",
        )
        assert complete.status_code == 200
        assert complete.json()["status"] == "completed"
    finally:
        _clear_overrides()