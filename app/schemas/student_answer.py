"""
Student Answer schemas
"""
from typing import Optional, List
from datetime import datetime
from enum import Enum
from pydantic import BaseModel


class AnswerStatus(str, Enum):
    SUBMITTED = "submitted"
    GRADED = "graded"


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


class ManualScoreRequest(BaseModel):
    """Teacher-entered score for an uploaded answer recording."""
    score: float
    max_score: float
    feedback: Optional[str] = None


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
    items: List[StudentAnswerResponse]


