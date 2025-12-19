"""공유 링크(ShareLink) 관련 비즈니스 로직"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from uuid import UUID

from app.models.note import NoteStatus
from app.models.folder import FolderStatus
from app.models.share_link import PermissionType, ResourceType, ShareLink
from app.repositories.folder_repository import FolderRepository
from app.repositories.note_repository import NoteRepository
from app.repositories.share_link_repository import ShareLinkRepository
from app.schemas.folder import FolderTreeNodeResponse
from app.schemas.note import NoteResponse
from app.schemas.share_link import (
    ShareLinkCreate,
    ShareLinkResponse,
    SharedAccessResponse,
    SharedFolderUpdate,
    SharedNoteUpdate,
)


class ShareLinkError(Exception):
    pass


class ShareLinkNotFound(ShareLinkError):
    pass


class ShareLinkResourceNotFound(ShareLinkError):
    pass


class PermissionDenied(ShareLinkError):
    pass


class ShareLinkInvalidExpiresAt(ShareLinkError):
    pass


class ShareLinkService:
    def __init__(
        self,
        share_link_repository: ShareLinkRepository,
        note_repository: NoteRepository,
        folder_repository: FolderRepository,
    ) -> None:
        self._share_link_repository = share_link_repository
        self._note_repository = note_repository
        self._folder_repository = folder_repository

    async def create_link(self, owner_id: UUID, payload: ShareLinkCreate) -> ShareLinkResponse:
        if payload.expires_at is not None and payload.expires_at <= datetime.now(tz=timezone.utc):
            raise ShareLinkInvalidExpiresAt

        if payload.resource_type == ResourceType.NOTE:
            note = await self._note_repository.get_by_id(payload.resource_id)
            if note is None or note.owner_id != owner_id or note.status != NoteStatus.ACTIVE:
                raise ShareLinkResourceNotFound
        elif payload.resource_type == ResourceType.FOLDER:
            folder = await self._folder_repository.get_by_id(payload.resource_id)
            if folder is None or folder.owner_id != owner_id or folder.status != FolderStatus.ACTIVE:
                raise ShareLinkResourceNotFound
        else:
            raise ShareLinkResourceNotFound

        token = secrets.token_urlsafe(32)[:64]
        link = ShareLink(
            resource_type=payload.resource_type,
            resource_id=payload.resource_id,
            token=token,
            permission=payload.permission,
            created_by=owner_id,
            expires_at=payload.expires_at,
        )
        created = await self._share_link_repository.create(link)
        return ShareLinkResponse.model_validate(created)

    async def revoke_link(self, owner_id: UUID, link_id: UUID) -> None:
        link = await self._share_link_repository.get_by_id(link_id)
        if link is None:
            raise ShareLinkNotFound
        if link.created_by != owner_id:
            raise PermissionDenied
        link.revoked_at = datetime.now(tz=timezone.utc)
        await self._share_link_repository.update(link)

    def _ensure_link_active(self, link: ShareLink) -> None:
        if link.revoked_at is not None:
            raise ShareLinkNotFound
        if link.expires_at is not None and link.expires_at <= datetime.now(tz=timezone.utc):
            raise ShareLinkNotFound

    async def access_by_token(self, token: str) -> SharedAccessResponse:
        link = await self._share_link_repository.get_by_token(token)
        if link is None:
            raise ShareLinkNotFound
        self._ensure_link_active(link)

        if link.resource_type == ResourceType.NOTE:
            note = await self._note_repository.get_by_id(link.resource_id)
            if note is None or note.status != NoteStatus.ACTIVE:
                raise ShareLinkNotFound
            return SharedAccessResponse(
                resource_type=ResourceType.NOTE,
                permission=link.permission,
                resource=NoteResponse.model_validate(note),
            )

        if link.resource_type == ResourceType.FOLDER:
            folder = await self._folder_repository.get_by_id(link.resource_id)
            if folder is None or folder.status != FolderStatus.ACTIVE:
                raise ShareLinkNotFound

            folders = await self._folder_repository.list_all_by_owner(folder.owner_id)
            by_id = {f.folder_id: f for f in folders if f.status == FolderStatus.ACTIVE}
            if folder.folder_id not in by_id:
                raise ShareLinkNotFound

            children_by_parent: dict[UUID, list[UUID]] = {}
            for f in by_id.values():
                if f.parent_id is None:
                    continue
                children_by_parent.setdefault(f.parent_id, []).append(f.folder_id)

            subtree: set[UUID] = {folder.folder_id}
            stack = [folder.folder_id]
            while stack:
                current = stack.pop()
                for child_id in children_by_parent.get(current, []):
                    if child_id in subtree:
                        continue
                    subtree.add(child_id)
                    stack.append(child_id)

            nodes: dict[UUID, FolderTreeNodeResponse] = {}
            for fid in subtree:
                nodes[fid] = FolderTreeNodeResponse.model_validate(by_id[fid])

            for fid in subtree:
                f = by_id[fid]
                if f.parent_id is None or f.parent_id not in nodes:
                    continue
                nodes[f.parent_id].children.append(nodes[fid])

            root_node = nodes[folder.folder_id]
            return SharedAccessResponse(
                resource_type=ResourceType.FOLDER,
                permission=link.permission,
                resource=root_node,
            )

        raise ShareLinkNotFound

    async def list_links(self, owner_id: UUID) -> list[ShareLinkResponse]:
        links = await self._share_link_repository.list_by_creator(owner_id)
        return [ShareLinkResponse.model_validate(l) for l in links]

    async def list_links_filtered(
        self, owner_id: UUID, status: str, resource_type: ResourceType | None = None
    ) -> list[ShareLinkResponse]:
        now = datetime.now(tz=timezone.utc)
        links = await self._share_link_repository.list_by_creator(owner_id)

        def is_revoked(l: ShareLink) -> bool:
            return l.revoked_at is not None

        def is_expired(l: ShareLink) -> bool:
            return l.expires_at is not None and l.expires_at <= now

        if status == "active":
            filtered = [l for l in links if not is_revoked(l) and not is_expired(l)]
        elif status == "revoked":
            filtered = [l for l in links if is_revoked(l)]
        elif status == "expired":
            filtered = [l for l in links if (not is_revoked(l)) and is_expired(l)]
        else:
            filtered = list(links)

        if resource_type is not None:
            filtered = [l for l in filtered if l.resource_type == resource_type]

        return [ShareLinkResponse.model_validate(l) for l in filtered]

    async def update_note_by_token(self, token: str, payload: SharedNoteUpdate) -> SharedAccessResponse:
        link = await self._share_link_repository.get_by_token(token)
        if link is None:
            raise ShareLinkNotFound
        self._ensure_link_active(link)

        if link.resource_type != ResourceType.NOTE:
            raise ShareLinkNotFound
        if link.permission != PermissionType.EDIT:
            raise PermissionDenied

        note = await self._note_repository.get_by_id(link.resource_id)
        if note is None or note.status != NoteStatus.ACTIVE:
            raise ShareLinkNotFound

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
        return SharedAccessResponse(
            resource_type=ResourceType.NOTE,
            permission=link.permission,
            resource=NoteResponse.model_validate(updated),
        )

    async def update_folder_by_token(self, token: str, payload: SharedFolderUpdate) -> SharedAccessResponse:
        link = await self._share_link_repository.get_by_token(token)
        if link is None:
            raise ShareLinkNotFound
        self._ensure_link_active(link)

        if link.resource_type != ResourceType.FOLDER:
            raise ShareLinkNotFound
        if link.permission != PermissionType.EDIT:
            raise PermissionDenied

        folder = await self._folder_repository.get_by_id(link.resource_id)
        if folder is None or folder.status != FolderStatus.ACTIVE:
            raise ShareLinkNotFound

        if payload.name is not None:
            folder.name = payload.name

        updated = await self._folder_repository.update(folder)

        # 트리 응답은 업데이트된 루트만 반환(자식은 폴더 트리 접근에서만 필요)
        return SharedAccessResponse(
            resource_type=ResourceType.FOLDER,
            permission=link.permission,
            resource=FolderTreeNodeResponse.model_validate(updated),
        )
