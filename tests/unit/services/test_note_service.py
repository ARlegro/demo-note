"""NoteService 유닛 테스트"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from app.models.note import Note, NoteStatus
from app.models.folder import Folder
from app.services.note_service import NoteNotFound, NoteService, PermissionDenied
from app.schemas.note import NoteCreate, NoteUpdate


class InMemoryNoteRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, Note] = {}

    async def get_by_id(self, note_id: UUID) -> Note | None:
        return self._by_id.get(note_id)

    async def list_by_owner(self, owner_id: UUID) -> list[Note]:
        return [n for n in self._by_id.values() if n.owner_id == owner_id and n.status == NoteStatus.ACTIVE]

    async def create(self, note: Note) -> Note:
        if note.note_id is None:
            note.note_id = uuid4()
        now = datetime.now(tz=timezone.utc)
        if note.created_at is None:
            note.created_at = now
        note.updated_at = now
        self._by_id[note.note_id] = note
        return note

    async def update(self, note: Note) -> Note:
        now = datetime.now(tz=timezone.utc)
        note.updated_at = now
        self._by_id[note.note_id] = note
        return note


class InMemoryFolderRepository:
    async def get_by_id(self, folder_id: UUID) -> Folder | None:
        return None


class TestNoteService:
    @pytest.mark.asyncio
    async def test_create_note_sets_defaults(self) -> None:
        repo = InMemoryNoteRepository()
        service = NoteService(note_repository=repo, folder_repository=InMemoryFolderRepository())
        owner_id = uuid4()

        note = await service.create_note(owner_id=owner_id, payload=NoteCreate())

        assert note.owner_id == owner_id
        assert note.title == ""
        assert note.content_markdown == ""
        assert note.tags == []
        assert note.status == NoteStatus.ACTIVE
        assert note.version == 1
        assert note.cursor_pos == 0
        assert note.note_id is not None

    @pytest.mark.asyncio
    async def test_get_note_requires_owner(self) -> None:
        repo = InMemoryNoteRepository()
        service = NoteService(note_repository=repo, folder_repository=InMemoryFolderRepository())

        owner_id = uuid4()
        other_id = uuid4()
        created = await service.create_note(owner_id=owner_id, payload=NoteCreate(title="t"))

        with pytest.raises(PermissionDenied):
            await service.get_note(owner_id=other_id, note_id=created.note_id)

    @pytest.mark.asyncio
    async def test_get_note_raises_when_missing(self) -> None:
        repo = InMemoryNoteRepository()
        service = NoteService(note_repository=repo, folder_repository=InMemoryFolderRepository())

        with pytest.raises(NoteNotFound):
            await service.get_note(owner_id=uuid4(), note_id=uuid4())

    @pytest.mark.asyncio
    async def test_update_note_changes_fields_and_increments_version(self) -> None:
        repo = InMemoryNoteRepository()
        service = NoteService(note_repository=repo, folder_repository=InMemoryFolderRepository())
        owner_id = uuid4()

        created = await service.create_note(
            owner_id=owner_id, payload=NoteCreate(title="old", content_markdown="a")
        )
        updated = await service.update_note(
            owner_id=owner_id,
            note_id=created.note_id,
            payload=NoteUpdate(
                title="new",
                content_markdown="b",
                tags=["x"],
                cursor_pos=5,
            ),
        )

        assert updated.title == "new"
        assert updated.content_markdown == "b"
        assert updated.tags == ["x"]
        assert updated.cursor_pos == 5
        assert updated.version == created.version + 1

    @pytest.mark.asyncio
    async def test_list_notes_returns_only_active(self) -> None:
        repo = InMemoryNoteRepository()
        service = NoteService(note_repository=repo, folder_repository=InMemoryFolderRepository())
        owner_id = uuid4()

        active = await service.create_note(owner_id=owner_id, payload=NoteCreate(title="a"))
        trashed = await service.create_note(owner_id=owner_id, payload=NoteCreate(title="b"))
        entity = await repo.get_by_id(trashed.note_id)
        assert entity is not None
        entity.status = NoteStatus.TRASHED
        await repo.update(entity)

        notes = await service.list_notes(owner_id=owner_id)
        assert [n.note_id for n in notes] == [active.note_id]
