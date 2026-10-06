from app.models.answer_record import AnswerRecord
from app.models.exam_paper import ExamPaper
from app.models.practice_session import PracticeSession
from app.models.question import Question
from app.models.student import StudentUser
from app.repositories.answer_record_repository import AnswerRecordRepository


def test_answer_record_mode_filter_separates_practice_and_exam(db_session):
    student = StudentUser(student_id="2026999", password_hash="test", real_name="模式测试")
    question = Question(
        question_type=1,
        usage_type=0,
        difficulty=3,
        title="模式筛选题",
        content_json={},
        is_active=True,
    )
    paper = ExamPaper(
        name="模式筛选试卷",
        section_config={},
        time_limit=1200,
        total_score=100,
        is_active=True,
    )
    db_session.add_all([student, question, paper])
    db_session.flush()

    practice_session = PracticeSession(user_id=student.id, mode=1, status=1)
    exam_session = PracticeSession(
        user_id=student.id,
        mode=0,
        exam_paper_id=paper.id,
        status=1,
    )
    db_session.add_all([practice_session, exam_session])
    db_session.flush()
    db_session.add_all([
        AnswerRecord(
            session_id=practice_session.id,
            user_id=student.id,
            question_id=question.id,
            question_type=1,
            answer_detail="[]",
        ),
        AnswerRecord(
            session_id=exam_session.id,
            user_id=student.id,
            question_id=question.id,
            question_type=1,
            answer_detail="[]",
        ),
    ])
    db_session.commit()

    repository = AnswerRecordRepository(db_session)
    practice_items, practice_total = repository.search(mode="practice")
    exam_items, exam_total = repository.search(mode="exam")

    assert practice_total == 1
    assert practice_items[0]["mode"] == "practice"
    assert practice_items[0]["exam_paper_title"] is None
    assert exam_total == 1
    assert exam_items[0]["mode"] == "exam"
    assert exam_items[0]["exam_paper_title"] == "模式筛选试卷"
