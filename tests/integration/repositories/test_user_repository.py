from __future__ import annotations

from uuid import uuid4

import pytest

from app.models.user import User
from app.repositories.user_repository import SqlAlchemyUserRepository


@pytest.mark.asyncio
async def test_create_and_get_by_email(db_session) -> None:
    repo = SqlAlchemyUserRepository(session=db_session)

    created = await repo.create(User(email="db@example.com", password_hash="hash"))
    fetched = await repo.get_by_email("db@example.com")

    assert fetched is not None
    assert fetched.user_id == created.user_id
    assert fetched.email == "db@example.com"


@pytest.mark.asyncio
async def test_get_by_id(db_session) -> None:
    repo = SqlAlchemyUserRepository(session=db_session)

    created = await repo.create(User(email="id@example.com", password_hash="hash"))
    fetched = await repo.get_by_id(created.user_id)

    assert fetched is not None
    assert fetched.user_id == created.user_id
    assert fetched.email == "id@example.com"

