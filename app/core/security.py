from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status
from jwt import InvalidTokenError

from app.core.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET,
)


def create_access_token(user_id: str) -> tuple[str, int]:
    if not JWT_SECRET:
        raise RuntimeError("JWT_SECRET не задан в .env")

    expires_in_seconds = ACCESS_TOKEN_EXPIRE_MINUTES * 60
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=expires_in_seconds
    )

    token = jwt.encode(
        {"sub": user_id, "exp": expires_at},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return token, expires_in_seconds


def get_user_id_from_token(token: str) -> str:
    if not JWT_SECRET:
        raise RuntimeError("JWT_SECRET не задан в .env")

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        user_id = payload.get("sub")
        if not user_id:
            raise InvalidTokenError("В токене отсутствует идентификатор")
        return str(user_id)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный или просроченный токен",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
