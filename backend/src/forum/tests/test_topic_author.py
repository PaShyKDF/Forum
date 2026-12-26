"""Страница темы отдаёт uid автора темы — фронт ставит значок «Автор темы»."""

from types import SimpleNamespace
import uuid

from forum.domain.schemas.posts import PaginatedPostsResponse
from forum.service_layer.assemblers import build_topic_detail


def test_topic_detail_exposes_author_uid():
    author = uuid.uuid4()
    category = SimpleNamespace(id=3, title='К')
    topic = SimpleNamespace(
        id=1, title='Т', description=None, is_topic=False, is_pinned=False,
        is_closed=False, is_restricted=False, views_count=0,
        author_id=author, category=category, created_at=None,
    )
    posts = PaginatedPostsResponse(
        items=[], page=1, page_size=20, total=0, total_pages=0,
    )
    detail = build_topic_detail(topic, posts)
    assert detail.author_uid == author
    assert detail.model_dump(mode='json')['author_uid'] == str(author)


def test_topic_detail_exposes_head_meta():
    """Шапка темы: автор, дата создания и число всех сообщений."""
    from datetime import datetime

    created = datetime(2026, 12, 18, 9, 30)
    author = SimpleNamespace(
        uid=uuid.uuid4(), display_name='Анна', username='anna',
        initials='АН', avatar_url=None, avatar_mime=None,
        is_deleted=False, deleted_at=None, is_active=True,
    )
    topic = SimpleNamespace(
        id=1, title='Т', description=None, is_topic=False, is_pinned=False,
        is_closed=False, is_restricted=False, views_count=57,
        author_id=author.uid, author=author, created_at=created,
        category=SimpleNamespace(id=3, title='К'),
    )
    posts = PaginatedPostsResponse(
        items=[], page=1, page_size=20, total=0, total_pages=0,
    )
    detail = build_topic_detail(topic, posts, posts_count=12)
    assert detail.author.display_name == 'Анна'
    assert detail.created_at == created
    assert detail.posts_count == 12
    assert detail.views_count == 57
    no_author = build_topic_detail(
        SimpleNamespace(**{**vars(topic), 'author': None}), posts,
    )
    assert no_author.author is None
    assert no_author.posts_count == 0
