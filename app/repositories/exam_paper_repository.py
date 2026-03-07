"""
Exam Paper repository
"""
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.base_repository import BaseRepository
from app.models.exam_paper import ExamPaper


class ExamPaperRepository(BaseRepository[ExamPaper]):
    """Exam Paper repository"""

    def __init__(self, db: Session):
        super().__init__(ExamPaper, db)

