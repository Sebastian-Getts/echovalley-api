"""
Storage Service using MinIO
"""
import os
from datetime import datetime, timedelta
from typing import Optional, Tuple
from minio import Minio
from minio.error import S3Error
from urllib.parse import urlparse

from app.core.config import settings


class StorageService:
    """MinIO Storage Service"""

    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE
        )
        # 指定使用的 bucket，默认 "echovalley"，可通过 config.yaml 的 minio.bucket_name 修改
        self.bucket_name = settings.MINIO_BUCKET_NAME
        self._ensure_bucket()

    def _ensure_bucket(self):
        """Ensure the bucket exists, create if not"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name, location=settings.MINIO_REGION)
        except S3Error as e:
            raise Exception(f"Failed to ensure bucket exists: {str(e)}")

    def upload_file(
        self,
        file_data: bytes,
        object_name: str,
        content_type: Optional[str] = None
    ) -> str:
        """
        Upload file to MinIO
        
        Args:
            file_data: File data as bytes
            object_name: Object name (path) in bucket
            content_type: Content type (e.g., 'audio/mpeg' for MP3)
            
        Returns:
            URL of the uploaded file
        """
        try:
            from io import BytesIO
            
            # Determine content type if not provided
            if not content_type:
                if object_name.endswith('.mp3'):
                    content_type = 'audio/mpeg'
                elif object_name.endswith('.wav'):
                    content_type = 'audio/wav'
                elif object_name.endswith('.pcm'):
                    content_type = 'audio/pcm'
                else:
                    content_type = 'application/octet-stream'
            
            # Upload file
            file_stream = BytesIO(file_data)
            self.client.put_object(
                self.bucket_name,
                object_name,
                file_stream,
                length=len(file_data),
                content_type=content_type
            )
            
            # Generate URL
            if settings.MINIO_SECURE:
                protocol = "https"
            else:
                protocol = "http"
            
            url = f"{protocol}://{settings.MINIO_ENDPOINT}/{self.bucket_name}/{object_name}"
            return url
            
        except S3Error as e:
            raise Exception(f"Failed to upload file to MinIO: {str(e)}")

    def delete_file(self, object_name: str) -> None:
        """
        Delete file from MinIO
        
        Args:
            object_name: Object name (path) in bucket
        """
        try:
            self.client.remove_object(self.bucket_name, object_name)
        except S3Error as e:
            raise Exception(f"Failed to delete file from MinIO: {str(e)}")

    def generate_presigned_url(
        self,
        object_name: str,
        expires: timedelta = timedelta(hours=1)
    ) -> str:
        """
        Generate presigned URL for temporary access
        
        Args:
            object_name: Object name (path) in bucket
            expires: Expiration time
            
        Returns:
            Presigned URL
        """
        try:
            url = self.client.presigned_get_object(
                self.bucket_name,
                object_name,
                expires=expires
            )
            return url
        except S3Error as e:
            raise Exception(f"Failed to generate presigned URL: {str(e)}")

    def get_public_base_url(self) -> str:
        """Return the base URL for public object URLs (e.g. http://localhost:9000/echovalley/)"""
        protocol = "https" if settings.MINIO_SECURE else "http"
        return f"{protocol}://{settings.MINIO_ENDPOINT}/{self.bucket_name}/"

    def parse_object_from_public_url(self, url: str) -> Optional[Tuple[str, str]]:
        """
        If url is our MinIO bucket public URL, return (bucket_name, object_name); else None.
        Used to validate proxy requests.
        """
        if not url or not url.strip():
            return None
        base = self.get_public_base_url()
        if not url.startswith(base):
            return None
        object_name = url[len(base):].lstrip("/")
        if not object_name:
            return None
        return (self.bucket_name, object_name)

    def get_object_stream(self, object_name: str):
        """
        Get object from MinIO as a stream (for proxying).
        Returns a stream; caller must close or consume fully.
        """
        return self.client.get_object(self.bucket_name, object_name)
