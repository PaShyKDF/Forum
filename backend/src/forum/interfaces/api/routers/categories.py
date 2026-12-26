"""API категорий форума и главной."""

from fastapi import APIRouter, Depends, Query, Request, Response

from forum.domain import commands
from forum.domain.exceptions import DomainError
from forum.domain.schemas import (
    CategoryResponse,
    CategoryTopicsResponse,
    CreateCategoryRequest,
    CreateCategoryResponse,
    CreateTopicRequest,
    CreateTopicResponse,
    HomeFeedResponse,
    UpdateCategoryRequest,
)
from forum.domain.schemas.base import SuccessResponse
from forum.domain.schemas.users import UserResponse
from forum.interfaces.api.error_mapping import (
    raise_http_from_domain,
)
from forum.service_layer.auth_dep import (
    get_current_user,
    get_forum_admin,
    get_optional_current_user,
)
from forum.service_layer.client_ip import resolve_client_ip
from forum.service_layer.messagebus import MessageBus, get_message_bus
from forum.service_layer.visitor_cookies import (
    read_anon_id,
    set_anon_cookie,
)


router = APIRouter(
    prefix='/categories',
    tags=['categories'],
)

home_router = APIRouter(
    tags=['home'],
)


@home_router.get(
    '/home/feed',
    response_model=HomeFeedResponse,
    summary='Главная',
    description=(
        'Категории с темами (по просмотрам) и популярные темы '
        'обычных категорий (по числу участников за 30 дней).'
    ),
)
async def get_home_feed(
    request: Request,
    response: Response,
    message_bus: MessageBus = Depends(get_message_bus),
    current_user: UserResponse | None = Depends(
        get_optional_current_user,
    ),
) -> HomeFeedResponse:
    """
    Отдаёт контент главной и учитывает визит гостя.

    При анонимном визите может выставить cookie anon_id.

    Args:
        request: HTTP-запрос (User-Agent, cookies).
        response: ответ для Set-Cookie anon_id.
        message_bus: Depends MessageBus.
        current_user: текущий пользователь или None.

    Returns:
        HomeFeedResponse.
    """
    track_result = await message_bus.handle(
        commands.TrackGuestVisitCommand(
            anon_id=read_anon_id(request),
            user_agent=request.headers.get('user-agent'),
            is_authenticated=current_user is not None,
            client_ip=await resolve_client_ip(request),
            user_uid=(
                current_user.uid if current_user else None
            ),
        ),
    )
    if track_result.set_cookie and track_result.anon_id:
        set_anon_cookie(response, track_result.anon_id)
    return await message_bus.handle(
        commands.GetHomeFeedCommand(
            current_user_uid=(
                current_user.uid if current_user else None
            ),
            is_admin=bool(current_user and current_user.is_admin),
        ),
    )


@router.get(
    '',
    response_model=list[CategoryResponse],
    summary='Список категорий',
    description=(
        'Фильтр is_topic и сортировка по position '
        'от меньшей к большей.'
    ),
)
async def get_categories(
    is_topic: bool | None = Query(
        None,
        description=(
            'True — специальные категории, '
            'False — обычные'
        ),
    ),
    message_bus: MessageBus = Depends(get_message_bus),
) -> list[CategoryResponse]:
    """
    Возвращает список категорий форума.

    Args:
        is_topic: True — специальные, False — обычные,
            None — все.
        message_bus: Depends MessageBus.

    Returns:
        Список CategoryResponse (position ASC).
    """
    command = commands.GetCategoriesCommand(is_topic=is_topic)
    return await message_bus.handle(command)


@router.post(
    '',
    response_model=CreateCategoryResponse,
    summary='Создать категорию',
    description=(
        'Только администратор. Категория встаёт '
        'в конец выбранной шкалы.'
    ),
    status_code=201,
)
async def create_category(
    payload: CreateCategoryRequest,
    current_user: UserResponse = Depends(get_forum_admin),
    message_bus: MessageBus = Depends(get_message_bus),
) -> CreateCategoryResponse:
    """
    Создаёт категорию форума (только админ).

    Args:
        payload: title и is_topic.
        current_user: администратор форума.
        message_bus: Depends MessageBus.

    Returns:
        CreateCategoryResponse созданной категории.

    Raises:
        HTTPException: при доменной ошибке.
    """
    command = commands.CreateCategoryCommand(
        title=payload.title,
        is_topic=payload.is_topic,
        is_admin=True,
    )
    try:
        return await message_bus.handle(command)
    except DomainError as error:
        raise_http_from_domain(error)


@router.get(
    '/{category_id}',
    response_model=CategoryTopicsResponse,
    summary='Категория со списком тем',
    description='Страница категории: темы по просмотрам.',
)
async def get_category_by_id(
    category_id: int,
    current_user: UserResponse | None = Depends(
        get_optional_current_user,
    ),
    message_bus: MessageBus = Depends(get_message_bus),
) -> CategoryTopicsResponse:
    """
    Возвращает категорию со списком тем.

    Args:
        category_id: ID категории.
        current_user: текущий пользователь или None.
        message_bus: Depends MessageBus.

    Returns:
        CategoryTopicsResponse.

    Raises:
        HTTPException: 404, если категории нет.
    """
    command = commands.GetCategoryByIdCommand(
        category_id=category_id,
        current_user_uid=(
            current_user.uid if current_user else None
        ),
        is_admin=bool(
            current_user and current_user.is_admin,
        ),
    )
    try:
        return await message_bus.handle(command)
    except DomainError as error:
        raise_http_from_domain(error)


@router.patch(
    '/{category_id}',
    response_model=CategoryResponse,
    summary='Обновить категорию',
    description=(
        'Только администратор. Можно менять title, '
        'position и/или is_topic. Смена is_topic '
        'ставит категорию в конец новой шкалы. '
        'Смена position сдвигает соседей.'
    ),
)
async def update_category(
    category_id: int,
    payload: UpdateCategoryRequest,
    current_user: UserResponse = Depends(get_forum_admin),
    message_bus: MessageBus = Depends(get_message_bus),
) -> CategoryResponse:
    """
    Обновляет название, позицию или шкалу категории.

    Args:
        category_id: ID категории.
        payload: title, position и/или is_topic.
        current_user: администратор форума.
        message_bus: Depends MessageBus.

    Returns:
        CategoryResponse обновлённой категории.

    Raises:
        HTTPException: при доменной ошибке.
    """
    command = commands.UpdateCategoryCommand(
        category_id=category_id,
        title=payload.title,
        position=payload.position,
        is_topic=payload.is_topic,
        is_admin=True,
    )
    try:
        return await message_bus.handle(command)
    except DomainError as error:
        raise_http_from_domain(error)


@router.delete(
    '/{category_id}',
    response_model=SuccessResponse,
    summary='Удалить категорию',
    description='Только администратор. Удаляются и все темы категории.',
)
async def delete_category(
    category_id: int,
    current_user: UserResponse = Depends(get_forum_admin),
    message_bus: MessageBus = Depends(get_message_bus),
) -> SuccessResponse:
    """
    Удаляет категорию безвозвратно (только админ).

    Args:
        category_id: ID.
        current_user: администратор форума.
        message_bus: Depends MessageBus.

    Returns:
        SuccessResponse.

    Raises:
        HTTPException: 404, если удалять нечего.
    """
    try:
        return await message_bus.handle(
            commands.DeleteCategoryCommand(
                category_id=category_id,
                is_admin=True,
            ),
        )
    except DomainError as error:
        raise_http_from_domain(error)


@router.post(
    '/{category_id}/topics',
    response_model=CreateTopicResponse,
    summary='Создать тему в категории',
    description=(
        'Создаёт тему и первое сообщение. '
        'Требует авторизации.'
    ),
    status_code=201,
)
async def create_topic(
    category_id: int,
    payload: CreateTopicRequest,
    current_user: UserResponse = Depends(get_current_user),
    message_bus: MessageBus = Depends(get_message_bus),
) -> CreateTopicResponse:
    """
    Создаёт тему и первое сообщение в категории.

    Args:
        category_id: ID категории.
        payload: title, body и опции доступа.
        current_user: авторизованный пользователь.
        message_bus: Depends MessageBus.

    Returns:
        CreateTopicResponse созданной темы.

    Raises:
        HTTPException: при доменной ошибке прав/уникальности.
    """
    command = commands.CreateTopicCommand(
        category_id=category_id,
        author_id=current_user.uid,
        title=payload.title,
        body=payload.body,
        description=payload.description,
        is_restricted=payload.is_restricted,
        is_closed=payload.is_closed,
        allowed_user_uids=payload.allowed_user_uids,
        is_admin=current_user.is_admin,
    )
    try:
        return await message_bus.handle(command)
    except DomainError as error:
        raise_http_from_domain(error)
