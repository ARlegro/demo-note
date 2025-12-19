"""공유 링크(ShareLinks) API 엔드포인트"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.dependencies import get_current_user, get_share_link_service
from app.models.share_link import ResourceType
from app.models.user import User
from app.schemas.share_link import (
    ShareLinkCreate,
    ShareLinkResponse,
    SharedAccessResponse,
    SharedFolderUpdate,
    SharedNoteUpdate,
)
from app.services.share_link_service import ShareLinkService

router = APIRouter(prefix="/share-links", tags=["share-links"])


@router.post("", response_model=ShareLinkResponse, status_code=status.HTTP_201_CREATED)
async def create_share_link(
    payload: ShareLinkCreate,
    current_user: User = Depends(get_current_user),
    service: ShareLinkService = Depends(get_share_link_service),
) -> ShareLinkResponse:
    return await service.create_link(owner_id=current_user.user_id, payload=payload)


@router.get("", response_model=list[ShareLinkResponse])
async def list_share_links(
    status: str = "all",
    resource_type: ResourceType | None = None,
    current_user: User = Depends(get_current_user),
    service: ShareLinkService = Depends(get_share_link_service),
) -> list[ShareLinkResponse]:
    return await service.list_links_filtered(
        owner_id=current_user.user_id,
        status=status,
        resource_type=resource_type,
    )


@router.get("/access/{token}", response_model=SharedAccessResponse)
async def access_share_link(
    token: str,
    service: ShareLinkService = Depends(get_share_link_service),
) -> SharedAccessResponse:
    return await service.access_by_token(token)


@router.patch("/access/{token}", response_model=SharedAccessResponse)
async def update_shared_note(
    token: str,
    payload: SharedNoteUpdate,
    service: ShareLinkService = Depends(get_share_link_service),
) -> SharedAccessResponse:
    return await service.update_note_by_token(token, payload)


@router.patch("/access/{token}/folder", response_model=SharedAccessResponse)
async def update_shared_folder(
    token: str,
    payload: SharedFolderUpdate,
    service: ShareLinkService = Depends(get_share_link_service),
) -> SharedAccessResponse:
    return await service.update_folder_by_token(token, payload)


@router.delete("/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_share_link(
    link_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ShareLinkService = Depends(get_share_link_service),
) -> None:
    await service.revoke_link(owner_id=current_user.user_id, link_id=link_id)
    return None
