"""Главная без категорий: разделы с темами, популярные темы, карточка темы."""

import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from forum.domain import commands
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
        views_count=views,
    )


def _author():
    return SimpleNamespace(
        uid=uuid.uuid4(), display_name='Анна', username='anna',
        initials='АН', avatar_url=None, avatar_mime=None,
        is_deleted=False, deleted_at=None, is_active=True,
    )


def _make_uow(sections, categories, topics, hidden_topic_ids=()):
    """sections: [(id, is_topic)], categories: {section_id: [ids]}."""
    uow = MagicMock()

    async def list_sections(*, is_topic):
        return [
            SimpleNamespace(id=sid, title=f'S{sid}', is_topic=flag)
            for sid, flag in sections
            if flag is is_topic
        ]

    async def list_categories(*, section_id):
        return [
            SimpleNamespace(id=cid, section_id=section_id)
            for cid in categories.get(section_id, [])
        ]

    async def list_topics(*, category_id):
        return [t for t in topics if t.category_id == category_id]

    uow.section_repository.list_filtered = AsyncMock(side_effect=list_sections)
    uow.category_repository.list_filtered = AsyncMock(
        side_effect=list_categories,
    )
    uow.topic_repository.list_filtered = AsyncMock(side_effect=list_topics)
    uow.topic_repository.get_posts_counts = AsyncMock(return_value={})
    uow.topic_repository.get_last_posts = AsyncMock(return_value={})
    uow.topic_repository.get_first_posts = AsyncMock(return_value={})
    uow.user_repository.count_active_users = AsyncMock(return_value=10)
    uow.user_repository.count_active_since = AsyncMock(return_value=2)
    return uow, set(hidden_topic_ids)


@pytest.fixture
def run_feed(monkeypatch):
    async def run(uow_and_hidden, *, is_admin=False):
        uow, hidden = uow_and_hidden

        async def visible_categories(uow, categories, **kwargs):
            return categories

        async def visible_topics(uow, topics, **kwargs):
            if kwargs.get('is_admin'):
                return topics
            return [t for t in topics if t.id not in hidden]

        monkeypatch.setattr(
            handlers, 'filter_visible_categories', visible_categories,
        )
        monkeypatch.setattr(handlers, 'filter_visible_topics', visible_topics)
        return await handlers.handle_get_home_feed_command(
            commands.GetHomeFeedCommand(is_admin=is_admin), uow,
        )

    return run


@pytest.mark.asyncio
async def test_section_topics_sorted_by_views_and_default_category(run_feed):
    uow = _make_uow(
        sections=[(1, False)],
        categories={1: [11, 12]},
        topics=[
            _topic(1, 11, views=5),
            _topic(2, 12, views=50),
            _topic(3, 11, views=20),
        ],
    )
    feed = await run_feed(uow)
    section = feed.sections[0]
    assert [t.id for t in section.topics] == [2, 3, 1]
    assert section.default_category_id == 11
    assert feed.community_members_count == 10


@pytest.mark.asyncio
async def test_popular_excludes_special_sections_and_is_topic(run_feed):
    uow = _make_uow(
        sections=[(1, True), (2, False), (3, False)],
        categories={1: [10], 2: [20], 3: [30]},
        topics=[
            _topic(1, 10, views=999),  # спец. раздел
            _topic(2, 20, views=1),
            _topic(3, 30, views=300),
            _topic(4, 20, views=500, is_topic=True),  # флаг спец. темы
            _topic(5, 30, views=40),
        ],
    )
    feed = await run_feed(uow)
    assert [s.id for s in feed.special_sections] == [1]
    assert [t.id for t in feed.special_sections[0].topics] == [1]
    assert [t.id for t in feed.popular_topics] == [3, 5, 2]


@pytest.mark.asyncio
async def test_hidden_topic_only_for_admin(run_feed):
    data = dict(
        sections=[(1, False)],
        categories={1: [11]},
        topics=[_topic(1, 11), _topic(2, 11)],
        hidden_topic_ids=[2],
    )
    user_feed = await run_feed(_make_uow(**data))
    assert [t.id for t in user_feed.popular_topics] == [1]
    admin_feed = await run_feed(_make_uow(**data), is_admin=True)
    assert {t.id for t in admin_feed.popular_topics} == {1, 2}


@pytest.mark.asyncio
async def test_section_without_categories_has_no_default(run_feed):
    feed = await run_feed(
        _make_uow(sections=[(1, False)], categories={}, topics=[]),
    )
    assert feed.sections[0].default_category_id is None
    assert feed.sections[0].topics == []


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
