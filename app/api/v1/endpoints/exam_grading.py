"""
Exam grading endpoints — admin whole-paper scoring state machine.

Mounted at /api/v1/exam-grading. Auth is get_current_user (admin/teacher
role), no student access.
"""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.response import ApiResponse
from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.services.exam_grading_service import ExamGradingService

router = APIRouter()


class CompleteRequest(BaseModel):
    overall_feedback: Optional[str] = Field(default=None, max_length=2000)


@router.get("/papers/{paper_id}/sessions", response_model=ApiResponse[dict])
async def list_paper_sessions(
    paper_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    grading_status: Optional[int] = Query(
        None,
        description="0=未评分 1=评分中 2=评分完成 3=已发布 4=已撤回",
    ),
    class_name: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List student sessions for one exam paper, with per-section progress."""
    try:
        result = ExamGradingService(db).list_paper_sessions(
            paper_id=paper_id,
            skip=skip,
            limit=limit,
            grading_status=grading_status,
            class_name=class_name,
            keyword=keyword,
        )
        return ApiResponse(code=200, message="ok", data=result)
    except NotFoundException as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)


@router.get("/sessions/{session_id}", response_model=ApiResponse[dict])
async def get_session_detail(
    session_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Full detail for one session: student, paper, four sections, audio URLs."""
    try:
        result = ExamGradingService(db).get_session_detail(session_id)
        return ApiResponse(code=200, message="ok", data=result)
    except NotFoundException as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)


@router.post("/sessions/{session_id}/complete", response_model=ApiResponse[dict])
async def complete_session(
    session_id: int,
    body: Optional[CompleteRequest] = None,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a session as scoring-complete. Aggregates total_score and stamps
    graded_at. Requires every answer record to be scored."""
    try:
        feedback = body.overall_feedback if body else None
        result = ExamGradingService(db).complete_session(session_id, feedback)
        return ApiResponse(code=200, message="评分完成", data=result)
    except (NotFoundException, BadRequestException, ConflictException) as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)


@router.post("/sessions/{session_id}/release", response_model=ApiResponse[dict])
async def release_session(
    session_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Release a complete session to students. Stamps released_at."""
    try:
        result = ExamGradingService(db).release_session(session_id)
        return ApiResponse(code=200, message="已发布", data=result)
    except (NotFoundException, ConflictException) as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)


@router.post("/sessions/{session_id}/withdraw", response_model=ApiResponse[dict])
async def withdraw_session(
    session_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Withdraw a released session. Keeps graded_at/total_score; clears released_at."""
    try:
        result = ExamGradingService(db).withdraw_session(session_id)
        return ApiResponse(code=200, message="已撤回", data=result)
    except (NotFoundException, ConflictException) as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)


@router.get("/papers/{paper_id}/export")
async def export_paper_scores(
    paper_id: int,
    class_name: Optional[str] = Query(None, alias="class"),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """导出某张试卷的成绩表为 CSV（按班级可选筛选）。"""
    from fastapi.responses import Response

    try:
        csv_text = ExamGradingService(db).export_paper_scores_csv(
            paper_id=paper_id,
            class_name=class_name,
        )
    except NotFoundException as exc:
        return ApiResponse(code=exc.code, message=exc.message, data=None)

    return Response(
        content="\ufeff" + csv_text,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="paper-{paper_id}-scores.csv"'
        },
    )
