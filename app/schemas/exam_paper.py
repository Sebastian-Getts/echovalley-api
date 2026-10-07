"""
Exam Paper schemas
"""
from typing import Optional, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, field_validator


class ExamPaperCreate(BaseModel):
    """Schema for creating an exam paper.

    Per-section scores are no longer configurable; the API derives them
    from app.core.constants.QUESTION_TYPE_MAX_SCORE. ``section_config`` is
    reduced to ``{sectionN: {count: N}}`` for each section the paper uses.
    ``total_score`` is ignored.

    ``category`` must be one of app.core.constants.PAPER_CATEGORIES.
    """
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    section_config: Dict[str, Any]
    time_limit: int = 1200  # 时间限制（秒），默认1200秒（20分钟）
    total_score: Optional[int] = None  # ignored — total is fixed to PAPER_TOTAL_SCORE


class ExamPaperUpdate(BaseModel):
    """Schema for updating an exam paper"""
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    section_config: Optional[Dict[str, Any]] = None
    time_limit: Optional[int] = None
    total_score: Optional[int] = None
    is_active: Optional[bool] = None


class ExamPaperResponse(BaseModel):
    """Schema for exam paper response"""
    id: int
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    section_config: Dict[str, Any]
    time_limit: int
    total_score: int
    is_active: bool
    created_by: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @field_validator('created_at', 'updated_at', mode='before')
    @classmethod
    def convert_datetime_to_string(cls, value: Optional[Union[datetime, str]]) -> Optional[str]:
        """Convert datetime to ISO format string during validation"""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.isoformat()
        return str(value) if value else None

    class Config:
        from_attributes = True

