"""
Exam Paper management endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.response import ApiResponse, ApiPaginatedResponse
from app.core.exceptions import NotFoundException, BadRequestException
from app.services.exam_paper_service import ExamPaperService
from app.schemas.exam_paper import ExamPaperCreate

router = APIRouter()


@router.post("/", response_model=ApiResponse[dict], status_code=status.HTTP_201_CREATED)
async def create_exam_paper(
    exam_paper_data: ExamPaperCreate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建试卷"""
    try:
        # TODO: Get user ID from current_username
        # For now, created_by is None
        service = ExamPaperService(db)
        result = service.create_exam_paper(exam_paper_data.dict(), created_by=None)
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

