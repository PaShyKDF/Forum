"""Команды категорий форума."""

from dataclasses import dataclass
import uuid

from forum.domain.commands.base import Command


@dataclass
class GetHomeFeedCommand(Command):
    """Команда главной: категории с темами и популярные темы."""

    current_user_uid: uuid.UUID | None = None
    is_admin: bool = False


@dataclass
class GetCategoriesCommand(Command):
    """Команда списка категорий с фильтром is_topic."""

    is_topic: bool | None = None


@dataclass
class GetCategoryByIdCommand(Command):
    """Команда получения категории с темами."""

    category_id: int
    current_user_uid: uuid.UUID | None = None
    is_admin: bool = False


@dataclass
class CreateCategoryCommand(Command):
    """Создать категорию (только админ)."""

    title: str
    is_topic: bool = False
    is_admin: bool = False


@dataclass
class UpdateCategoryCommand(Command):
    """Обновить название, позицию или шкалу категории (админ)."""

    category_id: int
    title: str | None = None
    position: int | None = None
    is_topic: bool | None = None
    is_admin: bool = False


@dataclass
class DeleteCategoryCommand(Command):
    """Удалить категорию вместе с темами (админ)."""

    category_id: int
    is_admin: bool = False
