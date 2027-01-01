"""Обработчики команд категорий и главной."""

from general.logger import log, logger

from forum.domain import commands
from forum.domain.exceptions import (
    CategoryTitleExistsError,
    DomainError,
    EntityNotFoundError,
)
from forum.domain.models import Category
from forum.domain.schemas.base import SuccessResponse
from forum.domain.schemas.categories import (
    CategoryResponse,
    CategoryTopicsResponse,
    CreateCategoryResponse,
    HomeFeedResponse,
    TopicSummaryResponse,
)
from forum.service_layer import unit_of_work
from forum.service_layer.access_control import (
    filter_visible_topics,
    require_admin,
    require_category,
)
from forum.service_layer.assemblers import build_category_response
from forum.service_layer.category_positions import (
    handle_position_on_delete,
    handle_position_on_update,
    handle_scale_transfer,
)
from forum.service_layer.handlers.topic_summaries import (
    build_topic_summaries,
)
from forum.service_layer.timeutils import moscow_today_start_utc


# 4 ряда по 3 карточки на главной
POPULAR_TOPICS_LIMIT = 12


def _by_interest(item: TopicSummaryResponse) -> tuple:
    """Ключ сортировки: больше просмотров, затем свежее активность."""
    last = item.last_post.created_at.timestamp() if item.last_post else 0
    return (-item.views_count, -last)


async def _build_category_topics(
    uow: unit_of_work.AbstractUnitOfWork,
    category: Category,
    *,
    user_uid,
    is_admin: bool,
) -> CategoryTopicsResponse:
    """
    Категория с видимыми темами.

    Args:
        uow: Unit of Work текущего запроса.
        category: ORM Category.
        user_uid: uid зрителя или None для гостя.
        is_admin: Флаг администратора форума.

    Returns:
        CategoryTopicsResponse: темы по просмотрам.
    """
    topics = await uow.topic_repository.list_filtered(
        category_id=category.id,
    )
    topics = await filter_visible_topics(
        uow,
        topics,
        user_uid=user_uid,
        is_admin=is_admin,
        category=category,
    )
    summaries = await build_topic_summaries(uow, topics)
    if is_admin:
        for item in summaries:
            item.can_manage = True
    summaries.sort(key=_by_interest)
    return CategoryTopicsResponse(
        id=category.id,
        title=category.title,
        position=category.position,
        is_topic=category.is_topic,
        topics=summaries,
    )


def _require_category_title(title: str) -> str:
    """
    Проверяет и нормализует название категории.

    Args:
        title: исходное название.

    Returns:
        Очищенное название без крайних пробелов.

    Raises:
        DomainError: если название пустое.
    """
    cleaned = title.strip()
    if not cleaned:
        raise DomainError(
            'Название категории не может быть пустым',
            'EMPTY_TITLE',
        )
    return cleaned


@log
async def handle_get_categories_command(
    command: commands.GetCategoriesCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> list[CategoryResponse]:
    """
    Список категорий с опциональным фильтром is_topic.

    Args:
        command: Опциональный флаг is_topic.
        uow: Unit of Work текущего запроса.

    Returns:
        Список CategoryResponse.
    """
    categories = await uow.category_repository.list_filtered(
        is_topic=command.is_topic,
    )
    logger.info('Найдено категорий: %s', len(categories))
    return [
        build_category_response(category)
        for category in categories
    ]


@log
async def handle_get_home_feed_command(
    command: commands.GetHomeFeedCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> HomeFeedResponse:
    """
    Главная: категории с темами, специальные и популярные темы.

    Популярные — темы обычных категорий: сначала где за 30 дней
    писало больше разных людей, затем больше сообщений, затем
    просмотров. Темы специальных категорий туда не попадают,
    а темы с is_topic=True из любых категорий идут отдельно,
    в special_topics.

    Args:
        command: uid зрителя и флаг is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        HomeFeedResponse.
    """
    viewer = {
        'user_uid': command.current_user_uid,
        'is_admin': command.is_admin,
    }
    special = [
        await _build_category_topics(uow, category, **viewer)
        for category in await uow.category_repository.list_filtered(
            is_topic=True,
        )
    ]
    regular = [
        await _build_category_topics(uow, category, **viewer)
        for category in await uow.category_repository.list_filtered(
            is_topic=False,
        )
    ]
    candidates = [
        topic
        for category in regular
        for topic in category.topics
        if not topic.is_topic
    ]
    engagement = await uow.topic_repository.get_recent_engagement(
        [topic.id for topic in candidates],
    )

    def by_popularity(topic: TopicSummaryResponse) -> tuple:
        authors, posts = engagement.get(topic.id, (0, 0))
        return (-authors, -posts, *_by_interest(topic))

    special_topics = sorted(
        (
            topic
            for category in special + regular
            for topic in category.topics
            if topic.is_topic
        ),
        key=_by_interest,
    )
    popular = sorted(candidates, key=by_popularity)[:POPULAR_TOPICS_LIMIT]
    return HomeFeedResponse(
        special_categories=special,
        categories=regular,
        special_topics=special_topics,
        popular_topics=popular,
        community_members_count=(
            await uow.user_repository.count_active_users()
            if command.is_admin
            else None
        ),
        today_active_members_count=(
            await uow.user_repository.count_active_since(
                moscow_today_start_utc(),
            )
            if command.is_admin
            else None
        ),
    )


@log
async def handle_get_category_by_id_command(
    command: commands.GetCategoryByIdCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> CategoryTopicsResponse:
    """
    Страница категории со списком видимых тем.

    Args:
        command: category_id, uid и флаг is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        CategoryTopicsResponse, темы по просмотрам.

    Raises:
        EntityNotFoundError: Если категория не найдена.
    """
    category = await require_category(uow, command.category_id)
    return await _build_category_topics(
        uow,
        category,
        user_uid=command.current_user_uid,
        is_admin=command.is_admin,
    )


@log
async def handle_create_category_command(
    command: commands.CreateCategoryCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> CreateCategoryResponse:
    """
    Создаёт категорию в конце выбранной шкалы.

    Args:
        command: title, is_topic, is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        CreateCategoryResponse новой категории.

    Raises:
        PermissionDeniedError: если вызывающий не админ.
        CategoryTitleExistsError: если название занято.
        DomainError: если title пустой.
    """
    require_admin(command.is_admin)

    title = _require_category_title(command.title)
    existing = await uow.category_repository.get_by_title(
        title,
    )
    if existing is not None:
        raise CategoryTitleExistsError(title)

    is_topic = bool(command.is_topic)
    max_position = (
        await uow.category_repository.get_max_position(
            is_topic=is_topic,
        )
    )
    category = Category(
        title=title,
        position=max_position + 1,
        is_topic=is_topic,
    )
    category = await uow.category_repository.add(category)
    await uow.commit()

    logger.info(
        'Создана категория %s is_topic=%s position=%s',
        category.id,
        category.is_topic,
        category.position,
    )
    return CreateCategoryResponse(
        id=category.id,
        title=category.title,
        position=category.position,
        is_topic=category.is_topic,
    )


@log
async def handle_update_category_command(
    command: commands.UpdateCategoryCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> CategoryResponse:
    """
    Меняет название, позицию или шкалу категории (админ).

    Смена is_topic: дыра в старой шкале закрывается,
    категория встаёт в конец новой. Смена position
    внутри шкалы сдвигает соседей по правилам DHO.

    Args:
        command: category_id, title, position, is_topic,
            is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        CategoryResponse обновлённой категории.

    Raises:
        PermissionDeniedError: если вызывающий не админ.
        EntityNotFoundError: если категория не найдена.
        CategoryTitleExistsError: если название занято.
        DomainError: если нет полей для обновления
            или position < 1.
    """
    require_admin(command.is_admin)

    if (
        command.position is None
        and command.is_topic is None
        and command.title is None
    ):
        raise DomainError(
            'Нужно указать title, position или is_topic',
            'EMPTY_UPDATE',
        )

    category = await uow.category_repository.get_by_id(
        command.category_id,
    )
    if category is None:
        raise EntityNotFoundError(
            'Category',
            command.category_id,
        )

    if command.title is not None:
        title = _require_category_title(command.title)
        existing = await uow.category_repository.get_by_title(
            title,
        )
        if (
            existing is not None
            and existing.id != category.id
        ):
            raise CategoryTitleExistsError(title)
        category.title = title

    old_is_topic = bool(category.is_topic)
    old_position = int(category.position)

    if (
        command.is_topic is not None
        and bool(command.is_topic) != old_is_topic
    ):
        new_is_topic = bool(command.is_topic)
        new_position = await handle_scale_transfer(
            uow,
            old_is_topic=old_is_topic,
            old_position=old_position,
            new_is_topic=new_is_topic,
        )
        category.is_topic = new_is_topic
        category.position = new_position
    elif command.position is not None:
        new_position = int(command.position)
        if new_position < 1:
            raise DomainError(
                'Позиция должна быть >= 1',
                'INVALID_POSITION',
            )
        await handle_position_on_update(
            uow,
            category_id=category.id,
            is_topic=old_is_topic,
            old_position=old_position,
            new_position=new_position,
        )
        category.position = new_position

    category = await uow.category_repository.update(category)
    await uow.commit()

    logger.info(
        'Обновлена категория %s title=%s position=%s is_topic=%s',
        category.id,
        category.title,
        category.position,
        category.is_topic,
    )
    return build_category_response(category)


@log
async def handle_delete_category_command(
    command: commands.DeleteCategoryCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> SuccessResponse:
    """
    Удаляет категорию; её темы и сообщения — каскадом в БД.

    Args:
        command: category_id, is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        SuccessResponse.

    Raises:
        PermissionDeniedError: если вызывающий не админ.
        EntityNotFoundError: если категория не найдена.
    """
    require_admin(command.is_admin)
    category = await uow.category_repository.get_by_id(
        command.category_id,
    )
    if category is None:
        raise EntityNotFoundError(
            'Category',
            command.category_id,
        )
    is_topic = bool(category.is_topic)
    position = int(category.position)
    await uow.category_repository.delete(command.category_id)
    await handle_position_on_delete(
        uow,
        is_topic=is_topic,
        deleted_position=position,
    )
    await uow.commit()
    logger.info('Удалена категория %s', command.category_id)
    return SuccessResponse(message='Категория удалена')
