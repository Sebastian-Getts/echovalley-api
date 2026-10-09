"""
Common response format
"""
from typing import Optional, Any, Generic, TypeVar, List
from pydantic import BaseModel

T = TypeVar('T')


class ApiResponse(BaseModel, Generic[T]):
    """Standard API response format"""
    code: int = 200
    message: str = "操作成功"
    data: Optional[T] = None

    class Config:
        json_schema_extra = {
            "example": {
                "code": 200,
                "message": "操作成功",
                "data": {}
            }
        }


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response format"""
    total: int
    items: List[T]


class ApiPaginatedResponse(ApiResponse[PaginatedResponse[T]], Generic[T]):
    """Paginated API response"""
    pass
