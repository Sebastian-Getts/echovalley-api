"""
Answer record service - Business logic layer for answer records
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.repositories.answer_record_repository import AnswerRecordRepository
from app.core.constants import (
    GRADING_STATUS_IN_PROGRESS,
    GRADING_STATUS_RELEASED,
    GRADING_STATUS_WITHDRAWN,
)
from app.core.exceptions import (
    ConflictException,
    NotFoundException,
    BadRequestException,
)
from app.models.user import User


class AnswerRecordService:
    """Answer record service"""

    def __init__(self, db: Session):
        self.repository = AnswerRecordRepository(db)
        self.db = db

    def get_answer_records(
        self,
        skip: int = 0,
        limit: int = 100,
        question_id: Optional[int] = None,
        grade: Optional[str] = None,
        search: Optional[str] = None,
        mode: Optional[str] = None,
        question_type: Optional[str] = None,
        class_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get answer record list with filters"""
        items, total = self.repository.search(
            skip=skip,
            limit=limit,
            question_id=question_id,
            grade=grade,
            search=search,
            mode=mode,
            question_type=question_type,
            class_name=class_name
        )

        return {
            "total": total,
            "items": items
        }

    def _resolve_user_id(self, username: Optional[str]) -> Optional[int]:
        """Map a username to its t_users.id, or None if unknown."""
        if not username:
            return None
        user = (
            self.db.query(User)
            .filter(User.username == username)
            .one_or_none()
        )
        return user.id if user else None

    def _all_records_scored(self, session_id: int) -> bool:
        """True iff every answer record on the session already has score_detail."""
        records = (
            self.db.query(self.repository.model)
            .filter(self.repository.model.session_id == session_id)
            .all()
        )
        return bool(records) and all(r.score_detail for r in records)

    def score_answer_record(
        self,
        record_id: int,
        score: float,
        max_score: float,
        feedback: Optional[str] = None,
        graded_by_username: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Persist a teacher's manual score without altering the recording metadata.

        For exam sessions (mode == 0 with an exam_paper_id), this also:

        * rejects writes when the session has already been released (grading_status
          == 3) — caller must withdraw first.
        * advances the session's grading_status to 1 (评分中) when this is the
          first scored record, or to 2 (评分完成) when all sibling records have
          been scored.
        * writes graded_by_username (resolved to user.id) so the audit trail
          records who last touched the grade.
        """
        import json

        record = self.repository.get(record_id)
        if not record:
            raise NotFoundException("答题记录不存在")
        if max_score <= 0:
            raise BadRequestException("满分必须大于 0")
        if score < 0 or score > max_score:
            raise BadRequestException("得分必须在 0 到满分之间")

        session = record.session
        is_exam_session = (
            session is not None
            and getattr(session, "mode", None) == 0
            and getattr(session, "exam_paper_id", None) is not None
        )

        if is_exam_session and getattr(session, "grading_status", None) == GRADING_STATUS_RELEASED:
            raise ConflictException("已发布，请先撤回")

        score_detail = {
            "score": score,
            "max_score": max_score,
            "feedback": (feedback or "").strip() or None,
            "method": "manual",
        }
        record.score_detail = json.dumps(score_detail, ensure_ascii=False)

        if is_exam_session:
            current = getattr(session, "grading_status", 0) or 0
            if current == GRADING_STATUS_RELEASED:
                # Defensive: should have been caught above; keep for clarity.
                raise ConflictException("已发布，请先撤回")
            if current in (0, GRADING_STATUS_WITHDRAWN):
                # 0 means fresh; 4 means the teacher previously published
                # and then withdrew, and is now re-scoring. Both transitions
                # drop the session back into 评分中.
                session.grading_status = GRADING_STATUS_IN_PROGRESS
            if self._all_records_scored(session.id):
                # Don't auto-promote to completed — that needs an explicit
                # operator action via POST /exam-grading/sessions/{id}/complete
                # so the teacher can attach an overall_feedback.
                pass
            user_id = self._resolve_user_id(graded_by_username)
            if user_id is not None:
                session.graded_by = user_id

        self.db.commit()
        self.db.refresh(record)
        return {"id": record.id, **score_detail}
