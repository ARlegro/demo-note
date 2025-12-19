"""인증 API 통합 테스트"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.core.dependencies import get_user_repository
from app.models.user import User


class InMemoryUserRepository:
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


@pytest.mark.asyncio
async def test_register_then_login_success() -> None:
    repo = InMemoryUserRepository()
    app.dependency_overrides[get_user_repository] = lambda: repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "test@example.com", "password": "pw", "name": "Tester"},
        )
        assert register_res.status_code == 201
        body = register_res.json()
        assert body["token_type"] == "bearer"
        assert body["access_token"].count(".") == 2
        assert body["user"]["email"] == "test@example.com"
        UUID(body["user"]["user_id"])

        login_res = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "pw"},
        )
        assert login_res.status_code == 200
        login_body = login_res.json()
        assert login_body["token_type"] == "bearer"
        assert login_body["access_token"].count(".") == 2
        assert login_body["user"]["email"] == "test@example.com"

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_400() -> None:
    repo = InMemoryUserRepository()
    app.dependency_overrides[get_user_repository] = lambda: repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post("/api/v1/auth/register", json={"email": "test@example.com", "password": "pw"})
        res = await client.post("/api/v1/auth/register", json={"email": "test@example.com", "password": "pw2"})
        assert res.status_code == 400

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_login_invalid_credentials_returns_401() -> None:
    repo = InMemoryUserRepository()
    app.dependency_overrides[get_user_repository] = lambda: repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post("/api/v1/auth/login", json={"email": "missing@example.com", "password": "pw"})
        assert res.status_code == 401

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_me_returns_current_user() -> None:
    repo = InMemoryUserRepository()
    app.dependency_overrides[get_user_repository] = lambda: repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "me@example.com", "password": "pw", "name": "Me"},
        )
        token = register_res.json()["access_token"]

        me_res = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_res.status_code == 200
        body = me_res.json()
        assert body["email"] == "me@example.com"
        UUID(body["user_id"])

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_me_requires_authentication() -> None:
    repo = InMemoryUserRepository()
    app.dependency_overrides[get_user_repository] = lambda: repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/auth/me")
        assert res.status_code == 401

    app.dependency_overrides.clear()
