"""Note 관련 Pydantic 스키마"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.note import NoteStatus, VisibilityType


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    folder_id: UUID | None = None
    title: str = ""
    content_markdown: str = ""
    tags: list[str] = Field(default_factory=list)
    cursor_pos: int = 0


class NoteUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    folder_id: UUID | None = None
    title: str | None = None
    content_markdown: str | None = None
    tags: list[str] | None = None
    cursor_pos: int | None = None


class NoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    note_id: UUID
    owner_id: UUID
    folder_id: UUID | None
    title: str
    content_markdown: str
    tags: list[str]
    status: NoteStatus
    visibility: VisibilityType
    version: int
    cursor_pos: int
    created_at: datetime
    updated_at: datetime
    trashed_at: datetime | None

