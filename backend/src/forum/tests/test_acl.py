"""Тесты ACL: видимость тем и admin-only."""

from types import SimpleNamespace
from unittest.mock import AsyncMock
import uuid

import pytest

from forum.domain import commands
from forum.domain.exceptions import (
    DomainError,
    EntityNotFoundError,
    PermissionDeniedError,
)
from forum.service_layer.access_control import (
    can_read_topic,
    filter_visible_topics,
    require_admin,
    require_topic_read,
)
from forum.service_layer.handlers.acl import (
    handle_set_topic_members_command,
    handle_set_topic_visibility_command,
)
from forum.service_layer.handlers.categories import (
    handle_create_category_command,
)
from forum.service_layer.handlers.topics import (
    handle_create_topic_command,
)


def _uid() -> uuid.UUID:
    return uuid.uuid4()


def _category(
    *,
    category_id: int = 1,
    is_active: bool = True,
):
    return SimpleNamespace(
        id=category_id,
        is_active=is_active,
    )


def _topic(
    *,
    topic_id: int = 10,
    category_id: int = 1,
    is_restricted: bool = False,
    is_active: bool = True,
    category=None,
):
    return SimpleNamespace(
        id=topic_id,
        category_id=category_id,
        is_restricted=is_restricted,
        is_active=is_active,
        category=category,
        is_closed=False,
    )


def _make_uow(
    *,
    topic_access: set[tuple[int, uuid.UUID]] | None = None,
):
    topic_access = topic_access or set()

    acl = AsyncMock()

    async def has_topic(tid, uid):
        return (tid, uid) in topic_access

    acl.user_has_topic_access.side_effect = has_topic
    acl.list_topic_users = AsyncMock(return_value=[])
    acl.set_topic_users = AsyncMock()

    uow = AsyncMock()
    uow.content_acl_repository = acl
    uow.category_repository = AsyncMock()
    uow.topic_repository = AsyncMock()
    uow.post_repository = AsyncMock()
    uow.commit = AsyncMock()
    return uow


def test_require_admin_rejects_non_admin():
    with pytest.raises(PermissionDeniedError):
        require_admin(False)


@pytest.mark.asyncio
async def test_restricted_topic_in_open_category():
    user = _uid()
    parent = _category()
    topic = _topic(is_restricted=True, category=parent)
    uow_no = _make_uow()
    uow_yes = _make_uow(topic_access={(10, user)})
    assert not await can_read_topic(
        uow_no,
        topic,
        category=parent,
        user_uid=user,
    )
    assert await can_read_topic(
        uow_yes,
        topic,
        category=parent,
        user_uid=user,
    )


@pytest.mark.asyncio
async def test_topic_in_inactive_category_only_for_admin():
    parent = _category(is_active=False)
    topic = _topic(category=parent)
    uow = _make_uow()
    assert not await can_read_topic(
        uow, topic, category=parent, user_uid=_uid(),
    )
    assert await can_read_topic(
        uow, topic, category=parent, user_uid=None, is_admin=True,
    )


@pytest.mark.asyncio
async def test_filter_visible_topics_hides_restricted():
    user = _uid()
    parent = _category()
    open_topic = _topic(
        topic_id=1,
        is_restricted=False,
        category=parent,
    )
    hidden = _topic(
        topic_id=2,
        is_restricted=True,
        category=parent,
    )
    uow = _make_uow(topic_access={(2, user)})
    visible = await filter_visible_topics(
        uow,
        [open_topic, hidden],
        user_uid=_uid(),
        category=parent,
    )
    assert [item.id for item in visible] == [1]
    visible_allowed = await filter_visible_topics(
        uow,
        [open_topic, hidden],
        user_uid=user,
        category=parent,
    )
    assert [item.id for item in visible_allowed] == [1, 2]


@pytest.mark.asyncio
async def test_require_topic_read_hides_as_404():
    parent = _category()
    topic = _topic(is_restricted=True, category=parent)
    uow = _make_uow()
    uow.topic_repository.get_active_by_id = AsyncMock(
        return_value=topic,
    )
    with pytest.raises(EntityNotFoundError):
        await require_topic_read(
            uow,
            10,
            user_uid=_uid(),
        )


@pytest.mark.asyncio
async def test_visibility_toggle_keeps_acl_list():
    topic = _topic(is_restricted=True)
    uow = _make_uow()
    uow.topic_repository.get_by_id = AsyncMock(
        return_value=topic,
    )

    result = await handle_set_topic_visibility_command(
        commands.SetTopicVisibilityCommand(
            topic_id=10,
            is_restricted=False,
            actor_uid=_uid(),
            is_admin=True,
        ),
        uow,
    )
    assert result['is_restricted'] is False
    assert topic.is_restricted is False
    uow.content_acl_repository.set_topic_users.assert_not_called()

    await handle_set_topic_visibility_command(
        commands.SetTopicVisibilityCommand(
            topic_id=10,
            is_restricted=True,
            actor_uid=_uid(),
            is_admin=True,
        ),
        uow,
    )
    assert topic.is_restricted is True
    uow.content_acl_repository.set_topic_users.assert_not_called()


@pytest.mark.asyncio
async def test_set_members_admin_only():
    with pytest.raises(PermissionDeniedError):
        await handle_set_topic_members_command(
            commands.SetTopicMembersCommand(
                topic_id=1,
                user_uids=[_uid()],
                actor_uid=_uid(),
                is_admin=False,
            ),
            _make_uow(),
        )
    with pytest.raises(PermissionDeniedError):
        await handle_set_topic_visibility_command(
            commands.SetTopicVisibilityCommand(
                topic_id=1,
                is_restricted=True,
                actor_uid=_uid(),
                is_admin=False,
            ),
            _make_uow(),
        )


@pytest.mark.asyncio
async def test_create_restricted_topic_admin_only():
    uow = _make_uow()
    parent = _category()
    uow.category_repository.get_active_by_id = AsyncMock(
        return_value=parent,
    )
    with pytest.raises(DomainError) as exc_info:
        await handle_create_topic_command(
            commands.CreateTopicCommand(
                category_id=1,
                author_id=_uid(),
                title='Private',
                body='Hello',
                is_restricted=True,
                allowed_user_uids=[_uid()],
                is_admin=False,
            ),
            uow,
        )
    assert exc_info.value.error_code == 'PERMISSION_DENIED'


@pytest.mark.asyncio
async def test_create_category_admin_only():
    uow = _make_uow()
    with pytest.raises(PermissionDeniedError):
        await handle_create_category_command(
            commands.CreateCategoryCommand(
                title='New cat',
                is_admin=False,
            ),
            uow,
        )
