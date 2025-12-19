"""노트 API 통합 테스트"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.dependencies import get_folder_repository, get_note_repository, get_user_repository
from app.main import app
from app.models.folder import Folder, FolderStatus
from app.models.note import Note, NoteStatus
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


class InMemoryNoteRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, Note] = {}

    async def get_by_id(self, note_id: UUID) -> Note | None:
        return self._by_id.get(note_id)

    async def list_by_owner(self, owner_id: UUID) -> list[Note]:
        return [
            n
            for n in self._by_id.values()
            if n.owner_id == owner_id and n.status == NoteStatus.ACTIVE
        ]

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Note]:
        return [
            n
            for n in self._by_id.values()
            if n.owner_id == owner_id and n.status == NoteStatus.TRASHED
        ]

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

    async def delete(self, note: Note) -> None:
        self._by_id.pop(note.note_id, None)


class InMemoryFolderRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, Folder] = {}

    async def get_by_id(self, folder_id: UUID) -> Folder | None:
        return self._by_id.get(folder_id)

    async def list_by_owner(self, owner_id: UUID) -> list[Folder]:
        return [
            f
            for f in self._by_id.values()
            if f.owner_id == owner_id and f.status == FolderStatus.ACTIVE
        ]

    async def list_all_by_owner(self, owner_id: UUID) -> list[Folder]:
        return [f for f in self._by_id.values() if f.owner_id == owner_id]

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Folder]:
        return [
            f
            for f in self._by_id.values()
            if f.owner_id == owner_id and f.status == FolderStatus.TRASHED
        ]

    async def create(self, folder: Folder) -> Folder:
        if folder.folder_id is None:
            folder.folder_id = uuid4()
        now = datetime.now(tz=timezone.utc)
        if folder.created_at is None:
            folder.created_at = now
        folder.updated_at = now
        self._by_id[folder.folder_id] = folder
        return folder

    async def update(self, folder: Folder) -> Folder:
        now = datetime.now(tz=timezone.utc)
        folder.updated_at = now
        self._by_id[folder.folder_id] = folder
        return folder

    async def delete(self, folder: Folder) -> None:
        self._by_id.pop(folder.folder_id, None)


@pytest.mark.asyncio
async def test_create_and_get_note() -> None:
    user_repo = InMemoryUserRepository()
    note_repo = InMemoryNoteRepository()
    folder_repo = InMemoryFolderRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "note@example.com", "password": "pw", "name": "N"},
        )
        token = register_res.json()["access_token"]

        create_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t", "content_markdown": "c", "tags": ["a"], "cursor_pos": 2},
        )
        assert create_res.status_code == 201
        created = create_res.json()
        note_id = UUID(created["note_id"])
        assert created["title"] == "t"
        assert created["content_markdown"] == "c"
        assert created["tags"] == ["a"]
        assert created["cursor_pos"] == 2

        get_res = await client.get(
            f"/api/v1/notes/{note_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert get_res.status_code == 200
        fetched = get_res.json()
        assert UUID(fetched["note_id"]) == note_id
        assert fetched["title"] == "t"

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_notes_requires_authentication() -> None:
    user_repo = InMemoryUserRepository()
    note_repo = InMemoryNoteRepository()
    folder_repo = InMemoryFolderRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post("/api/v1/notes", json={"title": "t"})
        assert res.status_code == 401

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_update_and_trash_note_flow() -> None:
    user_repo = InMemoryUserRepository()
    note_repo = InMemoryNoteRepository()
    folder_repo = InMemoryFolderRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "flow@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        c1 = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "a"},
        )
        c2 = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "b"},
        )
        note1_id = UUID(c1.json()["note_id"])
        note2_id = UUID(c2.json()["note_id"])

        list_res = await client.get(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert list_res.status_code == 200
        ids = [UUID(n["note_id"]) for n in list_res.json()]
        assert set(ids) == {note1_id, note2_id}

        patch_res = await client.patch(
            f"/api/v1/notes/{note1_id}",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "a2", "tags": ["x"]},
        )
        assert patch_res.status_code == 200
        patched = patch_res.json()
        assert patched["title"] == "a2"
        assert patched["tags"] == ["x"]
        assert patched["version"] == 2

        delete_res = await client.delete(
            f"/api/v1/notes/{note1_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert delete_res.status_code == 204

        after_list = await client.get(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
        )
        ids2 = [UUID(n["note_id"]) for n in after_list.json()]
        assert ids2 == [note2_id]

        after_get = await client.get(
            f"/api/v1/notes/{note1_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert after_get.status_code == 404

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_trash_list_restore_and_permanent_delete_flow() -> None:
    user_repo = InMemoryUserRepository()
    note_repo = InMemoryNoteRepository()
    folder_repo = InMemoryFolderRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "trash@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        created = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(created.json()["note_id"])

        delete_res = await client.delete(
            f"/api/v1/notes/{note_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert delete_res.status_code == 204

        trash_res = await client.get(
            "/api/v1/notes/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert trash_res.status_code == 200
        assert [UUID(n["note_id"]) for n in trash_res.json()] == [note_id]

        restore_res = await client.post(
            f"/api/v1/notes/{note_id}/restore",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert restore_res.status_code == 200
        assert UUID(restore_res.json()["note_id"]) == note_id

        after_trash = await client.get(
            "/api/v1/notes/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert after_trash.status_code == 200
        assert after_trash.json() == []

        # 다시 휴지통으로 보내고 영구 삭제
        await client.delete(
            f"/api/v1/notes/{note_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        permanent_res = await client.delete(
            f"/api/v1/notes/{note_id}/permanent",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert permanent_res.status_code == 204

        get_res = await client.get(
            f"/api/v1/notes/{note_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert get_res.status_code == 404

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_note_rejects_missing_folder() -> None:
    user_repo = InMemoryUserRepository()
    note_repo = InMemoryNoteRepository()
    folder_repo = InMemoryFolderRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "badfolder@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t", "folder_id": str(uuid4())},
        )
        assert res.status_code == 404

    app.dependency_overrides.clear()
