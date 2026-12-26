"""Проверки доступа к темам."""

import uuid

from forum.domain.access import topic_is_readable
from forum.domain.exceptions import (
    EntityNotFoundError,
    PermissionDeniedError,
)
from forum.domain.models import Category, Topic
from forum.service_layer import unit_of_work


async def can_read_topic(
    uow: unit_of_work.AbstractUnitOfWork,
    topic: Topic,
    category: Category | None = None,
    *,
    user_uid: uuid.UUID | None,
    is_admin: bool = False,
) -> bool:
    """
    Проверяет, видна ли тема пользователю.

    Открытая тема активной категории видна всем,
    скрытая — только допущенным (whitelist темы).

    Args:
        uow: Unit of Work с репозиториями.
        topic: Загруженная модель темы.
        category: Категория темы, если уже известна
            (избегает lazy-load).
        user_uid: UID текущего пользователя или None.
        is_admin: True, если роль форум-админа.

    Returns:
        True, если тему можно показать.
    """
    if is_admin:
        return topic_is_readable(topic, category, False, is_admin)

    parent = category
    if parent is None:
        parent = await uow.category_repository.get_active_by_id(
            topic.category_id,
        )
    if parent is None:
        return False

    # Открытой теме whitelist не нужен: не тратим запрос
    in_whitelist = (
        topic.is_restricted
        and user_uid is not None
        and await uow.content_acl_repository.user_has_topic_access(
            topic.id,
            user_uid,
        )
    )
    return topic_is_readable(topic, parent, in_whitelist, is_admin)


async def require_category(
    uow: unit_of_work.AbstractUnitOfWork,
    category_id: int,
) -> Category:
    """
    Загружает активную категорию.

    Args:
        uow: Unit of Work текущего запроса.
        category_id: ID категории.

    Returns:
        Активная Category.

    Raises:
        EntityNotFoundError: Категории нет или она неактивна.
    """
    category = await uow.category_repository.get_active_by_id(
        category_id,
    )
    if category is None:
        raise EntityNotFoundError('Category', category_id)
    return category


async def require_topic_read(
    uow: unit_of_work.AbstractUnitOfWork,
    topic_id: int,
    *,
    user_uid: uuid.UUID | None,
    is_admin: bool = False,
) -> Topic:
    """
    Загружает активную тему с проверкой доступа.

    При отказе в доступе маскирует 403 как 404.

    Args:
        uow: Unit of Work текущего запроса.
        topic_id: ID темы.
        user_uid: UID пользователя или None.
        is_admin: True для форум-админа.

    Returns:
        Активная Topic, доступная вызывающему.

    Raises:
        EntityNotFoundError: Нет темы или нет доступа.
    """
    topic = await uow.topic_repository.get_active_by_id(
        topic_id,
    )
    if topic is None:
        raise EntityNotFoundError('Topic', topic_id)
    allowed = await can_read_topic(
        uow,
        topic,
        category=topic.category,
        user_uid=user_uid,
        is_admin=is_admin,
    )
    if not allowed:
        raise EntityNotFoundError('Topic', topic_id)
    return topic


async def require_topic_write(
    uow: unit_of_work.AbstractUnitOfWork,
    topic_id: int,
    *,
    user_uid: uuid.UUID,
    is_admin: bool = False,
) -> Topic:
    """
    Доступ на чтение темы плюс проверка «не закрыта».

    Args:
        uow: Unit of Work текущего запроса.
        topic_id: ID темы.
        user_uid: UID авторизованного автора.
        is_admin: True — админ может писать в закрытую.

    Returns:
        Topic, в которую можно писать.

    Raises:
        EntityNotFoundError: Нет темы или нет доступа.
        TopicClosedError: Тема закрыта (не для админа).
    """
    from forum.domain.exceptions import TopicClosedError

    topic = await require_topic_read(
        uow,
        topic_id,
        user_uid=user_uid,
        is_admin=is_admin,
    )
    if topic.is_closed and not is_admin:
        raise TopicClosedError(topic_id)
    return topic


def require_admin(is_admin: bool) -> None:
    """
    Разрешает только операции администратора форума.

    Args:
        is_admin: Флаг роли админа у текущего пользователя.

    Raises:
        PermissionDeniedError: Если вызывающий не админ.
    """
    if not is_admin:
        raise PermissionDeniedError(
            'Только администратор может управлять доступом',
        )


async def filter_visible_topics(
    uow: unit_of_work.AbstractUnitOfWork,
    topics: list[Topic],
    *,
    user_uid: uuid.UUID | None,
    is_admin: bool = False,
    category: Category | None = None,
) -> list[Topic]:
    """
    Оставляет в списке только видимые темы.

    Категории кэшируются явно: lazy `topic.category`
    в async даёт MissingGreenlet.

    Args:
        uow: Unit of Work для ACL и загрузки категорий.
        topics: Исходный список тем.
        user_uid: UID пользователя или None.
        is_admin: Админ видит все темы без фильтра.
        category: Общая категория списка,
            если все темы из одной.

    Returns:
        Подмножество topics, доступное вызывающему.
    """
    if is_admin:
        return topics
    visible: list[Topic] = []
    # Не трогаем topic.category: в async это lazy-load
    # и даёт MissingGreenlet.
    category_cache: dict[int, Category | None] = {}
    if category is not None:
        category_cache[category.id] = category

    for topic in topics:
        parent = category_cache.get(topic.category_id)
        if topic.category_id not in category_cache:
            parent = (
                await uow.category_repository.get_active_by_id(
                    topic.category_id,
                )
            )
            category_cache[topic.category_id] = parent
        if await can_read_topic(
            uow,
            topic,
            category=parent,
            user_uid=user_uid,
            is_admin=False,
        ):
            visible.append(topic)
    return visible
