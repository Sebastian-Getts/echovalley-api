"""
Answer record service - Business logic layer for answer records
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.repositories.answer_record_repository import AnswerRecordRepository
from app.core.exceptions import NotFoundException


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

