"""Note 모델 정의"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import Enum as SQLEnum
from sqlalchemy import DateTime, JSON, Integer, String, Text
from sqlalchemy.orm import Mapped, MappedAsDataclass, mapped_column

from app.models.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class NoteStatus(str, Enum):
    ACTIVE = "ACTIVE"
    TRASHED = "TRASHED"


class VisibilityType(str, Enum):
    PRIVATE = "PRIVATE"
    LINK = "LINK"
    PUBLIC = "PUBLIC"


class Note(MappedAsDataclass, Base):
    """노트 모델"""

    __tablename__ = "notes"

    note_id: Mapped[UUID] = mapped_column(
        primary_key=True, insert_default=uuid4, init=False, default=None
    )
    owner_id: Mapped[UUID] = mapped_column(nullable=False, index=True)
    folder_id: Mapped[UUID | None] = mapped_column(nullable=True, index=True, default=None)

    title: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False, default="")
    tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default_factory=list)

    status: Mapped[NoteStatus] = mapped_column(
        SQLEnum(NoteStatus, name="note_status", native_enum=False),
        nullable=False,
        index=True,
        default=NoteStatus.ACTIVE,
    )
    visibility: Mapped[VisibilityType] = mapped_column(
        SQLEnum(VisibilityType, name="visibility_type", native_enum=False),
        nullable=False,
        default=VisibilityType.PRIVATE,
    )

    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    cursor_pos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), insert_default=_utcnow, nullable=False, init=False, default=None
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        insert_default=_utcnow,
        onupdate=_utcnow,
        nullable=False,
        init=False,
        default=None,
    )
    trashed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)

    def __repr__(self) -> str:
        return f"<Note(note_id={self.note_id}, owner_id={self.owner_id}, title={self.title!r})>"
