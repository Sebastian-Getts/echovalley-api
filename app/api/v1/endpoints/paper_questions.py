"""
Paper Question management endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.response import ApiResponse
from app.core.exceptions import NotFoundException, BadRequestException
from app.services.exam_paper_service import ExamPaperService
from app.schemas.paper_question import PaperQuestionCreate

router = APIRouter()


@router.post("/", response_model=ApiResponse[dict], status_code=status.HTTP_201_CREATED)
async def create_paper_question(
    paper_question_data: PaperQuestionCreate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建试卷题目关联关系"""
    try:
        service = ExamPaperService(db)
        result = service.create_paper_question(paper_question_data.dict())
        return ApiResponse(
            code=200,
            message="创建成功",
            data=result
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
            message=f"创建失败: {str(e)}",
            data=None
        )

