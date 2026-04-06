"""
TTS endpoints
"""
from typing import List
from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.core.response import ApiResponse

router = APIRouter()


class Voice(BaseModel):
    """Voice model"""
    code: str = Field(max_length=50)
    name: str = Field(max_length=100)
    language: str


class VoiceResponse(BaseModel):
    """Voice response model"""
    code: str
    name: str
    language: str


# Available voices list (MiniMax speech-2.8-hd)
AVAILABLE_VOICES = [
    {"code": "female-tianmei", "name": "天美（女声甜美）", "language": "zh"},
    {"code": "male-yangguang", "name": "阳光（男声温暖）", "language": "zh"},
    {"code": "female-yujie", "name": "御姐（女声成熟）", "language": "zh"},
    {"code": "male-qn-qingse", "name": "青涩（男声少年）", "language": "zh"},
    {"code": "female-wanxiaomei", "name": "小美（女声温柔）", "language": "zh"},
    {"code": "male-qn-biaocheng", "name": "标成（男声稳重）", "language": "zh"},
]


@router.get("/voices", response_model=ApiResponse[List[VoiceResponse]])
async def list_voices():
    """Get available TTS voices"""
    return ApiResponse(
        code=200,
        message="ok",
        data=AVAILABLE_VOICES
    )