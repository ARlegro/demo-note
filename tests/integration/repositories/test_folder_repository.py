from __future__ import annotations

from uuid import uuid4

import pytest

from app.models.folder import Folder, FolderStatus
from app.repositories.folder_repository import SqlAlchemyFolderRepository


@pytest.mark.asyncio
async def test_create_and_get_by_id(db_session) -> None:
    repo = SqlAlchemyFolderRepository(session=db_session)
    owner_id = uuid4()

    created = await repo.create(Folder(owner_id=owner_id, name="Root"))
    fetched = await repo.get_by_id(created.folder_id)

    assert fetched is not None
    assert fetched.folder_id == created.folder_id
    assert fetched.owner_id == owner_id
    assert fetched.name == "Root"


@pytest.mark.asyncio
async def test_list_by_owner_returns_only_active(db_session) -> None:
    repo = SqlAlchemyFolderRepository(session=db_session)
    owner_id = uuid4()

    active = await repo.create(Folder(owner_id=owner_id, name="a"))
    trashed = await repo.create(Folder(owner_id=owner_id, name="b"))
    trashed.status = FolderStatus.TRASHED
    await repo.update(trashed)

    folders = await repo.list_by_owner(owner_id)
    assert [f.folder_id for f in folders] == [active.folder_id]


@pytest.mark.asyncio
async def test_list_trashed_by_owner_returns_only_trashed(db_session) -> None:
    repo = SqlAlchemyFolderRepository(session=db_session)
    owner_id = uuid4()

    await repo.create(Folder(owner_id=owner_id, name="a"))
    trashed = await repo.create(Folder(owner_id=owner_id, name="b"))
    trashed.status = FolderStatus.TRASHED
    await repo.update(trashed)

    trashed_folders = await repo.list_trashed_by_owner(owner_id)
    assert [f.folder_id for f in trashed_folders] == [trashed.folder_id]


@pytest.mark.asyncio
async def test_list_all_by_owner_returns_all_statuses(db_session) -> None:
    repo = SqlAlchemyFolderRepository(session=db_session)
    owner_id = uuid4()

    active = await repo.create(Folder(owner_id=owner_id, name="a"))
    trashed = await repo.create(Folder(owner_id=owner_id, name="b"))
    trashed.status = FolderStatus.TRASHED
    await repo.update(trashed)

    all_folders = await repo.list_all_by_owner(owner_id)
    ids = {f.folder_id for f in all_folders}
    assert ids == {active.folder_id, trashed.folder_id}
