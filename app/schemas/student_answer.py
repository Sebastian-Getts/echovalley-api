"""
Student Answer schemas
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel

from app.models.student_answer import AnswerStatus


class StudentAnswerBase(BaseModel):
    """Base student answer schema"""
    question_id: int
    answer_text: Optional[str] = None
    audio_url: Optional[str] = None
    selected_options: Optional[str] = None  # JSON string


class StudentAnswerCreate(StudentAnswerBase):
    """Schema for creating a student answer"""
    pass


class StudentAnswerUpdate(BaseModel):
    """Schema for updating a student answer (for grading)"""
    score: Optional[float] = None
    max_score: Optional[float] = None
    grade: Optional[str] = None
    feedback: Optional[str] = None
    status: Optional[AnswerStatus] = None


class StudentAnswerResponse(StudentAnswerBase):
    """Schema for student answer response"""
    id: int
    student_id: int
    score: Optional[float] = None
    max_score: Optional[float] = None
    grade: Optional[str] = None
    feedback: Optional[str] = None
    status: AnswerStatus
    submitted_at: datetime
    graded_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Related data
    student_name: Optional[str] = None
    student_student_id: Optional[str] = None
    question_title: Optional[str] = None

    class Config:
        from_attributes = True


class StudentAnswerListResponse(BaseModel):
    """Schema for listing student answers with pagination"""
    total: int
    items: list[StudentAnswerResponse]





