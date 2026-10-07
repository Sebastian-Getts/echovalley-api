"""
Exam grading service — whole-paper scoring state machine.

Drives a single practice_session through the grading_status transitions:

    0 (未评分) ─ score first record ─▶ 1 (评分中) ─ complete ─▶ 2 (评分完成) ─ release ─▶ 3 (已发布) ─ withdraw ─▶ 4 (已撤回)
                                                                                                                │
                                                                                                                └────▶ (release again)

Promotion from 0 → 1 happens automatically inside
``AnswerRecordService.score_answer_record`` (see PR 3).  This service owns
the remaining transitions (1 → 2, 2 → 3, 3 → 4) plus the read views that
power the new admin ``ExamGrading`` page.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.constants import (
    GRADING_STATUS_COMPLETED,
    GRADING_STATUS_IN_PROGRESS,
    GRADING_STATUS_PENDING,
    GRADING_STATUS_RELEASED,
    GRADING_STATUS_WITHDRAWN,
    PAPER_TOTAL_SCORE,
    QUESTION_TYPE_MAX_SCORE,
    REQUIRED_SUBQUESTION_COUNT,
    QUESTION_TYPE_NAMES,
)
from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.models.answer_record import AnswerRecord
from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.practice_session import PracticeSession
from app.models.question import Question
from app.models.student import StudentUser


class ExamGradingService:
    def __init__(self, db: Session):
        self.db = db

    # ---------- read views -------------------------------------------------

    def list_paper_sessions(
        self,
        paper_id: int,
        skip: int = 0,
        limit: int = 50,
        grading_status: Optional[int] = None,
        class_name: Optional[str] = None,
        keyword: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List the practice_sessions that belong to a single exam paper.

        Only sessions with status == 1 (student has finished) are eligible
        for scoring.
        """
        paper = self.db.get(ExamPaper, paper_id)
        if not paper:
            raise NotFoundException("试卷不存在")

        query = (
            self.db.query(PracticeSession, StudentUser)
            .join(StudentUser, PracticeSession.user_id == StudentUser.id)
            .filter(
                PracticeSession.mode == 0,
                PracticeSession.exam_paper_id == paper_id,
                PracticeSession.status == 1,
            )
        )
        if grading_status is not None:
            query = query.filter(PracticeSession.grading_status == grading_status)
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                (StudentUser.real_name.like(like))
                | (StudentUser.student_id.like(like))
            )
        if class_name:
            # class_name format: "初一(7班)" — strip the trailing "(N班)" suffix.
            # We store grade as a small int on the student row.
            grade_map = {"初一": 7, "初二": 8, "初三": 9}
            for label, num in grade_map.items():
                if class_name.startswith(label):
                    query = query.filter(StudentUser.grade == num)
                    break

        total = query.count()
        rows = (
            query.order_by(PracticeSession.submitted_at_or_created.desc())
            .offset(skip)
            .limit(limit)
            .all()
            if False
            else query.order_by(PracticeSession.id.desc()).offset(skip).limit(limit).all()
        )

        items = []
        for session, student in rows:
            items.append({
                "session_id": session.id,
                "student_id": student.id,
                "student_name": student.real_name or "",
                "student_no": student.student_id,
                "student_class": self._format_class(student.grade),
                "submitted_at": (session.updated_at or session.created_at).isoformat() if (session.updated_at or session.created_at) else None,
                "grading_status": session.grading_status or GRADING_STATUS_PENDING,
                "section_progress": self._section_progress(session.id),
                "total_score": float(session.total_score) if session.total_score is not None else None,
                "graded_at": session.graded_at.isoformat() if session.graded_at else None,
            })

        return {
            "paper": {
                "id": paper.id,
                "name": paper.name,
                "total_score": int(PAPER_TOTAL_SCORE),
                "section_config": {
                    f"section{index}": {
                        "count": REQUIRED_SUBQUESTION_COUNT[index],
                        "score": QUESTION_TYPE_MAX_SCORE[index],
                        "name": QUESTION_TYPE_NAMES[index],
                    }
                    for index in range(1, 5)
                },
            },
            "items": items,
            "total": total,
        }

    def get_session_detail(self, session_id: int) -> Dict[str, Any]:
        session = self.db.get(PracticeSession, session_id)
        if not session or session.mode != 0 or not session.exam_paper_id:
            raise NotFoundException("考试会话不存在")
        paper = self.db.get(ExamPaper, session.exam_paper_id)
        student = self.db.get(StudentUser, session.user_id)

        records = (
            self.db.query(AnswerRecord)
            .filter(AnswerRecord.session_id == session_id)
            .all()
        )
        questions_by_id = {
            q.id: q
            for q in self.db.query(Question).filter(
                Question.id.in_([r.question_id for r in records])
            ).all()
        }
        pq_rows = (
            self.db.query(PaperQuestion)
            .filter(PaperQuestion.paper_id == paper.id)
            .all()
        )
        pq_by_question_id = {pq.question_id: pq for pq in pq_rows}

        sections: Dict[int, Dict[str, Any]] = {}
        for record in records:
            qt = record.question_type
            if qt not in sections:
                sections[qt] = {
                    "section": qt,
                    "section_name": QUESTION_TYPE_NAMES.get(qt, ""),
                    "question_type": qt,
                    "max_score": QUESTION_TYPE_MAX_SCORE.get(qt, 0.0),
                    "questions": [],
                    "section_score": 0.0,
                }
            audio_urls: List[str] = []
            submitted_count = 0
            if record.answer_detail:
                try:
                    import json
                    parsed = json.loads(record.answer_detail)
                    if isinstance(parsed, list):
                        submitted_count = len(parsed)
                        for item in parsed:
                            if isinstance(item, dict) and item.get("audio_url"):
                                audio_urls.append(item["audio_url"])
                    elif isinstance(parsed, dict) and parsed.get("audio_url"):
                        audio_urls.append(parsed["audio_url"])
                        submitted_count = 1
                except (json.JSONDecodeError, TypeError):
                    pass

            current_score = None
            current_feedback = None
            if record.score_detail:
                try:
                    import json
                    parsed = json.loads(record.score_detail)
                    current_score = parsed.get("score")
                    current_feedback = parsed.get("feedback")
                except (json.JSONDecodeError, TypeError):
                    pass

            q = questions_by_id.get(record.question_id)
            pq = pq_by_question_id.get(record.question_id)

            sections[qt]["questions"].append({
                "answer_record_id": record.id,
                "question_id": record.question_id,
                "question_title": q.title if q else "",
                "audio_urls": audio_urls,
                "required_count": REQUIRED_SUBQUESTION_COUNT.get(qt, 1),
                "submitted_count": submitted_count,
                "current_score": float(current_score) if current_score is not None else None,
                "current_feedback": current_feedback,
                "paper_question_max_score": float(pq.max_score) if pq else QUESTION_TYPE_MAX_SCORE.get(qt, 0.0),
            })
            if current_score is not None:
                sections[qt]["section_score"] += float(current_score)

        return {
            "session": {
                "session_id": session.id,
                "student_id": student.id if student else None,
                "student_name": (student.real_name if student else "") or "",
                "student_no": student.student_id if student else "",
                "student_class": self._format_class(student.grade) if student else None,
                "exam_paper_id": paper.id,
                "exam_paper_name": paper.name,
                "submitted_at": (session.updated_at or session.created_at).isoformat() if (session.updated_at or session.created_at) else None,
                "grading_status": session.grading_status or GRADING_STATUS_PENDING,
                "overall_feedback": session.overall_feedback,
                "graded_at": session.graded_at.isoformat() if session.graded_at else None,
                "released_at": session.released_at.isoformat() if session.released_at else None,
            },
            "sections": [sections[k] for k in sorted(sections.keys())],
            "paper_total_score": int(PAPER_TOTAL_SCORE),
        }

    def get_student_result(self, student_id: int, paper_id: int) -> Optional[Dict[str, Any]]:
        session = (
            self.db.query(PracticeSession)
            .filter(
                PracticeSession.user_id == student_id,
                PracticeSession.exam_paper_id == paper_id,
                PracticeSession.mode == 0,
            )
            .order_by(PracticeSession.id.desc())
            .first()
        )
        if not session:
            return None
        paper = self.db.get(ExamPaper, paper_id)
        status = session.grading_status or GRADING_STATUS_PENDING
        result: Dict[str, Any] = {
            "session_id": session.id,
            "submitted_at": (session.updated_at or session.created_at).isoformat() if (session.updated_at or session.created_at) else None,
            "grading_status": status,
            "is_released": status == GRADING_STATUS_RELEASED,
            "paper_name": paper.name if paper else None,
        }
        if status == GRADING_STATUS_RELEASED:
            result.update({
                "total_score": float(session.total_score) if session.total_score is not None else None,
                "paper_total_score": int(PAPER_TOTAL_SCORE),
                "overall_feedback": session.overall_feedback,
                "released_at": session.released_at.isoformat() if session.released_at else None,
            })
        else:
            result.update({
                "total_score": None,
                "paper_total_score": int(PAPER_TOTAL_SCORE),
                "overall_feedback": None,
                "released_at": None,
            })
        return result

    # ---------- write paths -----------------------------------------------

    def complete_session(self, session_id: int, overall_feedback: Optional[str]) -> Dict[str, Any]:
        session = self.db.get(PracticeSession, session_id)
        if not session or session.mode != 0 or not session.exam_paper_id:
            raise NotFoundException("考试会话不存在")
        if session.grading_status == GRADING_STATUS_RELEASED:
            raise ConflictException("已发布，请先撤回")
        if session.grading_status not in (GRADING_STATUS_IN_PROGRESS, GRADING_STATUS_COMPLETED):
            raise BadRequestException("评分未完成，无法标记评分完成")

        if not self._all_records_scored(session.id):
            raise BadRequestException("评分未完成")

        session.overall_feedback = (overall_feedback or "").strip() or None
        session.graded_at = datetime.utcnow()
        session.grading_status = GRADING_STATUS_COMPLETED
        session.total_score = self._aggregate_total_score(session.id)
        self.db.commit()
        self.db.refresh(session)
        return {
            "session_id": session.id,
            "grading_status": session.grading_status,
            "graded_at": session.graded_at.isoformat(),
            "total_score": float(session.total_score) if session.total_score is not None else None,
        }

    def release_session(self, session_id: int) -> Dict[str, Any]:
        session = self.db.get(PracticeSession, session_id)
        if not session or session.mode != 0 or not session.exam_paper_id:
            raise NotFoundException("考试会话不存在")
        if session.grading_status != GRADING_STATUS_COMPLETED:
            raise ConflictException("未完成评分，无法发布")
        session.grading_status = GRADING_STATUS_RELEASED
        session.released_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(session)
        return {
            "session_id": session.id,
            "grading_status": session.grading_status,
            "released_at": session.released_at.isoformat(),
        }

    def withdraw_session(self, session_id: int) -> Dict[str, Any]:
        session = self.db.get(PracticeSession, session_id)
        if not session or session.mode != 0 or not session.exam_paper_id:
            raise NotFoundException("考试会话不存在")
        if session.grading_status != GRADING_STATUS_RELEASED:
            raise ConflictException("未发布，无法撤回")
        session.grading_status = GRADING_STATUS_WITHDRAWN
        session.released_at = None
        self.db.commit()
        self.db.refresh(session)
        return {
            "session_id": session.id,
            "grading_status": session.grading_status,
        }

    def export_paper_scores_csv(
        self,
        paper_id: int,
        class_name: Optional[str] = None,
    ) -> str:
        """Render every submitted session for one paper as a CSV string.

        Columns: 学号, 姓名, 班级, 提交时间, 评分状态, 各题型得分, 总分, 满分, 评语

        Only sessions where the student actually submitted (status == 1) are
        included, matching the grading page. Unscored papers export with
        empty score cells rather than zeros so the teacher can tell the
        difference between "0 分" and "未评分".
        """
        import csv
        import io

        paper = self.db.get(ExamPaper, paper_id)
        if not paper:
            raise NotFoundException("试卷不存在")

        listing = self.list_paper_sessions(
            paper_id=paper_id,
            skip=0,
            limit=100000,
            class_name=class_name,
        )

        # Fixed section order so every row lines up.
        section_types = [1, 2, 3, 4]
        grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}

        buffer = io.StringIO()
        writer = csv.writer(buffer)

        header = ["学号", "姓名", "班级", "提交时间", "评分状态"]
        for qt in section_types:
            header.append(f"{QUESTION_TYPE_NAMES.get(qt, str(qt))}得分")
        header += ["总分", "试卷满分", "评语"]
        writer.writerow(header)

        status_labels = {
            0: "未评分",
            1: "评分中",
            2: "评分完成",
            3: "已发布",
            4: "已撤回",
        }

        for item in listing["items"]:
            session = self.db.get(PracticeSession, item["session_id"])
            progress = {p["question_type"]: p for p in item["section_progress"]}

            row: List[Any] = [
                item["student_no"],
                item["student_name"],
                item["student_class"] or "",
                item["submitted_at"] or "",
                status_labels.get(item["grading_status"], ""),
            ]
            for qt in section_types:
                slot = progress.get(qt)
                if not slot or not slot.get("graded_required"):
                    row.append("")  # 未评分留空
                else:
                    row.append(slot.get("section_score", 0))

            total = session.total_score if session else None
            # total_score carries a 0.00 column default; only report it once
            # grading actually completed (2/3) so an unscored paper does not
            # look like a legitimate zero.
            if item["grading_status"] not in (
                GRADING_STATUS_COMPLETED,
                GRADING_STATUS_RELEASED,
            ):
                row.append("")
            else:
                row.append("" if total is None else float(total))
            row.append(int(PAPER_TOTAL_SCORE))
            row.append((session.overall_feedback if session else None) or "")
            writer.writerow(row)

        return buffer.getvalue()

    # ---------- helpers ---------------------------------------------------

    def _section_progress(self, session_id: int) -> List[Dict[str, Any]]:
        """Per-section progress: required, graded, and current score."""
        records = (
            self.db.query(AnswerRecord)
            .filter(AnswerRecord.session_id == session_id)
            .all()
        )
        sections: Dict[int, Dict[str, Any]] = {}
        for record in records:
            qt = record.question_type
            slot = sections.setdefault(qt, {
                "section": qt,
                "question_type": qt,
                "total_required": REQUIRED_SUBQUESTION_COUNT.get(qt, 1),
                "graded_required": 0,
                "section_score": 0.0,
                "max_score": QUESTION_TYPE_MAX_SCORE.get(qt, 0.0),
            })
            # submitted sub-answers
            if record.answer_detail:
                try:
                    import json
                    parsed = json.loads(record.answer_detail)
                    if isinstance(parsed, list):
                        slot["total_required"] = max(slot["total_required"], len(parsed))
                except (json.JSONDecodeError, TypeError):
                    pass
            if record.score_detail:
                try:
                    import json
                    parsed = json.loads(record.score_detail)
                    slot["graded_required"] += 1
                    slot["section_score"] += float(parsed.get("score", 0))
                except (json.JSONDecodeError, TypeError):
                    pass

        return [
            {
                **sections[qt],
                "section_name": QUESTION_TYPE_NAMES.get(qt, ""),
            }
            for qt in sorted(sections.keys())
        ]

    def _all_records_scored(self, session_id: int) -> bool:
        records = (
            self.db.query(AnswerRecord)
            .filter(AnswerRecord.session_id == session_id)
            .all()
        )
        return bool(records) and all(r.score_detail for r in records)

    def _aggregate_total_score(self, session_id: int) -> float:
        records = (
            self.db.query(AnswerRecord)
            .filter(AnswerRecord.session_id == session_id)
            .all()
        )
        total = 0.0
        for record in records:
            if not record.score_detail:
                continue
            try:
                import json
                parsed = json.loads(record.score_detail)
                total += float(parsed.get("score", 0))
            except (json.JSONDecodeError, TypeError, ValueError):
                continue
        return total

    @staticmethod
    def _format_class(grade: Optional[int]) -> Optional[str]:
        if grade is None:
            return None
        grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}
        label = grade_map_reverse.get(grade)
        return f"{label}({grade}班)" if label else None