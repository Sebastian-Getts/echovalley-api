"""
Paper Question schemas
"""
from typing import Optional, Union
from datetime import datetime
from pydantic import BaseModel, field_validator
from decimal import Decimal


class PaperQuestionCreate(BaseModel):
    """Schema for creating a paper question relationship"""
    paper_id: int
    question_id: int
    question_type: int  # 题型：1=模仿朗读, 2=听选信息, 3=回答问题, 4=短文复述及提问
    section: int  # 试卷部分（1-4对应4种题型）
    order_num: int  # 在section中的顺序
    max_score: float  # 该题分值


class PaperQuestionResponse(BaseModel):
    """Schema for paper question response"""
    id: int
    paper_id: int
    question_id: int
    question_type: int
    section: int
    order_num: int
    max_score: float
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

    @field_validator('max_score', mode='before')
    @classmethod
    def convert_decimal_to_float(cls, value: Optional[Union[Decimal, float, str]]) -> Optional[float]:
        """Convert Decimal to float during validation"""
        if value is None:
            return None
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, str):
            return float(value)
        return float(value)

    class Config:
        from_attributes = True

