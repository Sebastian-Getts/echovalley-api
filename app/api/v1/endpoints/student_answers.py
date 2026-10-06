"""
Student answer record endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.response import ApiResponse, ApiPaginatedResponse
from app.services.answer_record_service import AnswerRecordService
from app.schemas.student_answer import ManualScoreRequest
from app.core.exceptions import (
    ConflictException,
    NotFoundException,
    BadRequestException,
)

router = APIRouter()


@router.put("/{record_id}/score", response_model=ApiResponse[dict])
async def score_student_answer(
    record_id: int,
    score_data: ManualScoreRequest,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """教师人工评分；自动评分方案确定前的唯一评分写入口。

    当评分对象属于考试会话（mode == 0 且 exam_paper_id 非空）时：
    * 若会话已发布（grading_status == 3），返回 409 提示先撤回；
    * 评分成功后会话 grading_status 提升为 1（评分中）；
    * graded_by 写入当前教师 user_id，供后续 PR 4 的整卷评分页引用。
    """
    try:
        result = AnswerRecordService(db).score_answer_record(
            record_id=record_id,
            score=score_data.score,
            max_score=score_data.max_score,
            feedback=score_data.feedback,
            graded_by_username=current_username,
        )
        return ApiResponse(code=200, message="评分已保存", data=result)
    except ConflictException as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)
    except (NotFoundException, BadRequestException) as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)


@router.get("/", response_model=ApiPaginatedResponse[dict])
async def list_student_answers(
    skip: int = Query(0, ge=0, description="跳过记录数，用于分页，默认 0"),
    limit: int = Query(100, ge=1, le=1000, description="返回记录数，默认 100，最大 1000"),
    question_id: Optional[int] = Query(None, description="题目ID，筛选特定题目的答题记录"),
    grade: Optional[str] = Query(None, description="等级筛选：优秀、及格、低分"),
    search: Optional[str] = Query(None, description="搜索关键词，支持按学生姓名、学号、班级搜索"),
    mode: Optional[str] = Query(None, description="模式筛选：practice(练习)、exam(考试)"),
    question_type: Optional[str] = Query(None, description="题型筛选：imitation(模仿朗读)、listening(听选信息)、answering(回答问题)、retelling(短文复述及提问)"),
    class_name: Optional[str] = Query(None, description="班级筛选，如：初一(1)班"),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取学生答题记录列表"""
    try:
        service = AnswerRecordService(db)
        result = service.get_answer_records(
            skip=skip,
            limit=limit,
            question_id=question_id,
            grade=grade,
            search=search,
            mode=mode,
            question_type=question_type,
            class_name=class_name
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
