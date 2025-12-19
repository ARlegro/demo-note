"""ShareLink 모델 정의"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import Enum as SQLEnum
from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, MappedAsDataclass, mapped_column

from app.models.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ResourceType(str, Enum):
    NOTE = "NOTE"
    FOLDER = "FOLDER"


class PermissionType(str, Enum):
    VIEW = "VIEW"
    EDIT = "EDIT"


class ShareLink(MappedAsDataclass, Base):
    """공유 링크 모델"""

    __tablename__ = "share_links"

    link_id: Mapped[UUID] = mapped_column(
        primary_key=True, insert_default=uuid4, init=False, default=None
    )
    resource_type: Mapped[ResourceType] = mapped_column(
        SQLEnum(ResourceType, name="resource_type", native_enum=False), nullable=False, index=True
    )
    resource_id: Mapped[UUID] = mapped_column(nullable=False, index=True)
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    created_by: Mapped[UUID] = mapped_column(nullable=False, index=True)
    permission: Mapped[PermissionType] = mapped_column(
        SQLEnum(PermissionType, name="permission_type", native_enum=False),
        nullable=False,
        default=PermissionType.VIEW,
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), insert_default=_utcnow, nullable=False, init=False, default=None
    )

    def __repr__(self) -> str:
        return f"<ShareLink(link_id={self.link_id}, resource_type={self.resource_type}, token={self.token!r})>"
