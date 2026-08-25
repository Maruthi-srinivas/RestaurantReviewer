from io import BytesIO
from uuid import uuid4

from minio import Minio

from app.core.config import settings

_client: Minio | None = None


def get_minio() -> Minio:
    global _client
    if _client is None:
        _client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=False,
        )
    return _client


def ensure_bucket() -> None:
    client = get_minio()
    found = client.bucket_exists(settings.minio_bucket)
    if not found:
        client.make_bucket(settings.minio_bucket)


def put_bytes(key: str, data: bytes, content_type: str) -> str:
    ensure_bucket()
    get_minio().put_object(
        settings.minio_bucket,
        key,
        BytesIO(data),
        length=len(data),
        content_type=content_type,
    )
    return key


def public_url(key: str | None) -> str | None:
    if not key:
        return None
    return f"/files/{key}"


def unique_key(prefix: str, filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return f"{prefix}/{uuid4().hex}.{ext}"
