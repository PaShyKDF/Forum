"""API поиска по форуму."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import StringConstraints

from forum.domain import commands
from forum.domain.schemas.search import SearchResponse
from forum.domain.schemas.users import UserResponse
from forum.service_layer.auth_dep import get_optional_current_user
from forum.service_layer.messagebus import MessageBus, get_message_bus


router = APIRouter(prefix='/search', tags=['search'])

SearchQuery = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=100,
        pattern=r'^[^\x00]+$',
    ),
    Query(description='Что искать'),
]


@router.get(
    '',
    response_model=SearchResponse,
    summary='Поиск по форуму или категории',
)
async def search_forum(
    q: SearchQuery,
    category_id: int | None = Query(None, description='ID категории'),
    current_user: UserResponse | None = Depends(
        get_optional_current_user,
    ),
    message_bus: MessageBus = Depends(get_message_bus),
) -> SearchResponse:
    """
    Ищет категории, темы и сообщения.

    Args:
        q: строка поиска, 2–100 символов.
        category_id: искать только в этой категории.
        current_user: текущий пользователь или None.
        message_bus: Depends MessageBus.

    Returns:
        SearchResponse с доступными пользователю темами.
    """
    return await message_bus.handle(
        commands.SearchForumCommand(
            query=q,
            category_id=category_id,
            current_user_uid=current_user.uid if current_user else None,
            is_admin=bool(current_user and current_user.is_admin),
        ),
    )
