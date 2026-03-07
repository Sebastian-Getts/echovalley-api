"""
Authentication endpoints
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import (
    verify_password,
    create_access_token,
    get_current_user,
)
from app.core.config import settings
from app.core.response import ApiResponse
from app.core.exceptions import UnauthorizedException, NotFoundException
from app.models.user import User

router = APIRouter()


class LoginRequest(BaseModel):
    """Login request model"""
    username: str
    password: str


@router.post("/login", response_model=ApiResponse[dict])
async def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db),
):
    """教师登录"""
    try:
        user = db.query(User).filter(User.username == login_data.username).first()
        if not user or not verify_password(login_data.password, user.hashed_password):
            return ApiResponse(
                code=401,
                message="账号或密码错误",
                data=None
            )
        if not user.is_active:
            return ApiResponse(
                code=403,
                message="账号已被禁用",
                data=None
            )
        
        access_token_expires = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )
        
        return ApiResponse(
            code=200,
            message="登录成功",
            data={
                "token": access_token,
                "user": {
                    "id": user.id,
                    "name": user.full_name or "",
                    "username": user.username,
                    "role": "teacher"
                }
            }
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"登录失败: {str(e)}",
            data=None
        )


@router.get("/me", response_model=ApiResponse[dict])
async def get_current_user_info(
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取当前用户信息"""
    try:
        user = db.query(User).filter(User.username == current_username).first()
        if not user:
            return ApiResponse(
                code=404,
                message="用户不存在",
                data=None
            )
        
        return ApiResponse(
            code=200,
            message="获取成功",
            data={
                "id": user.id,
                "name": user.full_name or "",
                "username": user.username,
                "role": "teacher"
            }
        )
    except Exception as e:
        return ApiResponse(
            code=500,
            message=f"获取失败: {str(e)}",
            data=None
        )

