"""Pluggable file storage: local filesystem or S3-compatible."""

import os
import secrets
from pathlib import Path

from config import settings


def _nanoid(size: int = 12) -> str:
    return secrets.token_hex(size // 2 + 1)[:size]


def _ext(filename: str) -> str:
    """Extract safe file extension."""
    _, dot, ext = filename.rpartition(".")
    if dot and ext.isalnum():
        return f".{ext}"
    return ""


class LocalStorage:
    type = "local"

    def __init__(self, base_dir: str | None = None):
        self.uploads_dir = Path(
            base_dir or os.path.join(os.path.dirname(__file__), "..", "public", "uploads")
        )
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    async def upload(self, data: bytes, filename: str, content_type: str) -> str:
        ext = _ext(filename)
        name = f"{_nanoid()}{ext}"
        filepath = self.uploads_dir / name
        filepath.write_bytes(data)
        return f"/uploads/{name}"


class S3Storage:
    type = "s3"

    def __init__(self):
        import boto3

        self.bucket = settings.s3_bucket
        self.public_base = settings.s3_public_base_url.rstrip("/")
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
        )

    async def upload(self, data: bytes, filename: str, content_type: str) -> str:
        ext = _ext(filename)
        key = f"recipes/{_nanoid()}{ext}"
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        return f"{self.public_base}/{key}"


def create_storage():
    """Factory – returns S3Storage when configured, else LocalStorage."""
    if settings.s3_configured:
        return S3Storage()
    return LocalStorage()
