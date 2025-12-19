"""FastAPI 의존성 주입 모음"""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.repositories.user_repository import SqlAlchemyUserRepository, UserRepository
from app.services.auth_service import AuthService


async def get_db_session(session: AsyncSession = Depends(get_session)) -> AsyncSession:
    return session


def get_user_repository(session: AsyncSession = Depends(get_db_session)) -> UserRepository:
    return SqlAlchemyUserRepository(session=session)


def get_auth_service(user_repository: UserRepository = Depends(get_user_repository)) -> AuthService:
    return AuthService(user_repository=user_repository)

