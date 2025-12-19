"""FolderRepository 정의 및 구현"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.folder import Folder, FolderStatus


class FolderRepository:
    async def get_by_id(self, folder_id: UUID) -> Folder | None:
        raise NotImplementedError

    async def list_by_owner(self, owner_id: UUID) -> list[Folder]:
        raise NotImplementedError

    async def list_all_by_owner(self, owner_id: UUID) -> list[Folder]:
        raise NotImplementedError

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Folder]:
        raise NotImplementedError

    async def create(self, folder: Folder) -> Folder:
        raise NotImplementedError

    async def update(self, folder: Folder) -> Folder:
        raise NotImplementedError

    async def delete(self, folder: Folder) -> None:
        raise NotImplementedError


class SqlAlchemyFolderRepository(FolderRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, folder_id: UUID) -> Folder | None:
        result = await self._session.execute(select(Folder).where(Folder.folder_id == folder_id))
        return result.scalar_one_or_none()

    async def list_by_owner(self, owner_id: UUID) -> list[Folder]:
        result = await self._session.execute(
            select(Folder).where(Folder.owner_id == owner_id, Folder.status == FolderStatus.ACTIVE)
        )
        return list(result.scalars().all())

    async def list_all_by_owner(self, owner_id: UUID) -> list[Folder]:
        result = await self._session.execute(select(Folder).where(Folder.owner_id == owner_id))
        return list(result.scalars().all())

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Folder]:
        result = await self._session.execute(
            select(Folder).where(Folder.owner_id == owner_id, Folder.status == FolderStatus.TRASHED)
        )
        return list(result.scalars().all())

    async def create(self, folder: Folder) -> Folder:
        self._session.add(folder)
        await self._session.commit()
        await self._session.refresh(folder)
        return folder

    async def update(self, folder: Folder) -> Folder:
        self._session.add(folder)
        await self._session.commit()
        await self._session.refresh(folder)
        return folder

    async def delete(self, folder: Folder) -> None:
        await self._session.delete(folder)
        await self._session.commit()
