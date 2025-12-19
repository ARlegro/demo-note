from __future__ import annotations

from uuid import uuid4

import pytest

from app.models.note import Note, NoteStatus
from app.repositories.note_repository import SqlAlchemyNoteRepository


@pytest.mark.asyncio
async def test_create_and_get_by_id(db_session) -> None:
    repo = SqlAlchemyNoteRepository(session=db_session)
    owner_id = uuid4()

    created = await repo.create(Note(owner_id=owner_id, title="t"))

    fetched = await repo.get_by_id(created.note_id)
    assert fetched is not None
    assert fetched.note_id == created.note_id
    assert fetched.owner_id == owner_id
    assert fetched.title == "t"


@pytest.mark.asyncio
async def test_list_by_owner_returns_only_active(db_session) -> None:
    repo = SqlAlchemyNoteRepository(session=db_session)
    owner_id = uuid4()

    active = await repo.create(Note(owner_id=owner_id, title="a"))
    trashed = await repo.create(Note(owner_id=owner_id, title="b"))
    trashed.status = NoteStatus.TRASHED
    await repo.update(trashed)

    notes = await repo.list_by_owner(owner_id)
    assert [n.note_id for n in notes] == [active.note_id]


@pytest.mark.asyncio
async def test_list_trashed_by_owner_returns_only_trashed(db_session) -> None:
    repo = SqlAlchemyNoteRepository(session=db_session)
    owner_id = uuid4()

    active = await repo.create(Note(owner_id=owner_id, title="a"))
    trashed = await repo.create(Note(owner_id=owner_id, title="b"))
    trashed.status = NoteStatus.TRASHED
    await repo.update(trashed)

    trashed_notes = await repo.list_trashed_by_owner(owner_id)
    assert [n.note_id for n in trashed_notes] == [trashed.note_id]


@pytest.mark.asyncio
async def test_update_persists_changes(db_session) -> None:
    repo = SqlAlchemyNoteRepository(session=db_session)
    owner_id = uuid4()

    note = await repo.create(Note(owner_id=owner_id, title="old"))
    note.title = "new"
    await repo.update(note)

    fetched = await repo.get_by_id(note.note_id)
    assert fetched is not None
    assert fetched.title == "new"


@pytest.mark.asyncio
async def test_delete_removes_row(db_session) -> None:
    repo = SqlAlchemyNoteRepository(session=db_session)
    owner_id = uuid4()

    created = await repo.create(Note(owner_id=owner_id, title="t"))
    await repo.delete(created)

    fetched = await repo.get_by_id(created.note_id)
    assert fetched is None


@pytest.mark.asyncio
async def test_list_by_folder_ids_returns_matching_rows(db_session) -> None:
    repo = SqlAlchemyNoteRepository(session=db_session)
    owner_id = uuid4()
    folder1 = uuid4()
    folder2 = uuid4()

    n1 = await repo.create(Note(owner_id=owner_id, folder_id=folder1, title="a"))
    await repo.create(Note(owner_id=owner_id, folder_id=folder2, title="b"))

    notes = await repo.list_by_folder_ids(owner_id=owner_id, folder_ids={folder1})
    assert [n.note_id for n in notes] == [n1.note_id]
