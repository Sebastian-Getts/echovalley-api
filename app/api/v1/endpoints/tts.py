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


# Available voices list
AVAILABLE_VOICES = [
    {"code": "xiaoyun", "name": "小云（女声）", "language": "zh"},
    {"code": "xiaogang", "name": "小刚（男声）", "language": "zh"},
    {"code": "ruoxi", "name": "若兮（女声）", "language": "zh"},
    {"code": "sicheng", "name": "思诚（男声）", "language": "zh"},
    {"code": "Abby", "name": "Abby（English Female）", "language": "en"},
    {"code": "xiaomei", "name": "小美（English Female）", "language": "zh"},
]


@router.get("/voices", response_model=ApiResponse[List[VoiceResponse]])
async def list_voices():
    """Get available TTS voices"""
    return ApiResponse(
        code=200,
        message="ok",
        data=AVAILABLE_VOICES
    )