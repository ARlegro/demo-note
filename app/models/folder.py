"""Folder 모델 정의"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import Enum as SQLEnum
from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, MappedAsDataclass, mapped_column

from app.models.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FolderStatus(str, Enum):
    ACTIVE = "ACTIVE"
    TRASHED = "TRASHED"


class Folder(MappedAsDataclass, Base):
    """폴더 모델"""

    __tablename__ = "folders"

    folder_id: Mapped[UUID] = mapped_column(
        primary_key=True, insert_default=uuid4, init=False, default=None
    )
    owner_id: Mapped[UUID] = mapped_column(nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    parent_id: Mapped[UUID | None] = mapped_column(nullable=True, index=True, default=None)
    status: Mapped[FolderStatus] = mapped_column(
        SQLEnum(FolderStatus, name="folder_status", native_enum=False),
        nullable=False,
        index=True,
        default=FolderStatus.ACTIVE,
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    depth: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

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
        return f"<Folder(folder_id={self.folder_id}, owner_id={self.owner_id}, name={self.name!r})>"
