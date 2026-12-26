"""Схемы поиска по форуму."""

from datetime import datetime

from forum.domain.schemas.base import BaseSchema
from forum.domain.schemas.categories import TopicSummaryResponse
from forum.domain.schemas.topics import CategoryBriefResponse


class FoundPostResponse(BaseSchema):
    """Найденное сообщение и его место в теме."""

    id: int
    topic_id: int
    topic_title: str
    author: str
    created_at: datetime
    snippet: str
    parent_post_id: int | None
    roots_page: int
    replies_page: int | None


class SearchResponse(BaseSchema):
    """Результаты поиска."""

    categories: list[CategoryBriefResponse]
    topics: list[TopicSummaryResponse]
    posts: list[FoundPostResponse]
