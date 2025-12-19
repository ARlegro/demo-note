"""노트(Note) 관련 비즈니스 로직"""

from __future__ import annotations

from uuid import UUID

from app.models.note import Note, NoteStatus
from app.models.folder import FolderStatus
from app.repositories.folder_repository import FolderRepository
from app.repositories.note_repository import NoteRepository
from app.schemas.note import NoteCreate, NoteResponse, NoteUpdate


class NoteError(Exception):
    """노트 도메인 오류"""


class NoteNotFound(NoteError):
    """노트를 찾을 수 없음"""


class NoteFolderNotFound(NoteError):
    """노트가 참조하는 폴더를 찾을 수 없음/접근 불가"""


class PermissionDenied(NoteError):
    """권한 없음"""


class NoteService:
    def __init__(self, note_repository: NoteRepository, folder_repository: FolderRepository) -> None:
        self._note_repository = note_repository
        self._folder_repository = folder_repository

    async def _get_note_entity(self, owner_id: UUID, note_id: UUID) -> Note:
        note = await self._note_repository.get_by_id(note_id)
        if note is None:
            raise NoteNotFound
        if note.owner_id != owner_id:
            raise PermissionDenied
        return note

    def _to_response(self, note: Note) -> NoteResponse:
        return NoteResponse.model_validate(note)

    async def create_note(self, owner_id: UUID, payload: NoteCreate) -> NoteResponse:
        if payload.folder_id is not None:
            folder = await self._folder_repository.get_by_id(payload.folder_id)
            if folder is None or folder.owner_id != owner_id or folder.status != FolderStatus.ACTIVE:
                raise NoteFolderNotFound

        note = Note(
            owner_id=owner_id,
            folder_id=payload.folder_id,
            title=payload.title,
            content_markdown=payload.content_markdown,
            tags=list(payload.tags),
            cursor_pos=payload.cursor_pos,
        )
        created = await self._note_repository.create(note)
        return self._to_response(created)

    async def get_note(self, owner_id: UUID, note_id: UUID) -> NoteResponse:
        note = await self._get_note_entity(owner_id=owner_id, note_id=note_id)
        if note.status != NoteStatus.ACTIVE:
            raise NoteNotFound
        return self._to_response(note)

    async def list_notes(self, owner_id: UUID) -> list[NoteResponse]:
        notes = await self._note_repository.list_by_owner(owner_id)
        return [self._to_response(n) for n in notes]

    async def list_trashed_notes(self, owner_id: UUID) -> list[NoteResponse]:
        notes = await self._note_repository.list_trashed_by_owner(owner_id)
        return [self._to_response(n) for n in notes]

    async def update_note(
        self,
        owner_id: UUID,
        note_id: UUID,
        payload: NoteUpdate,
    ) -> NoteResponse:
        note = await self._get_note_entity(owner_id=owner_id, note_id=note_id)
        if note.status != NoteStatus.ACTIVE:
            raise NoteNotFound

        if payload.folder_id is not None:
            folder = await self._folder_repository.get_by_id(payload.folder_id)
            if folder is None or folder.owner_id != owner_id or folder.status != FolderStatus.ACTIVE:
                raise NoteFolderNotFound
            note.folder_id = payload.folder_id
        if payload.title is not None:
            note.title = payload.title
        if payload.content_markdown is not None:
            note.content_markdown = payload.content_markdown
        if payload.tags is not None:
            note.tags = list(payload.tags)
        if payload.cursor_pos is not None:
            note.cursor_pos = payload.cursor_pos

        note.version += 1
        updated = await self._note_repository.update(note)
        return self._to_response(updated)

    async def trash_note(self, owner_id: UUID, note_id: UUID) -> None:
        note = await self._get_note_entity(owner_id=owner_id, note_id=note_id)
        if note.status != NoteStatus.ACTIVE:
            raise NoteNotFound
        note.status = NoteStatus.TRASHED
        await self._note_repository.update(note)

    async def restore_note(self, owner_id: UUID, note_id: UUID) -> NoteResponse:
        note = await self._get_note_entity(owner_id=owner_id, note_id=note_id)
        if note.status != NoteStatus.TRASHED:
            raise NoteNotFound

        note.status = NoteStatus.ACTIVE
        restored = await self._note_repository.update(note)
        return self._to_response(restored)

    async def permanent_delete_note(self, owner_id: UUID, note_id: UUID) -> None:
        note = await self._get_note_entity(owner_id=owner_id, note_id=note_id)
        await self._note_repository.delete(note)
