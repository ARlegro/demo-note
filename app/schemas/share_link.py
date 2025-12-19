"""ShareLink 관련 Pydantic 스키마"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.share_link import PermissionType, ResourceType
from app.schemas.folder import FolderTreeNodeResponse
from app.schemas.note import NoteResponse


class ShareLinkCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resource_type: ResourceType
    resource_id: UUID
    permission: PermissionType = PermissionType.VIEW
    expires_at: datetime | None = None


class ShareLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    link_id: UUID
    resource_type: ResourceType
    resource_id: UUID
    token: str
    permission: PermissionType
    created_by: UUID
    expires_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class SharedAccessResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resource_type: ResourceType
    permission: PermissionType
    resource: NoteResponse | FolderTreeNodeResponse


class SharedNoteUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    content_markdown: str | None = None
    tags: list[str] | None = None
    cursor_pos: int | None = None


class SharedFolderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
