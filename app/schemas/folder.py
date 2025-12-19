"""Folder 관련 Pydantic 스키마"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.folder import FolderStatus


class FolderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    parent_id: UUID | None = None


class FolderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    parent_id: UUID | None = None


class FolderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    folder_id: UUID
    owner_id: UUID
    parent_id: UUID | None
    name: str
    status: FolderStatus
    sort_order: int
    depth: int
    created_at: datetime
    updated_at: datetime
    trashed_at: datetime | None


class FolderTreeNodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    folder_id: UUID
    owner_id: UUID
    parent_id: UUID | None
    name: str
    status: FolderStatus
    sort_order: int
    depth: int
    created_at: datetime
    updated_at: datetime
    trashed_at: datetime | None
    children: list["FolderTreeNodeResponse"] = Field(default_factory=list)


class FolderMove(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parent_id: UUID | None = None
