from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from app.models.share_link import PermissionType, ResourceType, ShareLink
from app.repositories.share_link_repository import SqlAlchemyShareLinkRepository


@pytest.mark.asyncio
async def test_create_and_get_by_token(db_session) -> None:
    repo = SqlAlchemyShareLinkRepository(session=db_session)
    token = "test-token-123"
    creator = uuid4()

    created = await repo.create(
        ShareLink(
            resource_type=ResourceType.NOTE,
            resource_id=uuid4(),
            token=token,
            created_by=creator,
            permission=PermissionType.VIEW,
        )
    )
    fetched = await repo.get_by_token(token)
    assert fetched is not None
    assert fetched.link_id == created.link_id
    assert fetched.created_by == creator


@pytest.mark.asyncio
async def test_list_by_creator(db_session) -> None:
    repo = SqlAlchemyShareLinkRepository(session=db_session)
    creator = uuid4()

    await repo.create(
        ShareLink(
            resource_type=ResourceType.NOTE,
            resource_id=uuid4(),
            token="a",
            created_by=creator,
            permission=PermissionType.VIEW,
        )
    )
    await repo.create(
        ShareLink(
            resource_type=ResourceType.FOLDER,
            resource_id=uuid4(),
            token="b",
            created_by=creator,
            permission=PermissionType.EDIT,
        )
    )

    links = await repo.list_by_creator(creator)
    assert {l.token for l in links} == {"a", "b"}


@pytest.mark.asyncio
async def test_update_persists_revoked_at(db_session) -> None:
    repo = SqlAlchemyShareLinkRepository(session=db_session)
    creator = uuid4()

    link = await repo.create(
        ShareLink(
            resource_type=ResourceType.NOTE,
            resource_id=uuid4(),
            token="c",
            created_by=creator,
            permission=PermissionType.VIEW,
        )
    )
    link.revoked_at = datetime.now(tz=timezone.utc) - timedelta(seconds=1)
    await repo.update(link)

    fetched = await repo.get_by_id(link.link_id)
    assert fetched is not None
    assert fetched.revoked_at is not None

