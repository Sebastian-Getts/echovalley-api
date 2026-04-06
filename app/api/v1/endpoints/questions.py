"""
Question management endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.response import ApiResponse, ApiPaginatedResponse
from app.core.exceptions import NotFoundException, BadRequestException
from app.services.question_service import QuestionService
from app.schemas.question import QuestionCreate, QuestionUpdate, GenerateAudioRequest

router = APIRouter()


@router.get("/", response_model=ApiPaginatedResponse[dict])
async def list_questions(
    skip: int = Query(0, ge=0, description="跳过记录数，默认 0"),
    limit: int = Query(10, ge=1, le=1000, description="返回记录数，默认 10"),
    mode: Optional[str] = Query(None, description="模式筛选：practice(练习)、exam(考试)"),
    type: Optional[str] = Query(None, alias="type", description="题型筛选：imitation、listening、answering、retelling、exam(考试)"),
    difficulty_min: Optional[float] = Query(None, ge=0, le=1, description="最小难度值 (0-1)"),
    difficulty_max: Optional[float] = Query(None, ge=0, le=1, description="最大难度值 (0-1)"),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取题目列表"""
    try:
        service = QuestionService(db)
        result = service.get_questions(
            skip=skip,
            limit=limit,
            mode=mode,
            question_type=type,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max
        )
        return ApiResponse(
            code=200,
            message="获取成功",
            data=result
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"获取失败: {str(e)}",
            data=None
        )


@router.get("/{question_id}", response_model=ApiResponse[dict])
async def get_question(
    question_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取单个题目详情"""
    try:
        service = QuestionService(db)
        result = service.get_question_by_id(question_id)
        return ApiResponse(
            code=200,
            message="获取成功",
            data=result
        )
    except NotFoundException as e:
        return ApiResponse(
            code=e.code,
            message=e.message,
            data=None
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"获取失败: {str(e)}",
            data=None
        )


@router.post("/", response_model=ApiResponse[dict], status_code=status.HTTP_201_CREATED)
async def create_question(
    question_data: QuestionCreate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建题目"""
    try:
        service = QuestionService(db)
        result = service.create_question(question_data.dict())
        return ApiResponse(
            code=200,
            message="创建成功",
            data=result
        )
    except BadRequestException as e:
        return ApiResponse(
            code=e.code,
            message=e.message,
            data=None
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"创建失败: {str(e)}",
            data=None
        )


@router.put("/{question_id}", response_model=ApiResponse[dict])
async def update_question(
    question_id: int,
    question_data: QuestionUpdate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新题目"""
    try:
        service = QuestionService(db)
        result = service.update_question(question_id, question_data.dict(exclude_unset=True))
        return ApiResponse(
            code=200,
            message="更新成功",
            data=result
        )
    except NotFoundException as e:
        return ApiResponse(
            code=e.code,
            message=e.message,
            data=None
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"更新失败: {str(e)}",
            data=None
        )


@router.post("/{question_id}/generate-audio", response_model=ApiResponse[dict])
async def generate_question_audio(
    question_id: int,
    body: GenerateAudioRequest,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """为题目中某一段文本单独生成语音（用于管理端调试 TTS），返回 audio_url 和 duration"""
    try:
        service = QuestionService(db)
        result = service.generate_audio_for_question(question_id, body.text, body.index)
        return ApiResponse(
            code=200,
            message="生成成功",
            data=result  # 🔥 返回包含 audio_url 和 duration 的字典
        )
    except NotFoundException as e:
        return ApiResponse(
            code=e.code,
            message=e.message,
            data=None
        )
    except BadRequestException as e:
        return ApiResponse(
            code=e.code,
            message=e.message,
            data=None
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"生成失败: {str(e)}",
            data=None
        )


@router.delete("/{question_id}", response_model=ApiResponse[None])
async def delete_question(
    question_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除题目"""
    try:
        service = QuestionService(db)
        service.delete_question(question_id)
        return ApiResponse(
            code=200,
            message="删除成功",
            data=None
        )
    except NotFoundException as e:
        return ApiResponse(
            code=e.code,
            message=e.message,
            data=None
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"删除失败: {str(e)}",
            data=None
        )
