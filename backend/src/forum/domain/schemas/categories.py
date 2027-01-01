from datetime import datetime
from typing import Literal
import uuid

from pydantic import Field

from forum.domain.schemas.base import BaseSchema


class LastPostResponse(BaseSchema):
    """Превью последнего сообщения в теме."""

    title: str = Field(..., description='Заголовок темы')
    author: str = Field(..., description='Имя автора')
    author_uid: uuid.UUID | None = Field(
        None,
        description='UID автора для ссылки на профиль',
    )
    created_at: datetime = Field(
        ...,
        description='Время создания сообщения',
    )
    topic_id: int | None = Field(
        None,
        description='ID темы последнего сообщения',
    )
    activity: Literal['fresh', 'warm', 'quiet'] = Field(
        'quiet',
        description=(
            'Уровень активности по возрасту сообщения '
            '(пороги FORUM_ACTIVITY_*_DAYS)'
        ),
    )


class AuthorResponse(BaseSchema):
    """Краткие данные автора сообщения."""

    uid: uuid.UUID = Field(..., description='UID пользователя')
    display_name: str = Field(..., description='Отображаемое имя')
    initials: str = Field(..., description='Инициалы для аватара')
    avatar_url: str | None = Field(
        None,
        description='URL аватара',
    )


class TopicSummaryResponse(BaseSchema):
    """Тема в списках (категория, активные)."""

    id: int = Field(..., description='ID темы')
    title: str = Field(..., description='Название темы')
    description: str | None = Field(
        None,
        description='Описание темы',
    )
    category_id: int = Field(..., description='ID категории')
    position: int = Field(..., description='Порядок сортировки')
    is_topic: bool = Field(
        ...,
        description='Тема для специальных категорий',
    )
    is_pinned: bool = Field(
        ...,
        description='Закреплена в категории',
    )
    is_closed: bool = Field(
        False,
        description='Закрыта для новых сообщений',
    )
    is_restricted: bool = Field(
        False,
        description='Скрытая тема (whitelist)',
    )
    can_manage: bool = Field(
        False,
        description='Админ может менять доступ',
    )
    posts_count: int = Field(
        ...,
        description='Число сообщений',
    )
    views_count: int = Field(
        0,
        description='Просмотры',
    )
    last_post: LastPostResponse | None = Field(
        None,
        description='Последнее сообщение',
    )
    author: AuthorResponse | None = Field(
        None,
        description='Автор темы',
    )
    first_post: str | None = Field(
        None,
        description='Начало стартового сообщения (плоский текст)',
    )


class CategoryResponse(BaseSchema):
    """Категория без тем (списки)."""

    id: int = Field(..., description='ID категории')
    title: str = Field(..., description='Название')
    position: int = Field(..., description='Порядок сортировки')
    is_topic: bool = Field(
        ...,
        description='Специальная категория',
    )


class CategoryTopicsResponse(CategoryResponse):
    """Категория с темами: главная, вкладка и страница категории."""

    topics: list[TopicSummaryResponse] = Field(
        default_factory=list,
        description='Темы категории по просмотрам',
    )


class HomeFeedResponse(BaseSchema):
    """Главная: категории с темами и популярные темы."""

    special_categories: list[CategoryTopicsResponse] = Field(
        default_factory=list,
        description='Специальные категории',
    )
    categories: list[CategoryTopicsResponse] = Field(
        default_factory=list,
        description='Обычные категории',
    )
    special_topics: list[TopicSummaryResponse] = Field(
        default_factory=list,
        description='Специальные темы: на главной над популярными',
    )
    popular_topics: list[TopicSummaryResponse] = Field(
        default_factory=list,
        description='Темы обычных категорий по просмотрам',
    )
    community_members_count: int | None = Field(
        None,
        ge=0,
        description='Участников всего: только админу',
    )
    today_active_members_count: int | None = Field(
        None,
        ge=0,
        description='Заходили сегодня: только админу',
    )


class CreateCategoryRequest(BaseSchema):
    """Тело запроса на создание категории."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description='Название категории',
    )
    is_topic: bool = Field(
        False,
        description='Специальная категория',
    )


class CreateCategoryResponse(BaseSchema):
    """Ответ после создания категории."""

    id: int = Field(..., description='ID новой категории')
    title: str = Field(..., description='Название')
    position: int = Field(..., description='Позиция')
    is_topic: bool = Field(
        ...,
        description='Специальная категория',
    )


class UpdateCategoryRequest(BaseSchema):
    """Тело запроса на обновление категории."""

    title: str | None = Field(
        None,
        min_length=1,
        max_length=200,
        description='Новое название категории',
    )
    position: int | None = Field(
        None,
        ge=1,
        description='Новая позиция в текущей шкале',
    )
    is_topic: bool | None = Field(
        None,
        description=(
            'Смена шкалы: True — спец, False — обычная. '
            'При смене категория встаёт в конец новой шкалы'
        ),
    )
