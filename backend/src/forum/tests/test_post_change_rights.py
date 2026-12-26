"""Тесты прав на правку и удаление сообщений."""

import uuid
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from forum.domain import commands
from forum.domain.exceptions import (
    EditWindowExpiredError,
    PermissionDeniedError,
)
from forum.service_layer.assemblers import can_edit_post
from forum.service_layer.handlers.posts import (
    DELETED_POST_BODY,
    handle_delete_post_command,
    handle_update_post_command,
)


AUTHOR = uuid.uuid4()
OTHER = uuid.uuid4()


@pytest.fixture(autouse=True)
def week_window():
    with patch(
        'forum.config.configuration.discussions.post_edit_window_hours',
        168,
    ):
        yield


def _post(*, days=0, starter=False):
    return SimpleNamespace(
        id=7,
        topic_id=1,
        author_id=AUTHOR,
        body='Текст',
        quoted_post_id=3,
        reply_to_post_id=None,
        is_active=True,
        is_topic_starter=starter,
        created_at=datetime.now() - timedelta(days=days),
    )


def _uow(post, replies=0):
    uow = AsyncMock()
    uow.post_repository.get_active_by_id.return_value = post
    uow.post_repository.count_replies.return_value = replies
    return uow


def _delete(uid, is_admin=False):
    return commands.DeletePostCommand(
        post_id=7, author_id=uid, is_admin=is_admin,
    )


@pytest.mark.parametrize(
    ('uid', 'is_admin', 'days', 'allowed'),
    [
        (AUTHOR, False, 6, True),
        (AUTHOR, False, 8, False),
        (OTHER, False, 0, False),
        (None, False, 0, False),
        (OTHER, True, 100, True),
    ],
)
def test_can_edit_post(uid, is_admin, days, allowed):
    assert can_edit_post(_post(days=days), uid, is_admin=is_admin) is allowed


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('uid', 'days', 'error'),
    [(OTHER, 0, PermissionDeniedError), (AUTHOR, 8, EditWindowExpiredError)],
)
async def test_change_rejected(uid, days, error):
    post = _post(days=days)
    uow = _uow(post)
    with pytest.raises(error):
        await handle_delete_post_command(_delete(uid), uow)
    with pytest.raises(error):
        await handle_update_post_command(
            commands.UpdatePostCommand(post_id=7, author_id=uid, body='Новый'),
            uow,
        )
    assert (post.body, post.is_active) == ('Текст', True)
    uow.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('uid', 'is_admin', 'days'),
    [(AUTHOR, False, 6), (OTHER, True, 100)],
)
async def test_delete_hides_post_and_notifications(uid, is_admin, days):
    post = _post(days=days)
    uow = _uow(post)
    await handle_delete_post_command(_delete(uid, is_admin), uow)
    assert post.is_active is False
    uow.notification_repository.hide_for_post.assert_awaited_once_with(7)
    uow.commit.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(('starter', 'replies'), [(True, 0), (False, 2)])
async def test_delete_leaves_placeholder(starter, replies):
    post = _post(starter=starter)
    await handle_delete_post_command(_delete(AUTHOR), _uow(post, replies))
    assert post.is_active is True
    assert post.body == DELETED_POST_BODY
    assert post.quoted_post_id is None
