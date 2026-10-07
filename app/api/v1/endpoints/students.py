"""
Student management endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status, File, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.response import ApiResponse, ApiPaginatedResponse
from app.core.exceptions import BadRequestException, NotFoundException
from app.services.student_service import StudentService
from app.schemas.student import StudentCreate, StudentUpdate

router = APIRouter()


@router.get("/", response_model=ApiPaginatedResponse[dict])
async def list_students(
    skip: int = Query(0, ge=0, description="跳过记录数，默认 0"),
    limit: int = Query(10, ge=1, le=1000, description="返回记录数，默认 10"),
    grade: Optional[str] = Query(None, description="年级筛选：初一、初二、初三"),
    class_name: Optional[str] = Query(None, description="班级筛选，如：1班"),
    search: Optional[str] = Query(None, description="搜索关键词，支持按姓名、学号搜索"),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取学生列表"""
    try:
        service = StudentService(db)
        result = service.get_students(
            skip=skip,
            limit=limit,
            grade=grade,
            class_name=class_name,
            search=search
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


@router.post("/", response_model=ApiResponse[dict], status_code=status.HTTP_201_CREATED)
async def create_student(
    student_data: StudentCreate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建学生"""
    try:
        service = StudentService(db)
        result = service.create_student(student_data.dict(by_alias=True))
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


@router.put("/{student_id}", response_model=ApiResponse[dict])
async def update_student(
    student_id: int,
    student_data: StudentUpdate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新学生信息"""
    try:
        service = StudentService(db)
        result = service.update_student(student_id, student_data.dict(exclude_unset=True, by_alias=True))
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


@router.delete("/{student_id}", response_model=ApiResponse[None])
async def delete_student(
    student_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除学生"""
    try:
        service = StudentService(db)
        service.delete_student(student_id)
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


@router.post("/batch-import", response_model=ApiResponse[dict])
async def batch_import_students(
    file: UploadFile = File(...),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """批量导入学生（CSV：学号,姓名,年级,班级）"""
    try:
        content = await file.read()
        if not content:
            raise BadRequestException("上传的文件为空")
        result = StudentService(db).import_students_csv(content)
        return ApiResponse(
            code=200,
            message=(
                f"导入完成：成功 {result['success_count']} 条，"
                f"失败 {result['failed_count']} 条"
            ),
            data=result,
        )
    except BadRequestException as e:
        return ApiResponse(code=e.code, message=e.message, data=None)
    except Exception as e:
        return ApiResponse(code=500, message=f"导入失败: {str(e)}", data=None)


@router.get("/export")
async def export_students(
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=10000),
    grade: Optional[str] = None,
    class_name: Optional[str] = Query(None, alias="class"),
    search: Optional[str] = None,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """导出学生列表为 CSV"""
    from fastapi.responses import Response

    csv_text = StudentService(db).export_students_csv(
        grade=grade,
        class_name=class_name,
        search=search,
        limit=limit,
    )
    filename = "students.csv"
    return Response(
        content="\ufeff" + csv_text,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
