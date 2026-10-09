"""
Question repository - Data access layer for questions
"""
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.repositories.base_repository import BaseRepository
from app.models.question import Question


class QuestionRepository(BaseRepository[Question]):
    """Question repository"""

    def __init__(self, db: Session):
        super().__init__(Question, db)

    def search(
        self,
        skip: int = 0,
        limit: int = 10,
        mode: Optional[str] = None,
        question_type: Optional[str] = None,
        difficulty_min: Optional[float] = None,
        difficulty_max: Optional[float] = None
    ) -> Tuple[List[Question], int]:
        """Search questions with filters"""
        query = self.db.query(Question)

        # Map mode string to usage_type
        # mode: "practice" -> usage_type: 1, "exam" -> usage_type: 2
        if mode == "practice":
            query = query.filter(Question.usage_type == 1)
        elif mode == "exam":
            query = query.filter(Question.usage_type == 2)

        # Map question_type string to question_type integer
        # type: "imitation" -> 1, "listening" -> 2, "answering" -> 3, "retelling" -> 4
        type_map = {
            "imitation": 1,
            "listening": 2,
            "answering": 3,
            "retelling": 4
        }
        if question_type and question_type in type_map:
            query = query.filter(Question.question_type == type_map[question_type])

        # Difficulty filter (convert 0-1 to 1-5 scale)
        # difficulty_min/max are 0-1, but database stores 1-5
        if difficulty_min is not None:
            # Convert 0-1 to 1-5: 0 -> 1, 1 -> 5
            min_difficulty = int(difficulty_min * 4) + 1
            query = query.filter(Question.difficulty >= min_difficulty)
        if difficulty_max is not None:
            max_difficulty = int(difficulty_max * 4) + 1
            query = query.filter(Question.difficulty <= max_difficulty)

        # Only active questions
        query = query.filter(Question.is_active == True)

        # Get total count
        total = query.count()

        # Apply pagination and ordering
        items = query.order_by(Question.created_at.desc()).offset(skip).limit(limit).all()

        return items, total
