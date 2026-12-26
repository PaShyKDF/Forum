"""Команда поиска по форуму."""

from dataclasses import dataclass
import uuid

from forum.domain.commands.base import Command


@dataclass
class SearchForumCommand(Command):
    """Поиск по категориям, темам и сообщениям."""

    query: str
    category_id: int | None = None
    current_user_uid: uuid.UUID | None = None
    is_admin: bool = False
