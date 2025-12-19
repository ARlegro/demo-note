"""User 모델 정의"""

from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, MappedAsDataclass
from app.models.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(MappedAsDataclass, Base):
    """사용자 모델"""

    __tablename__ = "users"

    user_id: Mapped[UUID] = mapped_column(
        primary_key=True, insert_default=uuid4, init=False, default=None
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str | None] = mapped_column(String(100), nullable=True, default=None)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, index=True, default=True
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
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

    def __repr__(self) -> str:
        return f"<User(user_id={self.user_id}, email={self.email})>"
