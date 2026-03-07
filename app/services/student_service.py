"""
Student service - Business logic layer for students
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.repositories.student_repository import StudentRepository
from app.core.exceptions import BadRequestException, NotFoundException


class StudentService:
    """Student service"""

    def __init__(self, db: Session):
        self.repository = StudentRepository(db)
        self.db = db

    def get_students(
        self,
        skip: int = 0,
        limit: int = 10,
        grade: Optional[str] = None,
        class_name: Optional[str] = None,
        search: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get student list with filters"""
        items, total = self.repository.search(
            skip=skip,
            limit=limit,
            grade=grade,
            class_name=class_name,
            search=search
        )

        # Format response data
        formatted_items = []
        for student in items:
            # Convert grade number to string
            grade_str = None
            if student.grade:
                grade_map = {7: "初一", 8: "初二", 9: "初三"}
                grade_str = grade_map.get(student.grade)

            formatted_items.append({
                "id": student.id,
                "student_id": student.student_id,
                "name": student.real_name or "",
                "grade": grade_str,
                "class": f"{student.grade}班" if student.grade else None,
                "created_at": student.created_at.isoformat() if student.created_at else None
            })

        return {
            "total": total,
            "items": formatted_items
        }

    def create_student(self, student_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new student"""
        # Check if student_id already exists
        if self.repository.exists_by_student_id(student_data["student_id"]):
            raise BadRequestException("学号已存在")

        # Convert grade string to number
        grade_map = {"初一": 7, "初二": 8, "初三": 9}
        if "grade" in student_data and student_data["grade"] in grade_map:
            student_data["grade"] = grade_map[student_data["grade"]]

        # Extract class number from class string (e.g., "1班" -> 1)
        if "class" in student_data:
            class_str = student_data.pop("class")
            # Try to extract number from class string
            try:
                class_num = int(''.join(filter(str.isdigit, class_str)))
                student_data["grade"] = class_num  # Store in grade field temporarily
            except:
                pass

        # Map field names
        mapped_data = {
            "student_id": student_data["student_id"],
            "real_name": student_data.get("name"),
            "grade": student_data.get("grade"),
            "password_hash": "default_hash"  # Default password hash for mock
        }

        student = self.repository.create(mapped_data)

        # Format response
        grade_str = None
        if student.grade:
            grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}
            grade_str = grade_map_reverse.get(student.grade)

        return {
            "id": student.id,
            "student_id": student.student_id,
            "name": student.real_name or "",
            "grade": grade_str,
            "class": f"{student.grade}班" if student.grade else None,
            "created_at": student.created_at.isoformat() if student.created_at else None
        }

    def update_student(self, student_id: int, student_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update student information"""
        student = self.repository.get(student_id)
        if not student:
            raise NotFoundException("学生不存在")

        # Convert grade string to number if provided
        if "grade" in student_data:
            grade_map = {"初一": 7, "初二": 8, "初三": 9}
            if student_data["grade"] in grade_map:
                student_data["grade"] = grade_map[student_data["grade"]]

        # Map field names
        mapped_data = {}
        if "name" in student_data:
            mapped_data["real_name"] = student_data["name"]
        if "student_id" in student_data:
            mapped_data["student_id"] = student_data["student_id"]
        if "grade" in student_data:
            mapped_data["grade"] = student_data["grade"]

        updated_student = self.repository.update(student_id, mapped_data)
        if not updated_student:
            raise NotFoundException("学生不存在")

        # Format response
        grade_str = None
        if updated_student.grade:
            grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}
            grade_str = grade_map_reverse.get(updated_student.grade)

        return {
            "id": updated_student.id,
            "student_id": updated_student.student_id,
            "name": updated_student.real_name or "",
            "grade": grade_str,
            "class": f"{updated_student.grade}班" if updated_student.grade else None,
            "updated_at": updated_student.updated_at.isoformat() if updated_student.updated_at else None
        }

    def delete_student(self, student_id: int) -> None:
        """Delete a student"""
        if not self.repository.delete(student_id):
            raise NotFoundException("学生不存在")

