"""
Repository layer - Data access layer
"""
from app.repositories.student_repository import StudentRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.answer_record_repository import AnswerRecordRepository

__all__ = [
    "StudentRepository",
    "QuestionRepository",
    "AnswerRecordRepository",
]

