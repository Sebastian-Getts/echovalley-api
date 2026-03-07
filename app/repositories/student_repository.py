"""
Student repository - Data access layer for students
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from app.repositories.base_repository import BaseRepository
from app.models.student import StudentUser


class StudentRepository(BaseRepository[StudentUser]):
    """Student repository"""

    def __init__(self, db: Session):
        super().__init__(StudentUser, db)

    def get_by_student_id(self, student_id: str) -> Optional[StudentUser]:
        """Get student by student_id"""
        return self.db.query(StudentUser).filter(StudentUser.student_id == student_id).first()

    def search(
        self,
        skip: int = 0,
        limit: int = 10,
        grade: Optional[str] = None,
        class_name: Optional[str] = None,
        search: Optional[str] = None
    ) -> tuple[List[StudentUser], int]:
        """Search students with filters"""
        query = self.db.query(StudentUser)

        # Apply filters
        conditions = []
        if grade:
            # Convert grade format: "初一" -> 7, "初二" -> 8, "初三" -> 9
            grade_map = {"初一": 7, "初二": 8, "初三": 9}
            if grade in grade_map:
                conditions.append(StudentUser.grade == grade_map[grade])

        if class_name:
            # Note: class_name is not in StudentUser model, need to handle differently
            # For now, we'll skip this filter as the model doesn't have class_name field
            pass

        if search:
            # Search by name or student_id
            search_conditions = [
                StudentUser.real_name.like(f"%{search}%"),
                StudentUser.student_id.like(f"%{search}%")
            ]
            conditions.append(or_(*search_conditions))

        if conditions:
            query = query.filter(and_(*conditions))

        # Get total count
        total = query.count()

        # Apply pagination
        items = query.offset(skip).limit(limit).all()

        return items, total

    def exists_by_student_id(self, student_id: str) -> bool:
        """Check if student_id exists"""
        return self.db.query(StudentUser).filter(StudentUser.student_id == student_id).first() is not None

