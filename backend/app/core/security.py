from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import bcrypt
import jwt

from app.core.config import settings

ALGORITHM = "HS256"
ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def _encode(payload: dict[str, Any], minutes: int | None = None, days: int | None = None) -> str:
    now = datetime.now(timezone.utc)
    if minutes is not None:
        exp = now + timedelta(minutes=minutes)
    else:
        exp = now + timedelta(days=days or 7)
    payload = {**payload, "iat": now, "exp": exp}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def create_access_token(user_id: UUID, restaurant_id: UUID) -> str:
    return _encode(
        {"sub": str(user_id), "restaurant_id": str(restaurant_id), "typ": "access"},
        minutes=settings.access_token_minutes,
    )


def create_refresh_token(user_id: UUID, restaurant_id: UUID) -> str:
    return _encode(
        {"sub": str(user_id), "restaurant_id": str(restaurant_id), "typ": "refresh"},
        days=settings.refresh_token_days,
    )


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
