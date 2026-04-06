"""
Question schemas
"""
from typing import Optional, Union, Dict, List, Any
from datetime import datetime
from pydantic import BaseModel, field_validator


class QuestionCreate(BaseModel):
    """Schema for creating a question"""
    title: str
    mode: str  # practice 或 exam
    type: str  # imitation, listening, answering, retelling
    difficulty: float  # 0-1
    content_json: Optional[Union[Dict[str, Any], List[Any]]] = None  # 题目内容和配置（JSON格式）


class QuestionUpdate(BaseModel):
    """Schema for updating a question"""
    title: Optional[str] = None
    mode: Optional[str] = None
    type: Optional[str] = None
    difficulty: Optional[float] = None
    content_json: Optional[Union[Dict[str, Any], List[Any]]] = None  # 题目内容和配置（JSON格式）


class GenerateAudioRequest(BaseModel):
    """Schema for generating a single audio (TTS) for a question segment"""
    text: str
    index: int  # 在题目内容中的顺序索引，用于生成 object_name


class QuestionResponse(BaseModel):
    """Schema for question response"""
    id: int
    title: str
    mode: Optional[str] = None
    type: Optional[str] = None
    difficulty: Optional[float] = None
    content_json: Optional[Union[Dict[str, Any], List[Any]]] = None  # 题目内容和配置（JSON格式，可能是字典或数组）
    created_at: Optional[str] = None
    # 旁白语音相关字段（用于模仿朗读题型）
    preface_audio_url: Optional[str] = None  # 旁白语音URL
    preface_audio_duration: Optional[float] = None  # 🔥 旁白语音时长（秒）
    preface_description: Optional[str] = None  # 旁白语音文字说明
    # 新增：完整的旁白数组（用于听选信息等题型，共4个旁白）
    preface_items: Optional[List[Dict[str, Any]]] = None

    @field_validator('created_at', mode='before')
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
