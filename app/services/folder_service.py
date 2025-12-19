"""폴더(Folder) 관련 비즈니스 로직"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from app.models.folder import Folder, FolderStatus
from app.repositories.folder_repository import FolderRepository
from app.repositories.note_repository import NoteRepository
from app.models.note import NoteStatus
from app.schemas.folder import (
    FolderCreate,
    FolderMove,
    FolderResponse,
    FolderTreeNodeResponse,
    FolderUpdate,
)


class FolderError(Exception):
    pass


class FolderNotFound(FolderError):
    pass


class PermissionDenied(FolderError):
    pass


class InvalidFolderDepth(FolderError):
    pass


class FolderCycleDetected(FolderError):
    pass


class FolderService:
    def __init__(self, folder_repository: FolderRepository, note_repository: NoteRepository) -> None:
        self._folder_repository = folder_repository
        self._note_repository = note_repository

    async def _get_folder_entity(self, owner_id: UUID, folder_id: UUID) -> Folder:
        folder = await self._folder_repository.get_by_id(folder_id)
        if folder is None:
            raise FolderNotFound
        if folder.owner_id != owner_id:
            raise PermissionDenied
        return folder

    def _to_response(self, folder: Folder) -> FolderResponse:
        return FolderResponse.model_validate(folder)

    def _to_tree_node(self, folder: Folder) -> FolderTreeNodeResponse:
        return FolderTreeNodeResponse.model_validate(folder)

    async def create_folder(self, owner_id: UUID, payload: FolderCreate) -> FolderResponse:
        depth = 0
        if payload.parent_id is not None:
            parent = await self._get_folder_entity(owner_id=owner_id, folder_id=payload.parent_id)
            if parent.status != FolderStatus.ACTIVE:
                raise FolderNotFound
            depth = parent.depth + 1

        if depth > 9:
            raise InvalidFolderDepth

        folder = Folder(
            owner_id=owner_id,
            parent_id=payload.parent_id,
            name=payload.name,
            depth=depth,
        )
        created = await self._folder_repository.create(folder)
        return self._to_response(created)

    async def list_folders(self, owner_id: UUID) -> list[FolderResponse]:
        folders = await self._folder_repository.list_by_owner(owner_id)
        return [self._to_response(f) for f in folders]

    async def list_trashed_folders(self, owner_id: UUID) -> list[FolderResponse]:
        folders = await self._folder_repository.list_trashed_by_owner(owner_id)
        return [self._to_response(f) for f in folders]

    async def get_folder_tree(self, owner_id: UUID) -> list[FolderTreeNodeResponse]:
        folders = await self._folder_repository.list_by_owner(owner_id)
        nodes_by_id: dict[UUID, FolderTreeNodeResponse] = {}
        roots: list[FolderTreeNodeResponse] = []

        for folder in folders:
            nodes_by_id[folder.folder_id] = self._to_tree_node(folder)

        for folder in folders:
            node = nodes_by_id[folder.folder_id]
            if folder.parent_id is None:
                roots.append(node)
                continue

            parent = nodes_by_id.get(folder.parent_id)
            if parent is None:
                roots.append(node)
                continue
            parent.children.append(node)

        return roots

    async def get_folder(self, owner_id: UUID, folder_id: UUID) -> FolderResponse:
        folder = await self._get_folder_entity(owner_id=owner_id, folder_id=folder_id)
        if folder.status != FolderStatus.ACTIVE:
            raise FolderNotFound
        return self._to_response(folder)

    async def update_folder(
        self, owner_id: UUID, folder_id: UUID, payload: FolderUpdate
    ) -> FolderResponse:
        if payload.parent_id is not None:
            moved = await self.move_folder(
                owner_id=owner_id, folder_id=folder_id, payload=FolderMove(parent_id=payload.parent_id)
            )
        else:
            moved = await self.get_folder(owner_id=owner_id, folder_id=folder_id)

        if payload.name is None:
            return moved

        folder = await self._get_folder_entity(owner_id=owner_id, folder_id=folder_id)
        if folder.status != FolderStatus.ACTIVE:
            raise FolderNotFound
        folder.name = payload.name
        updated = await self._folder_repository.update(folder)
        return self._to_response(updated)

    async def trash_folder(self, owner_id: UUID, folder_id: UUID) -> None:
        folder = await self._get_folder_entity(owner_id=owner_id, folder_id=folder_id)
        if folder.status != FolderStatus.ACTIVE:
            raise FolderNotFound

        folders = await self._folder_repository.list_all_by_owner(owner_id)
        by_id = {f.folder_id: f for f in folders}
        if folder_id not in by_id:
            raise FolderNotFound

        children_by_parent: dict[UUID, list[UUID]] = {}
        for f in folders:
            if f.parent_id is None:
                continue
            children_by_parent.setdefault(f.parent_id, []).append(f.folder_id)

        subtree_ids: set[UUID] = {folder_id}
        stack = [folder_id]
        while stack:
            current = stack.pop()
            for child_id in children_by_parent.get(current, []):
                if child_id in subtree_ids:
                    continue
                subtree_ids.add(child_id)
                stack.append(child_id)

        now = datetime.now(tz=timezone.utc)
        for fid in subtree_ids:
            f = by_id[fid]
            if f.status != FolderStatus.TRASHED:
                f.status = FolderStatus.TRASHED
                f.trashed_at = now
                await self._folder_repository.update(f)

        notes = await self._note_repository.list_by_folder_ids(owner_id=owner_id, folder_ids=subtree_ids)
        for note in notes:
            if note.status != NoteStatus.TRASHED:
                note.status = NoteStatus.TRASHED
                note.trashed_at = now
                await self._note_repository.update(note)

    async def restore_folder(self, owner_id: UUID, folder_id: UUID) -> FolderResponse:
        folder = await self._get_folder_entity(owner_id=owner_id, folder_id=folder_id)
        if folder.status != FolderStatus.TRASHED:
            raise FolderNotFound

        if folder.parent_id is not None:
            parent = await self._get_folder_entity(owner_id=owner_id, folder_id=folder.parent_id)
            if parent.status != FolderStatus.ACTIVE:
                raise FolderNotFound

        folder.status = FolderStatus.ACTIVE
        folder.trashed_at = None
        restored = await self._folder_repository.update(folder)
        return self._to_response(restored)

    async def permanent_delete_folder(self, owner_id: UUID, folder_id: UUID) -> None:
        folder = await self._get_folder_entity(owner_id=owner_id, folder_id=folder_id)

        folders = await self._folder_repository.list_all_by_owner(owner_id)
        by_id = {f.folder_id: f for f in folders}
        if folder_id not in by_id:
            raise FolderNotFound

        children_by_parent: dict[UUID, list[UUID]] = {}
        for f in folders:
            if f.parent_id is None:
                continue
            children_by_parent.setdefault(f.parent_id, []).append(f.folder_id)

        subtree_ids: set[UUID] = {folder_id}
        stack = [folder_id]
        while stack:
            current = stack.pop()
            for child_id in children_by_parent.get(current, []):
                if child_id in subtree_ids:
                    continue
                subtree_ids.add(child_id)
                stack.append(child_id)

        notes = await self._note_repository.list_by_folder_ids(owner_id=owner_id, folder_ids=subtree_ids)
        for note in notes:
            await self._note_repository.delete(note)

        subtree_folders = [by_id[fid] for fid in subtree_ids]
        subtree_folders.sort(key=lambda f: f.depth, reverse=True)
        for f in subtree_folders:
            await self._folder_repository.delete(f)

    async def move_folder(self, owner_id: UUID, folder_id: UUID, payload: FolderMove) -> FolderResponse:
        folder = await self._get_folder_entity(owner_id=owner_id, folder_id=folder_id)
        if folder.status != FolderStatus.ACTIVE:
            raise FolderNotFound

        folders = await self._folder_repository.list_by_owner(owner_id)
        by_id = {f.folder_id: f for f in folders}
        if folder.folder_id not in by_id:
            raise FolderNotFound

        new_parent_id = payload.parent_id
        new_depth = 0
        if new_parent_id is not None:
            parent = by_id.get(new_parent_id)
            if parent is None:
                raise FolderNotFound
            new_depth = parent.depth + 1

        children_by_parent: dict[UUID, list[UUID]] = {}
        for f in folders:
            if f.parent_id is None:
                continue
            children_by_parent.setdefault(f.parent_id, []).append(f.folder_id)

        # descendants 탐색
        descendants: set[UUID] = set()
        stack = [folder.folder_id]
        while stack:
            current = stack.pop()
            for child_id in children_by_parent.get(current, []):
                if child_id in descendants:
                    continue
                descendants.add(child_id)
                stack.append(child_id)

        if new_parent_id == folder.folder_id or (new_parent_id is not None and new_parent_id in descendants):
            raise FolderCycleDetected

        # subtree 최대 상대 depth로 제한 체크
        max_relative_depth = 0
        for descendant_id in descendants:
            d = by_id[descendant_id]
            max_relative_depth = max(max_relative_depth, d.depth - folder.depth)

        if new_depth > 9 or new_depth + max_relative_depth > 9:
            raise InvalidFolderDepth

        depth_delta = new_depth - folder.depth
        folder.parent_id = new_parent_id
        folder.depth = new_depth
        await self._folder_repository.update(folder)

        for descendant_id in descendants:
            d = by_id[descendant_id]
            d.depth = d.depth + depth_delta
            await self._folder_repository.update(d)

        return self._to_response(folder)
