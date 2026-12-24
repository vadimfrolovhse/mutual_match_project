import hmac

from fastapi import APIRouter, HTTPException, status

from app.core.config import API_PASSWORD, API_USERNAME, JWT_SECRET
from app.core.security import create_access_token
from app.schemas.auth import LoginRequest, TokenResponse


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=TokenResponse)
def issue_token(payload: LoginRequest) -> TokenResponse:
    if not API_USERNAME or not API_PASSWORD or not JWT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Настройки авторизации не заданы",
        )

    username_is_valid = hmac.compare_digest(payload.username, API_USERNAME)
    password_is_valid = hmac.compare_digest(payload.password, API_PASSWORD)

    if not username_is_valid or not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_in_seconds = create_access_token(API_USERNAME)
    return TokenResponse(
        access_token=token,
        expires_in_seconds=expires_in_seconds,
    )
