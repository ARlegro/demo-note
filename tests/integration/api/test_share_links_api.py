"""공유 링크 API 통합 테스트"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.dependencies import (
    get_folder_repository,
    get_note_repository,
    get_share_link_repository,
    get_user_repository,
)
from app.main import app
from app.models.folder import Folder, FolderStatus
from app.models.note import Note, NoteStatus
from app.models.share_link import PermissionType, ResourceType, ShareLink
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
        return [f for f in self._by_id.values() if f.owner_id == owner_id and f.status == FolderStatus.ACTIVE]

    async def list_all_by_owner(self, owner_id: UUID) -> list[Folder]:
        return [f for f in self._by_id.values() if f.owner_id == owner_id]

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Folder]:
        return [f for f in self._by_id.values() if f.owner_id == owner_id and f.status == FolderStatus.TRASHED]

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
        return []

    async def list_by_folder_ids(self, owner_id: UUID, folder_ids: set[UUID]) -> list[Note]:
        return []

    async def list_trashed_by_owner(self, owner_id: UUID) -> list[Note]:
        return []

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


class InMemoryShareLinkRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, ShareLink] = {}
        self._by_token: dict[str, ShareLink] = {}

    async def get_by_token(self, token: str) -> ShareLink | None:
        return self._by_token.get(token)

    async def get_by_id(self, link_id: UUID) -> ShareLink | None:
        return self._by_id.get(link_id)

    async def list_by_creator(self, user_id: UUID) -> list[ShareLink]:
        return [l for l in self._by_id.values() if l.created_by == user_id]

    async def create(self, link: ShareLink) -> ShareLink:
        if link.link_id is None:
            link.link_id = uuid4()
        now = datetime.now(tz=timezone.utc)
        if link.created_at is None:
            link.created_at = now
        self._by_id[link.link_id] = link
        self._by_token[link.token] = link
        return link

    async def update(self, link: ShareLink) -> ShareLink:
        self._by_id[link.link_id] = link
        self._by_token[link.token] = link
        return link


@pytest.mark.asyncio
async def test_create_access_and_revoke_share_link_for_note() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "share@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t", "content_markdown": "c"},
        )
        assert note_res.status_code == 201
        note_id = UUID(note_res.json()["note_id"])

        create_link = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "resource_type": "NOTE",
                "resource_id": str(note_id),
                "permission": "VIEW",
            },
        )
        assert create_link.status_code == 201
        body = create_link.json()
        assert body["resource_type"] == "NOTE"
        assert body["resource_id"] == str(note_id)
        assert body["permission"] == "VIEW"
        assert isinstance(body["token"], str)

        public = await client.get(f"/api/v1/share-links/access/{body['token']}")
        assert public.status_code == 200
        shared = public.json()
        assert shared["resource_type"] == "NOTE"
        assert shared["permission"] == "VIEW"
        assert shared["resource"]["title"] == "t"
        assert shared["resource"]["content_markdown"] == "c"

        revoke = await client.delete(
            f"/api/v1/share-links/{body['link_id']}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert revoke.status_code == 204

        after = await client.get(f"/api/v1/share-links/access/{body['token']}")
        assert after.status_code == 404

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_access_rejects_expired_link() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "expired@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(note_res.json()["note_id"])

        expires_at = (datetime.now(tz=timezone.utc) + timedelta(seconds=0.5)).isoformat()
        create_link = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "resource_type": "NOTE",
                "resource_id": str(note_id),
                "permission": "VIEW",
                "expires_at": expires_at,
            },
        )
        assert create_link.status_code == 201
        token_value = create_link.json()["token"]

        await asyncio.sleep(0.7)
        public = await client.get(f"/api/v1/share-links/access/{token_value}")
        assert public.status_code == 404

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_access_share_link_for_folder_tree() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "share-folder@example.com", "password": "pw"},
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

        create_link = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "resource_type": "FOLDER",
                "resource_id": str(root_id),
                "permission": "VIEW",
            },
        )
        assert create_link.status_code == 201
        body = create_link.json()

        public = await client.get(f"/api/v1/share-links/access/{body['token']}")
        assert public.status_code == 200
        shared = public.json()
        assert shared["resource_type"] == "FOLDER"
        assert shared["resource"]["folder_id"] == str(root_id)
        assert len(shared["resource"]["children"]) == 1
        assert shared["resource"]["children"][0]["folder_id"] == str(child_id)

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_share_links_returns_creator_links() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "list@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(note_res.json()["note_id"])

        await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "NOTE", "resource_id": str(note_id), "permission": "VIEW"},
        )

        list_res = await client.get(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert list_res.status_code == 200
        links = list_res.json()
        assert len(links) == 1
        assert links[0]["resource_type"] == "NOTE"
        assert links[0]["resource_id"] == str(note_id)

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_access_edit_permission_allows_public_patch_for_note() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "edit@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(note_res.json()["note_id"])

        link_res = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "NOTE", "resource_id": str(note_id), "permission": "EDIT"},
        )
        share_token = link_res.json()["token"]

        patch_res = await client.patch(
            f"/api/v1/share-links/access/{share_token}",
            json={"title": "t2"},
        )
        assert patch_res.status_code == 200
        body = patch_res.json()
        assert body["resource_type"] == "NOTE"
        assert body["permission"] == "EDIT"
        assert body["resource"]["title"] == "t2"
        assert body["resource"]["version"] == 2

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_access_view_permission_rejects_public_patch_for_note() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "viewpatch@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(note_res.json()["note_id"])

        link_res = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "NOTE", "resource_id": str(note_id), "permission": "VIEW"},
        )
        share_token = link_res.json()["token"]

        patch_res = await client.patch(
            f"/api/v1/share-links/access/{share_token}",
            json={"title": "t2"},
        )
        assert patch_res.status_code == 403

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_access_edit_permission_updates_multiple_fields() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "edit2@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t", "content_markdown": "c", "tags": ["a"], "cursor_pos": 1},
        )
        note_id = UUID(note_res.json()["note_id"])

        link_res = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "NOTE", "resource_id": str(note_id), "permission": "EDIT"},
        )
        share_token = link_res.json()["token"]

        patch_res = await client.patch(
            f"/api/v1/share-links/access/{share_token}",
            json={"content_markdown": "c2", "tags": ["x", "y"], "cursor_pos": 5},
        )
        assert patch_res.status_code == 200
        shared = patch_res.json()
        assert shared["resource_type"] == "NOTE"
        assert shared["permission"] == "EDIT"
        assert shared["resource"]["title"] == "t"
        assert shared["resource"]["content_markdown"] == "c2"
        assert shared["resource"]["tags"] == ["x", "y"]
        assert shared["resource"]["cursor_pos"] == 5
        assert shared["resource"]["version"] == 2

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_access_edit_permission_allows_public_patch_for_folder_rename() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "edit-folder@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        folder_res = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Old"},
        )
        assert folder_res.status_code == 201
        folder_id = UUID(folder_res.json()["folder_id"])

        link_res = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "FOLDER", "resource_id": str(folder_id), "permission": "EDIT"},
        )
        assert link_res.status_code == 201
        share_token = link_res.json()["token"]

        patch_res = await client.patch(
            f"/api/v1/share-links/access/{share_token}/folder",
            json={"name": "New"},
        )
        assert patch_res.status_code == 200
        shared = patch_res.json()
        assert shared["resource_type"] == "FOLDER"
        assert shared["permission"] == "EDIT"
        assert shared["resource"]["folder_id"] == str(folder_id)
        assert shared["resource"]["name"] == "New"

    app.dependency_overrides.clear()

@pytest.mark.asyncio
async def test_list_share_links_can_filter_by_status() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "filter@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(note_res.json()["note_id"])

        active = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "NOTE", "resource_id": str(note_id), "permission": "VIEW"},
        )
        active_id = active.json()["link_id"]

        expires_at = (datetime.now(tz=timezone.utc) + timedelta(seconds=0.5)).isoformat()
        expired = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "resource_type": "NOTE",
                "resource_id": str(note_id),
                "permission": "VIEW",
                "expires_at": expires_at,
            },
        )
        assert expired.status_code == 201
        expired_id = expired.json()["link_id"]

        revoked = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "NOTE", "resource_id": str(note_id), "permission": "VIEW"},
        )
        revoked_id = revoked.json()["link_id"]
        await client.delete(f"/api/v1/share-links/{revoked_id}", headers={"Authorization": f"Bearer {token}"})

        await asyncio.sleep(0.7)
        active_list = await client.get("/api/v1/share-links?status=active", headers={"Authorization": f"Bearer {token}"})
        assert active_list.status_code == 200
        assert [l["link_id"] for l in active_list.json()] == [active_id]

        expired_list = await client.get(
            "/api/v1/share-links?status=expired", headers={"Authorization": f"Bearer {token}"}
        )
        assert expired_list.status_code == 200
        assert [l["link_id"] for l in expired_list.json()] == [expired_id]

        revoked_list = await client.get(
            "/api/v1/share-links?status=revoked", headers={"Authorization": f"Bearer {token}"}
        )
        assert revoked_list.status_code == 200
        assert [l["link_id"] for l in revoked_list.json()] == [revoked_id]

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_share_link_rejects_past_expires_at() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "past-exp@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(note_res.json()["note_id"])

        past = (datetime.now(tz=timezone.utc) - timedelta(seconds=1)).isoformat()
        res = await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "resource_type": "NOTE",
                "resource_id": str(note_id),
                "permission": "VIEW",
                "expires_at": past,
            },
        )
        assert res.status_code == 400

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_share_links_can_filter_by_resource_type() -> None:
    user_repo = InMemoryUserRepository()
    folder_repo = InMemoryFolderRepository()
    note_repo = InMemoryNoteRepository()
    link_repo = InMemoryShareLinkRepository()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_folder_repository] = lambda: folder_repo
    app.dependency_overrides[get_note_repository] = lambda: note_repo
    app.dependency_overrides[get_share_link_repository] = lambda: link_repo

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        register_res = await client.post(
            "/api/v1/auth/register",
            json={"email": "rtype@example.com", "password": "pw"},
        )
        token = register_res.json()["access_token"]

        note_res = await client.post(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "t"},
        )
        note_id = UUID(note_res.json()["note_id"])

        await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "NOTE", "resource_id": str(note_id), "permission": "VIEW"},
        )

        root = await client.post(
            "/api/v1/folders",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Root"},
        )
        folder_id = UUID(root.json()["folder_id"])
        await client.post(
            "/api/v1/share-links",
            headers={"Authorization": f"Bearer {token}"},
            json={"resource_type": "FOLDER", "resource_id": str(folder_id), "permission": "VIEW"},
        )

        notes_only = await client.get(
            "/api/v1/share-links?resource_type=NOTE",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert notes_only.status_code == 200
        assert [l["resource_type"] for l in notes_only.json()] == ["NOTE"]

        folders_only = await client.get(
            "/api/v1/share-links?resource_type=FOLDER",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert folders_only.status_code == 200
        assert [l["resource_type"] for l in folders_only.json()] == ["FOLDER"]

    app.dependency_overrides.clear()
