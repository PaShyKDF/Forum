"""Главная: категории с темами, популярные темы, карточка темы."""

import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from forum.domain import commands
from forum.domain.exceptions import EntityNotFoundError
from forum.service_layer.assemblers import (
    FIRST_POST_EXCERPT_LENGTH,
    build_topic_summary,
)
from forum.service_layer.handlers import categories as handlers


def _topic(topic_id, category_id, *, views=0, is_topic=False):
    return SimpleNamespace(
        id=topic_id, title=f'T{topic_id}', description=None,
        category_id=category_id, position=topic_id, is_topic=is_topic,
        is_pinned=False, is_closed=False, is_restricted=False,
        views_count=views, is_active=True,
    )


def _author():
    return SimpleNamespace(
        uid=uuid.uuid4(), display_name='Анна', username='anna',
        initials='АН', avatar_url=None, avatar_mime=None,
        is_deleted=False, deleted_at=None, is_active=True,
    )


def _make_uow(categories, topics, hidden_topic_ids=()):
    """categories: [(id, is_topic)]."""
    uow = MagicMock()
    models = [
        SimpleNamespace(
            id=cid, title=f'C{cid}', position=cid, is_topic=flag,
            is_active=True,
        )
        for cid, flag in categories
    ]

    async def list_categories(*, is_topic):
        return [c for c in models if c.is_topic is is_topic]

    async def get_category(category_id):
        return next((c for c in models if c.id == category_id), None)

    async def list_topics(*, category_id):
        return [t for t in topics if t.category_id == category_id]

    uow.category_repository.list_filtered = AsyncMock(
        side_effect=list_categories,
    )
    uow.category_repository.get_active_by_id = AsyncMock(
        side_effect=get_category,
    )
    uow.topic_repository.list_filtered = AsyncMock(side_effect=list_topics)
    uow.topic_repository.get_posts_counts = AsyncMock(return_value={})
    uow.topic_repository.get_last_posts = AsyncMock(return_value={})
    uow.topic_repository.get_first_posts = AsyncMock(return_value={})
    uow.topic_repository.get_recent_engagement = AsyncMock(return_value={})
    uow.user_repository.count_active_users = AsyncMock(return_value=10)
    uow.user_repository.count_active_since = AsyncMock(return_value=2)
    return uow, set(hidden_topic_ids)


@pytest.fixture
def run_feed(monkeypatch):
    async def run(uow_and_hidden, *, is_admin=False):
        uow, hidden = uow_and_hidden

        async def visible_topics(uow, topics, **kwargs):
            if kwargs.get('is_admin'):
                return topics
            return [t for t in topics if t.id not in hidden]

        monkeypatch.setattr(handlers, 'filter_visible_topics', visible_topics)
        return await handlers.handle_get_home_feed_command(
            commands.GetHomeFeedCommand(is_admin=is_admin), uow,
        )

    return run


@pytest.mark.asyncio
async def test_category_topics_sorted_by_views(run_feed):
    uow = _make_uow(
        categories=[(1, False)],
        topics=[
            _topic(1, 1, views=5),
            _topic(2, 1, views=50),
            _topic(3, 1, views=20),
        ],
    )
    feed = await run_feed(uow)
    assert [t.id for t in feed.categories[0].topics] == [2, 3, 1]


@pytest.mark.asyncio
async def test_popular_excludes_special_categories_and_is_topic(run_feed):
    uow = _make_uow(
        categories=[(1, True), (2, False), (3, False)],
        topics=[
            _topic(1, 1, views=999),  # спец. категория
            _topic(2, 2, views=1),
            _topic(3, 3, views=300),
            _topic(4, 2, views=500, is_topic=True),  # флаг спец. темы
            _topic(5, 3, views=40),
        ],
    )
    feed = await run_feed(uow)
    assert [c.id for c in feed.special_categories] == [1]
    assert [t.id for t in feed.special_categories[0].topics] == [1]
    assert [t.id for t in feed.popular_topics] == [3, 5, 2]
    assert [t.id for t in feed.special_topics] == [4]


@pytest.mark.asyncio
async def test_popular_by_recent_people_then_posts_then_views(run_feed):
    uow, hidden = _make_uow(
        categories=[(1, False)],
        topics=[
            _topic(1, 1, views=900),  # давно молчит
            _topic(2, 1, views=1),  # спор двоих
            _topic(3, 1, views=1),  # высказались многие
            _topic(4, 1, views=5),
            _topic(5, 1, views=9),
            *(_topic(n, 1) for n in range(6, 20)),
        ],
    )
    uow.topic_repository.get_recent_engagement.return_value = {
        2: (2, 50), 3: (10, 10), 4: (1, 3), 5: (1, 3),
    }
    feed = await run_feed((uow, hidden))
    ids = [t.id for t in feed.popular_topics]
    assert ids[:5] == [3, 2, 5, 4, 1]
    assert len(ids) == handlers.POPULAR_TOPICS_LIMIT
    # Порядок внутри категории прежний — по просмотрам, без лимита
    assert feed.categories[0].topics[0].id == 1
    assert len(feed.categories[0].topics) == 19


@pytest.mark.asyncio
async def test_hidden_topic_only_for_admin(run_feed):
    data = dict(
        categories=[(1, False)],
        topics=[_topic(1, 1), _topic(2, 1)],
        hidden_topic_ids=[2],
    )
    user_feed = await run_feed(_make_uow(**data))
    assert [t.id for t in user_feed.popular_topics] == [1]
    admin_feed = await run_feed(_make_uow(**data), is_admin=True)
    assert {t.id for t in admin_feed.popular_topics} == {1, 2}


@pytest.mark.asyncio
async def test_member_counts_only_for_admin(run_feed):
    data = dict(categories=[], topics=[])
    user_feed = await run_feed(_make_uow(**data))
    assert user_feed.community_members_count is None
    assert user_feed.today_active_members_count is None
    admin_feed = await run_feed(_make_uow(**data), is_admin=True)
    assert admin_feed.community_members_count == 10
    assert admin_feed.today_active_members_count == 2


@pytest.mark.asyncio
async def test_category_page_has_topics_and_404():
    uow, _ = _make_uow(
        categories=[(1, False)],
        topics=[_topic(1, 1, views=1), _topic(2, 1, views=9)],
    )
    page = await handlers.handle_get_category_by_id_command(
        commands.GetCategoryByIdCommand(category_id=1), uow,
    )
    assert page.title == 'C1'
    assert [t.id for t in page.topics] == [2, 1]
    with pytest.raises(EntityNotFoundError):
        await handlers.handle_get_category_by_id_command(
            commands.GetCategoryByIdCommand(category_id=99), uow,
        )


def test_summary_has_author_and_plain_excerpt():
    author = _author()
    starter = SimpleNamespace(
        author=author,
        body='<p>Привет &amp; <b>добро</b> пожаловать</p>' + 'я' * 600,
        created_at=datetime(2026, 12, 1),
    )
    summary = build_topic_summary(_topic(1, 1), first_post=starter)
    assert summary.author.display_name == 'Анна'
    assert summary.first_post.startswith('Привет & добро пожаловать')
    assert '<' not in summary.first_post
    assert summary.first_post.endswith('…')
    assert len(summary.first_post) <= FIRST_POST_EXCERPT_LENGTH + 1
    bare = build_topic_summary(_topic(2, 1))
    assert bare.author is None and bare.first_post is None
