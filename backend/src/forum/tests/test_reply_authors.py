"""Стопка аватаров у «N ответов»: авторы ответов в списке корней."""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
import uuid

import pytest

from forum.service_layer.assemblers import build_paginated_posts
from forum.service_layer.handlers.posts import _paginated_posts


def _user(name):
    return SimpleNamespace(
        uid=uuid.uuid4(), display_name=name, username=name.lower(),
        initials=name[:2].upper(), avatar_url=None, avatar_mime=None,
        is_deleted=False, deleted_at=None, is_active=True,
    )


def _post(pid, author):
    now = datetime(2026, 12, 21, 12, 0)
    return SimpleNamespace(
        id=pid, body='т', created_at=now, updated_at=now,
        is_topic_starter=False, reply_to_post_id=None, quoted_post=None,
        author=author, author_id=author.uid, is_active=True,
    )


def test_assembler_puts_reply_authors_on_their_post():
    anna, ivan = _user('Анна'), _user('Иван')
    page = build_paginated_posts(
        [_post(1, anna), _post(2, ivan)],
        replies_counts={1: 2},
        reply_authors={1: [ivan, anna]},
        page=1, page_size=20, total=2,
    )
    first, second = page.items
    assert [a.uid for a in first.reply_authors] == [ivan.uid, anna.uid]
    assert second.reply_authors == []


@pytest.mark.asyncio
async def test_handler_asks_authors_only_for_posts_with_replies():
    anna = _user('Анна')
    uow = SimpleNamespace(post_repository=SimpleNamespace(
        get_replies_counts=AsyncMock(return_value={1: 3}),
        get_reply_authors=AsyncMock(return_value={1: [anna]}),
    ))
    page = await _paginated_posts(
        uow, [_post(1, anna), _post(2, anna)],
        page=1, page_size=20, total=2, current_user_uid=None,
        is_admin=False,
    )
    uow.post_repository.get_reply_authors.assert_awaited_once_with([1])
    assert [a.display_name for a in page.items[0].reply_authors] == ['Анна']
    assert page.items[1].reply_authors == []
