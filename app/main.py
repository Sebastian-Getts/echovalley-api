"""
EchoValley API - Main application entry point
"""
import json
import time
import logging
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.database import SessionLocal
from app.api.v1.api import api_router
from app.db.init_db import init_db
from app.db.schema_check import run_startup_schema_checks

# 配置日志
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Backend API for EchoValley admin platform",
    docs_url="/docs",
    redoc_url="/redoc",
)

SENSITIVE_LOG_KEYS = {
    "authorization",
    "cookie",
    "set-cookie",
    "password",
    "access_token",
    "refresh_token",
    "access_key_id",
    "access_key_secret",
}


def redact_for_log(value):
    """Recursively mask credentials before debug payloads are serialized."""
    if isinstance(value, dict):
        return {
            key: "***" if key.lower() in SENSITIVE_LOG_KEYS else redact_for_log(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_for_log(item) for item in value]
    return value


class DebugLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log request and response details for debugging"""
    
    async def dispatch(self, request: Request, call_next):
        # 记录请求开始时间
        start_time = time.time()
        
        # 读取请求体（如果需要记录）
        body = await request.body()
        
        # 记录请求信息
        logger.debug("=" * 80)
        logger.debug(f"[REQUEST] {request.method} {request.url.path}")
        logger.debug(f"[REQUEST] Query params: {redact_for_log(dict(request.query_params))}")
        logger.debug(f"[REQUEST] Headers: {redact_for_log(dict(request.headers))}")
        
        # 记录请求体（如果是JSON）
        if body:
            try:
                body_json = json.loads(body.decode('utf-8'))
                logger.debug(f"[REQUEST] Body: {json.dumps(redact_for_log(body_json), ensure_ascii=False, indent=2)}")
            except (json.JSONDecodeError, UnicodeDecodeError):
                logger.debug(f"[REQUEST] Body: <binary or non-json data, length={len(body)}>")
        
        # 重新创建请求对象（因为body已经被读取）
        async def receive():
            return {"type": "http.request", "body": body}
        
        request._receive = receive
        
        # 处理请求
        try:
            response = await call_next(request)
        except Exception as e:
            logger.error(f"[ERROR] Request failed: {str(e)}", exc_info=True)
            raise
        
        # 计算处理时间
        process_time = time.time() - start_time
        
        # 读取响应体
        response_body = b""
        async for chunk in response.body_iterator:
            response_body += chunk
        
        # 记录响应信息
        logger.debug(f"[RESPONSE] Status: {response.status_code}")
        logger.debug(f"[RESPONSE] Headers: {redact_for_log(dict(response.headers))}")
        
        # 记录响应体（如果是JSON）
        if response_body:
            try:
                response_json = json.loads(response_body.decode('utf-8'))
                logger.debug(f"[RESPONSE] Body: {json.dumps(redact_for_log(response_json), ensure_ascii=False, indent=2)}")
            except (json.JSONDecodeError, UnicodeDecodeError):
                logger.debug(f"[RESPONSE] Body: <binary or non-json data, length={len(response_body)}>")
        
        logger.debug(f"[RESPONSE] Process time: {process_time:.3f}s")
        logger.debug("=" * 80)
        
        # 重新创建响应对象
        return Response(
            content=response_body,
            status_code=response.status_code,
            headers=dict(response.headers),
            media_type=response.media_type
        )


# 添加debug日志中间件
if settings.DEBUG:
    app.add_middleware(DebugLoggingMiddleware)

# CORS middleware
if settings.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    # Default CORS for development
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Include routers
app.include_router(api_router, prefix="/api/v1")


@app.on_event("startup")
async def startup_event():
    """Validate the runtime and, only in explicit init mode, initialize data."""
    import os

    # 获取启动模式（从 run.py 传递的环境变量）
    startup_mode = os.getenv("STARTUP_MODE", "start")  # 默认为 start
    settings.validate_runtime(startup_mode)

    print("=" * 60)
    print("Starting database startup check...")
    print(f"Environment: {settings.APP_ENV}")
    print(f"Database URL: {settings.safe_database_url}")
    print(f"MinIO: {settings.MINIO_ENDPOINT}/{settings.MINIO_BUCKET_NAME}")
    print(f"Startup Mode: {startup_mode}")

    # Check database type
    db_url_lower = settings.DATABASE_URL.lower()
    if "sqlite" in db_url_lower:
        print("=" * 60)
        print("ERROR: SQLite database detected!")
        print("Mock data initialization requires MySQL.")
        print("Please update config.yaml:")
        print("  database:")
        print("    url: mysql+pymysql://root:password@localhost:3306/echovalley?charset=utf8mb4")
        print("=" * 60)
        return

    if "mysql" in db_url_lower or "mariadb" in db_url_lower:
        print("✓ MySQL database detected")
    else:
        print(f"⚠ Warning: Unknown database type in URL")

    print("=" * 60)

    db = SessionLocal()
    try:
        if startup_mode == "init":
            # Schema/data changes must be an explicit operator action. Normal
            # application startup is deliberately read-only with respect to
            # database structure and seed data.
            # Honor the --no-mock flag (production init creates schema only).
            load_mock = os.getenv("INIT_MOCK_DATA", "true").lower() not in (
                "0", "false", "no", "off",
            )
            init_db(db, load_mock_data=load_mock)
            if load_mock:
                result_message = "Database initialization completed (with mock data)."
            else:
                result_message = "Database schema initialized (no mock data)."
        else:
            db.execute(text("SELECT 1"))
            result_message = "Database connection verified; schema initialization skipped."
        print("=" * 60)
        print(result_message)
        # Always run a drift check, regardless of mode, so operators see
        # model-vs-DB mismatches at startup rather than as 500s in production.
        schema_ok = run_startup_schema_checks(db)
        if not schema_ok:
            print("⚠ Application is starting with an inconsistent schema; some")
            print("  endpoints will return 500. See the drift report above.")
        print("=" * 60)
    except Exception as e:
        print("=" * 60)
        print(f"ERROR: Database initialization failed: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        # Don't raise - allow app to start even if init fails
        # This is useful for production where tables might already exist
    finally:
        db.close()


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to EchoValley API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "environment": settings.APP_ENV,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8001,
        reload=settings.DEBUG,
    )
