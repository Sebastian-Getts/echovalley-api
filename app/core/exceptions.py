"""
Custom exceptions
"""
from fastapi import HTTPException, status


class ApiException(HTTPException):
    """Base API exception"""
    def __init__(self, code: int, message: str, status_code: int = status.HTTP_400_BAD_REQUEST):
        self.code = code
        self.message = message
        super().__init__(status_code=status_code, detail=message)


class NotFoundException(ApiException):
    """Resource not found exception"""
    def __init__(self, message: str = "资源不存在"):
        super().__init__(code=404, message=message, status_code=status.HTTP_404_NOT_FOUND)


class BadRequestException(ApiException):
    """Bad request exception"""
    def __init__(self, message: str = "请求参数错误"):
        super().__init__(code=400, message=message, status_code=status.HTTP_400_BAD_REQUEST)


class UnauthorizedException(ApiException):
    """Unauthorized exception"""
    def __init__(self, message: str = "未授权，需要登录"):
        super().__init__(code=401, message=message, status_code=status.HTTP_401_UNAUTHORIZED)


class ForbiddenException(ApiException):
    """Forbidden exception"""
    def __init__(self, message: str = "无权限访问"):
        super().__init__(code=403, message=message, status_code=status.HTTP_403_FORBIDDEN)


class ConflictException(ApiException):
    """Conflict exception (e.g. trying to mutate a released resource)."""
    def __init__(self, message: str = "资源状态冲突"):
        super().__init__(code=409, message=message, status_code=status.HTTP_409_CONFLICT)

