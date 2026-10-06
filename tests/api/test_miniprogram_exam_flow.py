import json

from app.models.answer_record import AnswerRecord
from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.question import Question
from app.models.student import StudentUser


def _seed_exam(db_session):
    student = StudentUser(student_id="2026001", password_hash="test", real_name="测试学生")
    paper = ExamPaper(
        name="固定四类模拟卷",
        section_config={
            f"section{index}": {"count": 1}
            for index in range(1, 5)
        },
        time_limit=1200,
        total_score=70,
        is_active=True,
    )
    db_session.add_all([student, paper])
    db_session.flush()

    scores = {1: 10, 2: 15, 3: 20, 4: 25}
    questions = []
    for question_type in range(1, 5):
        question = Question(
            question_type=question_type,
            usage_type=2,
            difficulty=3,
            title=f"考试题型 {question_type}",
            content_json={},
            is_active=True,
        )
        db_session.add(question)
        db_session.flush()
        questions.append(question)
        db_session.add(PaperQuestion(
            paper_id=paper.id,
            question_id=question.id,
            question_type=question_type,
            section=question_type,
            order_num=1,
            max_score=scores[question_type],
        ))
    db_session.commit()
    return student, paper, questions


def test_student_can_start_and_resume_fixed_exam(client, db_session):
    student, paper, questions = _seed_exam(db_session)
    headers = {"Authorization": f"Bearer student_{student.id}"}

    detail = client.get(f"/api/v1/miniprogram/exam/detail/{paper.id}", headers=headers)
    assert detail.status_code == 200
    assert [item["question_type"] for item in detail.json()["questions"]] == [1, 2, 3, 4]

    first = client.post(f"/api/v1/miniprogram/exam/{paper.id}/session", headers=headers)
    second = client.post(f"/api/v1/miniprogram/exam/{paper.id}/session", headers=headers)
    assert first.status_code == 200
    assert second.json()["session_id"] == first.json()["session_id"]
    assert second.json()["answer_counts"] == {}


def test_exam_completion_requires_every_sub_answer(client, db_session):
    student, paper, questions = _seed_exam(db_session)
    headers = {"Authorization": f"Bearer student_{student.id}"}
    session_id = client.post(
        f"/api/v1/miniprogram/exam/{paper.id}/session", headers=headers
    ).json()["session_id"]

    incomplete = client.post(
        f"/api/v1/miniprogram/exam/{paper.id}/complete?session_id={session_id}",
        headers=headers,
    )
    assert incomplete.status_code == 400

    counts = {1: 1, 2: 6, 3: 4, 4: 3}
    for question in questions:
        db_session.add(AnswerRecord(
            session_id=session_id,
            user_id=student.id,
            question_id=question.id,
            question_type=question.question_type,
            answer_detail=json.dumps([
                {"audio_url": f"audio-{question.id}-{index}.mp3", "duration": 1}
                for index in range(counts[question.question_type])
            ]),
        ))
    db_session.commit()

    completed = client.post(
        f"/api/v1/miniprogram/exam/{paper.id}/complete?session_id={session_id}",
        headers=headers,
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
