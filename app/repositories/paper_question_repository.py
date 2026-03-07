"""
Paper Question repository
"""
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.repositories.base_repository import BaseRepository
from app.models.paper_question import PaperQuestion


class PaperQuestionRepository(BaseRepository[PaperQuestion]):
    """Paper Question repository"""

    def __init__(self, db: Session):
        super().__init__(PaperQuestion, db)

    def get_by_paper_id(self, paper_id: int) -> List[PaperQuestion]:
        """Get all paper questions by paper_id"""
        return self.db.query(self.model).filter(self.model.paper_id == paper_id).all()

    def get_by_question_id(self, question_id: int) -> List[PaperQuestion]:
        """Get all paper questions by question_id"""
        return self.db.query(self.model).filter(self.model.question_id == question_id).all()

