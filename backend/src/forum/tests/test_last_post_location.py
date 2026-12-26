"""Переход к последнему сообщению темы."""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from forum.domain.commands import GetLastPostLocationCommand
from forum.domain.exceptions import EntityNotFoundError
from forum.service_layer.handlers.posts import (
    handle_get_last_post_location_command,
)


NOW = datetime(2026, 12, 26, 12, 0)


def _uow(post, *, is_restricted=False):
    uow = AsyncMock()
    uow.topic_repository.get_active_by_id.return_value = SimpleNamespace(
        id=1, category_id=1, is_active=True, is_restricted=is_restricted,
        category=SimpleNamespace(id=1, is_active=True),
    )
    posts = uow.post_repository
    posts.get_last_visible.return_value = post
    posts.get_active_by_id.return_value = SimpleNamespace(
        id=5, topic_id=1, created_at=NOW,
    )
    posts.count_older_roots.return_value = 45
    posts.count_older_replies.return_value = 10
    return uow


@pytest.mark.asyncio
async def test_last_reply_location():
    reply = SimpleNamespace(
        id=9, topic_id=1, reply_to_post_id=5, created_at=NOW,
    )
    place = await handle_get_last_post_location_command(
        GetLastPostLocationCommand(topic_id=1), _uow(reply),
    )
    assert (place.id, place.parent_post_id) == (9, 5)
    assert (place.roots_page, place.replies_page) == (3, 2)


@pytest.mark.asyncio
async def test_last_post_hidden_from_guest_and_empty_topic():
    root = SimpleNamespace(
        id=9, topic_id=1, reply_to_post_id=None, created_at=NOW,
    )
    for uow in (_uow(root, is_restricted=True), _uow(None)):
        with pytest.raises(EntityNotFoundError):
            await handle_get_last_post_location_command(
                GetLastPostLocationCommand(topic_id=1), uow,
            )
