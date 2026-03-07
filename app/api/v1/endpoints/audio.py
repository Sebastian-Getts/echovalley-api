"""
音频代理：用于管理端同源播放 MinIO 音频，避免跨域
"""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.services.storage_service import StorageService

router = APIRouter()


def _stream_minio_object(storage: StorageService, bucket_name: str, object_name: str):
    """Generator: stream MinIO object in chunks; closes response when done."""
    response = storage.client.get_object(bucket_name, object_name)
    try:
        while True:
            chunk = response.read(32 * 1024)
            if not chunk:
                break
            yield chunk
    finally:
        response.close()


@router.get("/proxy")
async def proxy_audio(
    url: str = Query(..., description="MinIO 音频完整 URL（仅允许本服务配置的 MinIO 地址）"),
    current_username: str = Depends(get_current_user),
):
    """
    代理 MinIO 音频流，供管理端同源播放，解决跨域无法播放问题。
    仅允许代理本服务配置的 MinIO bucket 下的对象。
    """
    storage = StorageService()
    parsed = storage.parse_object_from_public_url(url)
    if not parsed:
        return StreamingResponse(
            iter([]),
            status_code=403,
            media_type="text/plain",
        )
    bucket_name, object_name = parsed
    try:
        ext = object_name.rsplit(".", 1)[-1].lower() if "." in object_name else ""
        media_type = "application/octet-stream"
        if ext == "mp3":
            media_type = "audio/mpeg"
        elif ext == "wav":
            media_type = "audio/wav"
        elif ext == "pcm":
            media_type = "audio/pcm"
        return StreamingResponse(
            _stream_minio_object(storage, bucket_name, object_name),
            media_type=media_type,
            headers={"Cache-Control": "public, max-age=3600"},
        )
    except Exception:
        return StreamingResponse(
            iter([]),
            status_code=404,
            media_type="text/plain",
        )
