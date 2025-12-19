"""폴더 API 통합 테스트"""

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

    async def list_by_folder_ids(self, owner_id: UUID, folder_ids: set[UUID]) -> list[Note]:
        return [
            n
            for n in self._by_id.values()
            if n.owner_id == owner_id and n.folder_id in folder_ids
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


@pytest.mark.asyncio
async def test_create_list_get_update_delete_folder_flow() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "folder@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        root_res = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root"},
        )
        assert root_res.status_code == 201
        root = root_res.json()
        root_id = UUID(root["folder_id"])
        assert root["name"] == "Root"
        assert root["parent_id"] is None
        assert root["depth"] == 0

        child_res = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Child", "parent_id": str(root_id)},
        )
        assert child_res.status_code == 201
        child = child_res.json()
        child_id = UUID(child["folder_id"])
        assert child["parent_id"] == str(root_id)
        assert child["depth"] == 1

        list_res = await client.get(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert list_res.status_code == 200
        ids = {UUID(f["folder_id"]) for f in list_res.json()}
        assert ids == {root_id, child_id}

        get_res = await client.get(
            f"/api/v1/folders/{child_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert get_res.status_code == 200
        assert UUID(get_res.json()["folder_id"]) == child_id

        patch_res = await client.patch(
            f"/api/v1/folders/{child_id}",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Renamed"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["name"] == "Renamed"

        delete_res = await client.delete(
            f"/api/v1/folders/{child_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert delete_res.status_code == 204

        after_get = await client.get(
            f"/api/v1/folders/{child_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert after_get.status_code == 404

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_folder_rejects_depth_over_10() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "depth@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        parent_id: str | None = None
        for i in range(11):
            res = await client.post(
                "/api/v1/folders",
                headers={"Authorization": f"Bearer {token}"},
                json={"name": f"lvl{i}", "parent_id": parent_id},
            )
            if i < 10:
                assert res.status_code == 201
                parent_id = res.json()["folder_id"]
            else:
                assert res.status_code == 400

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_folder_tree_returns_hierarchy() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "tree@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        root1 = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root1"},
        )
        root1_id = UUID(root1.json()["folder_id"])

        child1 = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Child1", "parent_id": str(root1_id)},
        )
        child1_id = UUID(child1.json()["folder_id"])

        await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Grand", "parent_id": str(child1_id)},
        )

        await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root2"},
        )

        tree_res = await client.get(
            "/api/v1/folders/tree",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert tree_res.status_code == 200
        tree = tree_res.json()
        assert isinstance(tree, list)
        assert len(tree) == 2

        root_ids = {UUID(n["folder_id"]) for n in tree}
        assert root1_id in root_ids

        root1_node = next(n for n in tree if n["folder_id"] == str(root1_id))
        assert root1_node["depth"] == 0
        assert len(root1_node["children"]) == 1
        assert root1_node["children"][0]["folder_id"] == str(child1_id)
        assert root1_node["children"][0]["depth"] == 1
        assert len(root1_node["children"][0]["children"]) == 1

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_move_folder_updates_parent_and_depth_and_prevents_cycles() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "move@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        root1 = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root1"},
        )
        root1_id = UUID(root1.json()["folder_id"])

        root2 = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root2"},
        )
        root2_id = UUID(root2.json()["folder_id"])

        child = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Child", "parent_id": str(root1_id)},
        )
        child_id = UUID(child.json()["folder_id"])

        moved = await client.post(
            f"/api/v1/folders/{child_id}/move",
            headers={"Authorization": f"Bearer {token}"},
            json={"parent_id": str(root2_id)},
        )
        assert moved.status_code == 200
        assert moved.json()["parent_id"] == str(root2_id)
        assert moved.json()["depth"] == 1

        grand = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Grand", "parent_id": str(child_id)},
        )
        grand_id = UUID(grand.json()["folder_id"])

        # cycle: root2를 손자 밑으로 이동 시도(손자 -> 부모(child) -> 부모(root2?) 아님)
        cycle = await client.post(
            f"/api/v1/folders/{child_id}/move",
            headers={"Authorization": f"Bearer {token}"},
            json={"parent_id": str(grand_id)},
        )
        assert cycle.status_code == 400

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_move_folder_rejects_when_subtree_exceeds_depth_limit() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "mdepth@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        # 깊이 8 폴더 생성
        parent_id: str | None = None
        for i in range(9):
            res = await client.post(
                "/api/v1/folders",
                headers={"Authorization": f"Bearer {token}"},
                json={"name": f"p{i}", "parent_id": parent_id},
            )
            assert res.status_code == 201
            parent_id = res.json()["folder_id"]
        assert parent_id is not None

        deep_parent_id = UUID(parent_id)  # depth 8

        # subtree root(자식 포함 깊이 1)을 deep_parent(depth8) 밑으로 이동하면 child depth 10이 되어야 하므로 거절
        root = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "SubRoot"},
        )
        root_id = UUID(root.json()["folder_id"])
        child = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "SubChild", "parent_id": str(root_id)},
        )
        assert child.status_code == 201

        moved = await client.post(
            f"/api/v1/folders/{root_id}/move",
            headers={"Authorization": f"Bearer {token}"},
            json={"parent_id": str(deep_parent_id)},
        )
        assert moved.status_code == 400

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_folder_trash_list_and_restore_flow() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "ftrash@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        created = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "TrashMe"},
        )
        folder_id = UUID(created.json()["folder_id"])

        delete_res = await client.delete(
            f"/api/v1/folders/{folder_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert delete_res.status_code == 204

        trash_res = await client.get(
            "/api/v1/folders/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert trash_res.status_code == 200
        assert [UUID(f["folder_id"]) for f in trash_res.json()] == [folder_id]

        restore_res = await client.post(
            f"/api/v1/folders/{folder_id}/restore",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert restore_res.status_code == 200
        assert UUID(restore_res.json()["folder_id"]) == folder_id

        after_trash = await client.get(
            "/api/v1/folders/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert after_trash.status_code == 200
        assert after_trash.json() == []

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_delete_folder_trashes_descendants_and_notes() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "cascade@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        root = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root"},
        )
        root_id = UUID(root.json()["folder_id"])
        child = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Child", "parent_id": str(root_id)},
        )
        child_id = UUID(child.json()["folder_id"])

        note = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "n", "folder_id": str(child_id)},
        )
        note_id = UUID(note.json()["note_id"])

        delete_res = await client.delete(
            f"/api/v1/folders/{root_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert delete_res.status_code == 204

        trash_folders = await client.get(
            "/api/v1/folders/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert trash_folders.status_code == 200
        trashed_folder_ids = {UUID(f["folder_id"]) for f in trash_folders.json()}
        assert trashed_folder_ids == {root_id, child_id}

        trash_notes = await client.get(
            "/api/v1/notes/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert trash_notes.status_code == 200
        assert [UUID(n["note_id"]) for n in trash_notes.json()] == [note_id]

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_permanent_delete_folder_removes_subtree_and_notes() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "perm@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        root = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root"},
        )
        root_id = UUID(root.json()["folder_id"])
        child = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Child", "parent_id": str(root_id)},
        )
        child_id = UUID(child.json()["folder_id"])

        note = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "n", "folder_id": str(child_id)},
        )
        note_id = UUID(note.json()["note_id"])

        await client.delete(
            f"/api/v1/folders/{root_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        permanent = await client.delete(
            f"/api/v1/folders/{root_id}/permanent",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert permanent.status_code == 204

        trash_folders = await client.get(
            "/api/v1/folders/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert trash_folders.status_code == 200
        assert trash_folders.json() == []

        trash_notes = await client.get(
            "/api/v1/notes/trash",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert trash_notes.status_code == 200
        assert trash_notes.json() == []

        get_note = await client.get(
            f"/api/v1/notes/{note_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert get_note.status_code == 404

        get_folder = await client.get(
            f"/api/v1/folders/{child_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert get_folder.status_code == 404

    app.dependency_overrides.clear()
