"""FastAPI 의존성 주입 모음"""

from __future__ import annotations

from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import verify_token
from app.models.user import User
from app.repositories.folder_repository import FolderRepository, SqlAlchemyFolderRepository
from app.repositories.note_repository import NoteRepository, SqlAlchemyNoteRepository
from app.repositories.share_link_repository import ShareLinkRepository, SqlAlchemyShareLinkRepository
from app.repositories.user_repository import SqlAlchemyUserRepository, UserRepository
from app.services.auth_service import AuthService
from app.services.folder_service import FolderService
from app.services.note_service import NoteService
from app.services.share_link_service import ShareLinkService

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_db_session(session: AsyncSession = Depends(get_session)) -> AsyncSession:
    return session


def get_user_repository(
    session: AsyncSession = Depends(get_db_session),
) -> UserRepository:
    return SqlAlchemyUserRepository(session=session)


def get_auth_service(
    user_repository: UserRepository = Depends(get_user_repository),
) -> AuthService:
    return AuthService(user_repository=user_repository)


def get_note_repository(
    session: AsyncSession = Depends(get_db_session),
) -> NoteRepository:
    return SqlAlchemyNoteRepository(session=session)


def get_folder_repository(
    session: AsyncSession = Depends(get_db_session),
) -> FolderRepository:
    return SqlAlchemyFolderRepository(session=session)


def get_folder_service(
    folder_repository: FolderRepository = Depends(get_folder_repository),
    note_repository: NoteRepository = Depends(get_note_repository),
) -> FolderService:
    return FolderService(folder_repository=folder_repository, note_repository=note_repository)


def get_note_service(
    note_repository: NoteRepository = Depends(get_note_repository),
    folder_repository: FolderRepository = Depends(get_folder_repository),
) -> NoteService:
    return NoteService(note_repository=note_repository, folder_repository=folder_repository)


def get_share_link_repository(
    session: AsyncSession = Depends(get_db_session),
) -> ShareLinkRepository:
    return SqlAlchemyShareLinkRepository(session=session)


def get_share_link_service(
    share_link_repository: ShareLinkRepository = Depends(get_share_link_repository),
    note_repository: NoteRepository = Depends(get_note_repository),
    folder_repository: FolderRepository = Depends(get_folder_repository),
) -> ShareLinkService:
    return ShareLinkService(
        share_link_repository=share_link_repository,
        note_repository=note_repository,
        folder_repository=folder_repository,
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    user_repository: UserRepository = Depends(get_user_repository),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="인증이 필요합니다."
        )

    payload = verify_token(credentials.credentials)
    sub = payload.get("sub")
    try:
        user_id = UUID(sub)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="유효하지 않은 토큰입니다."
        ) from e

    user = await user_repository.get_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="유효하지 않은 토큰입니다."
        )
    return user
