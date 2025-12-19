"""인증(Auth) 관련 비즈니스 로직"""

from __future__ import annotations

from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import AuthResponse, UserCreate, UserResponse


class AuthError(Exception):
    """인증 도메인 오류"""


class EmailAlreadyRegistered(AuthError):
    """이미 가입된 이메일"""


class InvalidCredentials(AuthError):
    """인증 실패(이메일/비밀번호 불일치)"""


class AuthService:
    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repository = user_repository

    async def register(self, payload: UserCreate) -> AuthResponse:
        existing_user = await self._user_repository.get_by_email(str(payload.email))
        if existing_user is not None:
            raise EmailAlreadyRegistered

        user = User(
            email=str(payload.email),
            password_hash=get_password_hash(payload.password),
            name=payload.name,
        )
        user = await self._user_repository.create(user)
        token = create_access_token({"sub": str(user.user_id)})
        return AuthResponse(
            access_token=token,
            token_type="bearer",
            user=UserResponse.model_validate(user),
        )

    async def login(self, email: str, password: str) -> AuthResponse:
        user = await self._user_repository.get_by_email(email)
        if user is None:
            raise InvalidCredentials

        if not verify_password(password, user.password_hash):
            raise InvalidCredentials

        token = create_access_token({"sub": str(user.user_id)})
        return AuthResponse(
            access_token=token,
            token_type="bearer",
            user=UserResponse.model_validate(user),
        )

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return verify_password(plain_password, hashed_password)
