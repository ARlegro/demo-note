"""ShareLinkRepository 정의 및 구현"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.share_link import ShareLink


class ShareLinkRepository:
    async def get_by_id(self, link_id: UUID) -> ShareLink | None:
        raise NotImplementedError

    async def get_by_token(self, token: str) -> ShareLink | None:
        raise NotImplementedError

    async def list_by_creator(self, user_id: UUID) -> list[ShareLink]:
        raise NotImplementedError

    async def create(self, link: ShareLink) -> ShareLink:
        raise NotImplementedError

    async def update(self, link: ShareLink) -> ShareLink:
        raise NotImplementedError


class SqlAlchemyShareLinkRepository(ShareLinkRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, link_id: UUID) -> ShareLink | None:
        result = await self._session.execute(select(ShareLink).where(ShareLink.link_id == link_id))
        return result.scalar_one_or_none()

    async def get_by_token(self, token: str) -> ShareLink | None:
        result = await self._session.execute(select(ShareLink).where(ShareLink.token == token))
        return result.scalar_one_or_none()

    async def list_by_creator(self, user_id: UUID) -> list[ShareLink]:
        result = await self._session.execute(select(ShareLink).where(ShareLink.created_by == user_id))
        return list(result.scalars().all())

    async def create(self, link: ShareLink) -> ShareLink:
        self._session.add(link)
        await self._session.commit()
        await self._session.refresh(link)
        return link

    async def update(self, link: ShareLink) -> ShareLink:
        self._session.add(link)
        await self._session.commit()
        await self._session.refresh(link)
        return link

