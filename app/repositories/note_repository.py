"""NoteRepository 정의 및 구현"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.note import Note, NoteStatus


class NoteRepository:
    """Note 관련 DB 접근 인터페이스"""

    async def get_by_id(self, note_id: UUID) -> Note | None:
        raise NotImplementedError

    async def list_by_owner(self, owner_id: UUID) -> list[Note]:
        raise NotImplementedError

    async def list_by_folder_ids(self, owner_id: UUID, folder_ids: set[UUID]) -> list[Note]:
        raise NotImplementedError

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Note]:
        raise NotImplementedError

    async def create(self, note: Note) -> Note:
        raise NotImplementedError

    async def update(self, note: Note) -> Note:
        raise NotImplementedError

    async def delete(self, note: Note) -> None:
        raise NotImplementedError


class SqlAlchemyNoteRepository(NoteRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, note_id: UUID) -> Note | None:
        result = await self._session.execute(select(Note).where(Note.note_id == note_id))
        return result.scalar_one_or_none()

    async def list_by_owner(self, owner_id: UUID) -> list[Note]:
        result = await self._session.execute(
            select(Note).where(Note.owner_id == owner_id, Note.status == NoteStatus.ACTIVE)
        )
        return list(result.scalars().all())

    async def list_by_folder_ids(self, owner_id: UUID, folder_ids: set[UUID]) -> list[Note]:
        if not folder_ids:
            return []
        result = await self._session.execute(
            select(Note).where(Note.owner_id == owner_id, Note.folder_id.in_(folder_ids))
        )
        return list(result.scalars().all())

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Note]:
        result = await self._session.execute(
            select(Note).where(Note.owner_id == owner_id, Note.status == NoteStatus.TRASHED)
        )
        return list(result.scalars().all())

    async def create(self, note: Note) -> Note:
        self._session.add(note)
        await self._session.commit()
        await self._session.refresh(note)
        return note

    async def update(self, note: Note) -> Note:
        self._session.add(note)
        await self._session.commit()
        await self._session.refresh(note)
        return note

    async def delete(self, note: Note) -> None:
        await self._session.delete(note)
        await self._session.commit()
