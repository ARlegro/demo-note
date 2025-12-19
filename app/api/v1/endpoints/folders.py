"""폴더(Folders) API 엔드포인트"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.dependencies import get_current_user, get_folder_service
from app.models.user import User
from app.schemas.folder import FolderCreate, FolderMove, FolderResponse, FolderTreeNodeResponse, FolderUpdate
from app.services.folder_service import FolderService

router = APIRouter(prefix="/folders", tags=["folders"])


@router.get("/tree", response_model=list[FolderTreeNodeResponse])
async def folder_tree(
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> list[FolderTreeNodeResponse]:
    return await folder_service.get_folder_tree(owner_id=current_user.user_id)


@router.get("/trash", response_model=list[FolderResponse])
async def list_trash(
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> list[FolderResponse]:
    return await folder_service.list_trashed_folders(owner_id=current_user.user_id)


@router.post("", response_model=FolderResponse, status_code=status.HTTP_201_CREATED)
async def create_folder(
    payload: FolderCreate,
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> FolderResponse:
    return await folder_service.create_folder(owner_id=current_user.user_id, payload=payload)


@router.get("", response_model=list[FolderResponse])
async def list_folders(
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> list[FolderResponse]:
    return await folder_service.list_folders(owner_id=current_user.user_id)


@router.get("/{folder_id}", response_model=FolderResponse)
async def get_folder(
    folder_id: UUID,
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> FolderResponse:
    return await folder_service.get_folder(owner_id=current_user.user_id, folder_id=folder_id)


@router.post("/{folder_id}/restore", response_model=FolderResponse)
async def restore_folder(
    folder_id: UUID,
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> FolderResponse:
    return await folder_service.restore_folder(owner_id=current_user.user_id, folder_id=folder_id)


@router.patch("/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: UUID,
    payload: FolderUpdate,
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> FolderResponse:
    return await folder_service.update_folder(
        owner_id=current_user.user_id, folder_id=folder_id, payload=payload
    )


@router.post("/{folder_id}/move", response_model=FolderResponse)
async def move_folder(
    folder_id: UUID,
    payload: FolderMove,
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> FolderResponse:
    return await folder_service.move_folder(
        owner_id=current_user.user_id, folder_id=folder_id, payload=payload
    )


@router.delete("/{folder_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
async def permanent_delete_folder(
    folder_id: UUID,
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> None:
    await folder_service.permanent_delete_folder(owner_id=current_user.user_id, folder_id=folder_id)
    return None


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(
    folder_id: UUID,
    current_user: User = Depends(get_current_user),
    folder_service: FolderService = Depends(get_folder_service),
) -> None:
    await folder_service.trash_folder(owner_id=current_user.user_id, folder_id=folder_id)
    return None
