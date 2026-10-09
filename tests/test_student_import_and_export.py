"""#13 + #14: student CSV bulk import and score export."""
import io
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.answer_record import AnswerRecord
from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.practice_session import PracticeSession
from app.models.question import Question
from app.models.student import StudentUser


# ---------- #13 student import / export ------------------------------------

def _csv_bytes(*rows: list) -> bytes:
    header = ["学号", "姓名", "年级", "班级"]
    lines = [",".join(header)]
    lines += [",".join(str(c) for c in row) for row in rows]
    return ("\n".join(lines)).encode("utf-8")


def test_import_students_csv_creates_rows(db_session, client):
    payload = _csv_bytes(
        ["2024001", "张三", "初一", "1班"],
        ["2024002", "李四", "初二", "2班"],
    )
    response = client.post(
        "/api/v1/students/batch-import",
        files={"file": ("students.csv", payload, "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    assert body["data"]["success_count"] == 2
    assert body["data"]["failed_count"] == 0

    students = db_session.query(StudentUser).all()
    by_no = {s.student_id: s for s in students}
    assert by_no["2024001"].real_name == "张三"
    assert by_no["2024001"].grade == 7
    assert by_no["2024001"].class_no == "1班"
    assert by_no["2024002"].grade == 8
    assert by_no["2024002"].class_no == "2班"


def test_student_list_filters_and_searches_by_class(db_session, client):
    db_session.add_all([
        StudentUser(student_id="class-1", password_hash="x", real_name="甲", grade=7, class_no="1班"),
        StudentUser(student_id="class-2", password_hash="x", real_name="乙", grade=7, class_no="2班"),
    ])
    db_session.commit()

    filtered = client.get("/api/v1/students", params={"class_name": "2班"}).json()["data"]
    assert filtered["total"] == 1
    assert filtered["items"][0]["student_id"] == "class-2"

    searched = client.get("/api/v1/students", params={"search": "1班"}).json()["data"]
    assert searched["total"] == 1
    assert searched["items"][0]["class"] == "1班"


def test_import_students_csv_reports_bad_rows_without_aborting(
    db_session, client
):
    payload = _csv_bytes(
        ["2024010", "好行", "初一", "1班"],
        ["", "缺学号", "初一", "1班"],
        ["2024011", "", "初一", "1班"],
        ["2024012", "坏年级", "高一", "1班"],
        ["2024010", "文件内重复", "初一", "1班"],
    )
    response = client.post(
        "/api/v1/students/batch-import",
        files={"file": ("students.csv", payload, "text/csv")},
    )
    body = response.json()
    assert body["data"]["success_count"] == 1
    assert body["data"]["failed_count"] == 4
    reasons = " ".join(item["reason"] for item in body["data"]["failed_items"])
    assert "缺少学号" in reasons
    assert "缺少姓名" in reasons
    assert "年级无法识别" in reasons
    assert "文件内学号重复" in reasons
    # The good row still landed.
    assert db_session.query(StudentUser).filter(
        StudentUser.student_id == "2024010"
    ).one().real_name == "好行"


def test_import_students_csv_rejects_duplicate_of_existing(db_session, client):
    existing = StudentUser(student_id="9999001", password_hash="x", real_name="老生")
    db_session.add(existing)
    db_session.commit()

    payload = _csv_bytes(["9999001", "重复", "初一", "1班"])
    body = client.post(
        "/api/v1/students/batch-import",
        files={"file": ("s.csv", payload, "text/csv")},
    ).json()
    assert body["data"]["success_count"] == 0
    assert body["data"]["failed_count"] == 1
    assert "已存在" in body["data"]["failed_items"][0]["reason"]


def test_import_students_csv_rejects_missing_header(db_session, client):
    payload = "foo,bar\n1,2\n".encode("utf-8")
    body = client.post(
        "/api/v1/students/batch-import",
        files={"file": ("s.csv", payload, "text/csv")},
    ).json()
    assert body["code"] != 200
    assert "学号" in body["message"]


def test_import_students_csv_handles_bom(db_session, client):
    payload = ("\ufeff" + "学号,姓名,年级,班级\n2024099,带BOM,初三,3班\n").encode("utf-8")
    body = client.post(
        "/api/v1/students/batch-import",
        files={"file": ("s.csv", payload, "text/csv")},
    ).json()
    assert body["data"]["success_count"] == 1


def test_export_students_csv_returns_downloadable_file(db_session, client):
    db_session.add_all([
        StudentUser(student_id="8001", password_hash="x", real_name="甲", grade=7, class_no="1班"),
        StudentUser(student_id="8002", password_hash="x", real_name="乙", grade=8),
    ])
    db_session.commit()

    response = client.get("/api/v1/students/export")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment" in response.headers["content-disposition"]
    text = response.content.decode("utf-8-sig")
    assert "学号" in text
    assert "8001" in text
    assert "初一" in text
    assert "1班" in text


# ---------- #14 paper score export ----------------------------------------

def _seed_graded_paper(db_session) -> tuple:
    """A paper with one fully scored session (62/70) and one unscored."""
    paper = ExamPaper(
        name="导出测试卷",
        category="unit_test",
        section_config={f"section{i}": {"count": 1} for i in range(1, 5)},
        time_limit=1200,
        total_score=70,
        is_active=True,
    )
    db_session.add(paper)
    db_session.flush()

    questions = []
    for qt in range(1, 5):
        q = Question(
            question_type=qt, usage_type=2, difficulty=3,
            title=f"q{qt}", content_json={}, is_active=True,
        )
        db_session.add(q)
        db_session.flush()
        db_session.add(PaperQuestion(
            paper_id=paper.id, question_id=q.id, question_type=qt,
            section=qt, order_num=1, max_score=[10, 15, 20, 25][qt - 1],
        ))
        questions.append(q)

    graded_student = StudentUser(
        student_id="7001", password_hash="x", real_name="已评", grade=7,
    )
    pending_student = StudentUser(
        student_id="7002", password_hash="x", real_name="未评", grade=8,
    )
    db_session.add_all([graded_student, pending_student])
    db_session.flush()

    scores = [8, 13, 18, 23]
    for student, do_score in ((graded_student, True), (pending_student, False)):
        session = PracticeSession(
            user_id=student.id, mode=0, exam_paper_id=paper.id, status=1,
        )
        db_session.add(session)
        db_session.flush()
        for qt, q in zip((1, 2, 3, 4), questions):
            n = [1, 6, 4, 3][qt - 1]
            record = AnswerRecord(
                session_id=session.id, user_id=student.id, question_id=q.id,
                question_type=qt,
                answer_detail=json.dumps([
                    {"audio_url": f"a-{q.id}-{i}.mp3", "duration": 1}
                    for i in range(n)
                ]),
                score_detail=json.dumps({
                    "score": scores[qt - 1], "max_score": [10, 15, 20, 25][qt - 1],
                    "feedback": None, "method": "manual",
                }) if do_score else None,
            )
            db_session.add(record)
        session.grading_status = 2 if do_score else 1
        session.total_score = 62.0 if do_score else 0
        session.overall_feedback = "整体不错" if do_score else None
    db_session.commit()
    return paper.id


def test_export_paper_scores_csv_includes_scored_and_unscored_rows(
    db_session, client
):
    paper_id = _seed_graded_paper(db_session)

    response = client.get(f"/api/v1/exam-grading/papers/{paper_id}/export")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]

    text = response.content.decode("utf-8-sig")
    lines = [line for line in text.splitlines() if line.strip()]
    assert "学号" in lines[0]
    assert "总分" in lines[0]

    # Two data rows: one scored, one not.
    assert len(lines) == 3

    graded_row = next(line for line in lines if "7001" in line)
    pending_row = next(line for line in lines if "7002" in line)
    assert "62.0" in graded_row or "62" in graded_row
    assert "整体不错" in graded_row
    assert "评分完成" in graded_row

    # Unscored row: score cells blank, not zero.
    assert "评分中" in pending_row
    assert ",0," not in pending_row
    # total_score must be blank too, not a misleading 0.0
    assert "0.0" not in pending_row


def test_export_paper_scores_csv_404_for_unknown_paper(db_session, client):
    body = client.get("/api/v1/exam-grading/papers/999999/export").json()
    assert body["code"] == 404
