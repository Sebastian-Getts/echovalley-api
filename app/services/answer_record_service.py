"""
Answer record service - Business logic layer for answer records
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.repositories.answer_record_repository import AnswerRecordRepository
from app.core.exceptions import NotFoundException, BadRequestException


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

    def score_answer_record(
        self,
        record_id: int,
        score: float,
        max_score: float,
        feedback: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Persist a teacher's manual score without altering the recording metadata."""
        import json

        record = self.repository.get(record_id)
        if not record:
            raise NotFoundException("答题记录不存在")
        if max_score <= 0:
            raise BadRequestException("满分必须大于 0")
        if score < 0 or score > max_score:
            raise BadRequestException("得分必须在 0 到满分之间")

        score_detail = {
            "score": score,
            "max_score": max_score,
            "feedback": (feedback or "").strip() or None,
            "method": "manual",
        }
        record.score_detail = json.dumps(score_detail, ensure_ascii=False)
        self.db.commit()
        self.db.refresh(record)
        return {"id": record.id, **score_detail}
