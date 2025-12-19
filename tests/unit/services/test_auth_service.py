"""AuthService 유닛 테스트"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.auth_service import (
    AuthService,
    EmailAlreadyRegistered,
    InvalidCredentials,
)
from app.schemas.user import UserCreate


class InMemoryUserRepository(UserRepository):
    def __init__(self) -> None:
        self._by_email: dict[str, User] = {}
        self._by_id: dict[UUID, User] = {}

    async def get_by_email(self, email: str) -> User | None:
        return self._by_email.get(email)

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self._by_id.get(user_id)

    async def create(self, user: User) -> User:
        if user.user_id is None:
            user.user_id = uuid4()
        now = datetime.now(tz=timezone.utc)
        if user.created_at is None:
            user.created_at = now
        user.updated_at = now

        self._by_email[user.email] = user
        self._by_id[user.user_id] = user
        return user


class TestAuthService:
    @pytest.mark.asyncio
    async def test_register_creates_user_and_hashes_password(self) -> None:
        repo = InMemoryUserRepository()
        service = AuthService(user_repository=repo)

        result = await service.register(
            UserCreate(email="test@example.com", password="my-password", name="Tester")
        )

        assert result.user.email == "test@example.com"
        assert result.user.name == "Tester"
        assert result.user.user_id is not None
        assert isinstance(result.user.user_id, UUID)

        created_user = await repo.get_by_email("test@example.com")
        assert created_user is not None
        assert created_user.password_hash != "my-password"
        assert service.verify_password("my-password", created_user.password_hash) is True

        assert isinstance(result.access_token, str)
        assert result.access_token.count(".") == 2

    @pytest.mark.asyncio
    async def test_register_rejects_duplicate_email(self) -> None:
        repo = InMemoryUserRepository()
        service = AuthService(user_repository=repo)

        await service.register(UserCreate(email="test@example.com", password="pw"))

        with pytest.raises(EmailAlreadyRegistered):
            await service.register(UserCreate(email="test@example.com", password="pw2"))

    @pytest.mark.asyncio
    async def test_login_returns_token_for_valid_credentials(self) -> None:
        repo = InMemoryUserRepository()
        service = AuthService(user_repository=repo)

        await service.register(UserCreate(email="test@example.com", password="pw"))

        result = await service.login(email="test@example.com", password="pw")
        assert result.user.email == "test@example.com"
        assert isinstance(result.access_token, str)
        assert result.access_token.count(".") == 2

    @pytest.mark.asyncio
    async def test_login_rejects_unknown_email(self) -> None:
        repo = InMemoryUserRepository()
        service = AuthService(user_repository=repo)

        with pytest.raises(InvalidCredentials):
            await service.login(email="missing@example.com", password="pw")

    @pytest.mark.asyncio
    async def test_login_rejects_wrong_password(self) -> None:
        repo = InMemoryUserRepository()
        service = AuthService(user_repository=repo)

        await service.register(UserCreate(email="test@example.com", password="pw"))

        with pytest.raises(InvalidCredentials):
            await service.login(email="test@example.com", password="wrong")
