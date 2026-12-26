"""Единое правило видимости тем."""

from sqlalchemy import ColumnElement

from forum.domain.models import Category, Topic


def topic_is_readable(
    topic: Topic | type[Topic],
    category: Category | type[Category] | None,
    in_whitelist: bool | ColumnElement[bool],
    is_admin: bool,
) -> bool | ColumnElement[bool]:
    """
    Видна ли тема: для объектов — bool, для моделей — условие SQL.

    Операторы &, | и == False обязательны: and, or и not
    в SQL не превращаются.

    Args:
        topic: Загруженная тема или модель Topic.
        category: Категория темы или модель Category;
            для админа не нужна.
        in_whitelist: Есть ли пользователь в whitelist темы.
        is_admin: True, если роль форум-админа.

    Returns:
        bool или условие для WHERE.
    """
    if is_admin:
        return topic.is_active
    return (
        topic.is_active
        & category.is_active
        & ((topic.is_restricted == False) | in_whitelist)  # noqa: E712
    )
