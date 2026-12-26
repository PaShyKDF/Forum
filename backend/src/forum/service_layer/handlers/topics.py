from datetime import datetime, timedelta
import uuid

from general.logger import log, logger

from forum.config import configuration
from forum.domain import commands
from forum.domain.exceptions import (
    DomainError,
    EditWindowExpiredError,
    PermissionDeniedError,
    TopicTitleExistsError,
)
from forum.domain.models import Post, Topic
from forum.domain.schemas.categories import TopicSummaryResponse
from forum.domain.schemas.topics import (
    CreateTopicResponse,
    TopicDetailResponse,
    UpdateTopicTitleResponse,
)
from forum.service_layer import unit_of_work
from forum.service_layer.access_control import (
    filter_visible_topics,
    require_category,
    require_topic_read,
)
from forum.service_layer.assemblers import (
    build_topic_detail,
    can_edit_topic_title,
)
from forum.service_layer.handlers.posts import (
    handle_get_topic_posts_command,
)
from forum.service_layer.handlers.spam_guard import (
    check_topic_limits,
)
from forum.service_layer.handlers.topic_summaries import (
    build_topic_summaries,
)
from forum.service_layer.message_body import (
    prepare_message_body,
)
from forum.service_layer.timeutils import (
    moscow_today,
    utc_now_naive,
)


def _viewer_key(
    user_uid: uuid.UUID | None,
    anon_id: str | None,
) -> str | None:
    """
    Собирает ключ зрителя для дедупликации просмотров.

    Args:
        user_uid: uid авторизованного или None.
        anon_id: cookie гостя или None.

    Returns:
        u:<uid>, a:<anon_id> или None без идентификатора.
    """
    if user_uid is not None:
        return f'u:{user_uid}'
    if anon_id:
        return f'a:{anon_id}'
    return None


def _require_title(title: str) -> str:
    """
    Нормализует название темы.

    Args:
        title: Исходное название.

    Returns:
        Непустая строка после strip.

    Raises:
        DomainError: Если название пустое.
    """
    cleaned = title.strip()
    if not cleaned:
        raise DomainError(
            'Название темы не может быть пустым',
            'EMPTY_TITLE',
        )
    return cleaned


def _require_body(body: str) -> str:
    """
    Нормализует и проверяет текст первого сообщения.

    Args:
        body: Исходный текст сообщения.

    Returns:
        Готовый к сохранению текст.

    Raises:
        DomainError: Если текст пуст или слишком длинный.
    """
    return prepare_message_body(body, max_length=20000)


@log
async def handle_get_topics_command(
    command: commands.GetTopicsCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> list[TopicSummaryResponse]:
    """
    Список видимых тем с фильтрами и статистикой.

    filter_by=active — последнее сообщение ≤ 7 дней.
    filter_by=participated — темы с постами текущего
    пользователя.

    Args:
        command: category_id, is_topic, filter_by,
            uid и is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        Список TopicSummaryResponse.
    """
    if command.filter_by == 'active':
        topics = await uow.topic_repository.list_active_recent()
    elif command.filter_by == 'participated':
        if command.current_user_uid is None:
            topics = []
        else:
            topics = await uow.topic_repository.list_participated(
                command.current_user_uid,
            )
    else:
        topics = await uow.topic_repository.list_filtered(
            category_id=command.category_id,
            is_topic=command.is_topic,
        )
    topics = await filter_visible_topics(
        uow,
        topics,
        user_uid=command.current_user_uid,
        is_admin=command.is_admin,
    )
    summaries = await build_topic_summaries(uow, topics)
    if command.is_admin:
        for item in summaries:
            item.can_manage = True
    logger.info('Найдено тем: %s', len(summaries))
    return summaries


@log
async def handle_get_topic_by_id_command(
    command: commands.GetTopicByIdCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> TopicDetailResponse:
    """
    Страница темы: метаданные и корневые сообщения.

    Args:
        command: topic_id, page, page_size, uid и
            is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        TopicDetailResponse с пагинацией постов.

    Raises:
        EntityNotFoundError: Если тема недоступна или
            не найдена.
    """
    topic = await require_topic_read(
        uow,
        command.topic_id,
        user_uid=command.current_user_uid,
        is_admin=command.is_admin,
    )

    posts_page = await handle_get_topic_posts_command(
        commands.GetTopicPostsCommand(
            topic_id=command.topic_id,
            page=command.page,
            page_size=command.page_size,
            current_user_uid=command.current_user_uid,
            is_admin=command.is_admin,
        ),
        uow,
    )

    logger.info(
        'Тема %s: сообщений на странице=%s',
        topic.id,
        len(posts_page.items),
    )
    return build_topic_detail(
        topic,
        posts_page,
        can_manage=command.is_admin,
        current_user_uid=command.current_user_uid,
        posts_count=(
            await uow.topic_repository.get_posts_counts([topic.id])
        ).get(topic.id, 0),
    )


@log
async def handle_get_sitemap_topics_command(
    command: commands.GetSitemapTopicsCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> list[tuple[int, int, datetime]]:
    """
    Темы для карты сайта: только видимые гостю.

    Args:
        command: без параметров.
        uow: Unit of Work текущего запроса.

    Returns:
        Список (topic_id, category_id, последнее изменение).
    """
    return await uow.topic_repository.list_for_sitemap()


@log
async def handle_update_topic_title_command(
    command: commands.UpdateTopicTitleCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> UpdateTopicTitleResponse:
    """
    Меняет название темы автором в окне редактирования.

    Args:
        command: topic_id, author_id, title и is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        UpdateTopicTitleResponse с новым title.

    Raises:
        EntityNotFoundError: Если тема недоступна или
            не найдена.
        PermissionDeniedError: Если вызывающий не автор.
        EditWindowExpiredError: Если окно редактирования
            истекло.
        TopicTitleExistsError: Если название занято в
            категории.
        DomainError: Если title пустой.
    """
    topic = await require_topic_read(
        uow,
        command.topic_id,
        user_uid=command.author_id,
        is_admin=command.is_admin,
    )

    if topic.author_id != command.author_id:
        raise PermissionDeniedError(
            'Можно менять название только своей темы',
        )

    hours = configuration.discussions.topic_edit_window_hours
    deadline = topic.created_at + timedelta(hours=hours)
    if datetime.now() > deadline:
        raise EditWindowExpiredError(hours)

    title = _require_title(command.title)
    existing = (
        await uow.topic_repository.get_by_category_and_title(
            topic.category_id,
            title,
        )
    )
    if existing is not None and existing.id != topic.id:
        raise TopicTitleExistsError(title)

    topic.title = title
    topic = await uow.topic_repository.update(topic)
    await uow.commit()

    logger.info(
        'Название темы %s изменено на «%s»',
        topic.id,
        topic.title,
    )
    return UpdateTopicTitleResponse(
        id=topic.id,
        title=topic.title,
        can_edit_title=can_edit_topic_title(
            topic,
            command.author_id,
        ),
    )


@log
async def handle_create_topic_command(
    command: commands.CreateTopicCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> CreateTopicResponse:
    """
    Создаёт тему и первое сообщение в категории.

    Args:
        command: category_id, author_id, title, body,
            description, is_restricted, is_closed,
            allowed_user_uids и is_admin.
        uow: Unit of Work текущего запроса.

    Returns:
        CreateTopicResponse с id новой темы.

    Raises:
        EntityNotFoundError: Если категория не найдена.
        TopicTitleExistsError: Если название занято.
        DomainError: Пустые title/body или создание
            скрытой/закрытой темы не-админом.
        RateLimitExceededError: Если превышены лимиты
            создания тем.
    """
    category = await require_category(uow, command.category_id)

    is_restricted = bool(command.is_restricted)
    is_closed = bool(command.is_closed)
    allowed_uids = list(command.allowed_user_uids or [])
    if is_restricted or allowed_uids:
        if not command.is_admin:
            raise DomainError(
                'Только администратор может создавать '
                'скрытые темы',
                'PERMISSION_DENIED',
            )
    if is_closed and not command.is_admin:
        raise DomainError(
            'Только администратор может создавать '
            'темы только для чтения',
            'PERMISSION_DENIED',
        )

    await check_topic_limits(uow, command.author_id)

    title = _require_title(command.title)
    body = _require_body(command.body)
    description = None
    if command.description is not None:
        description = command.description.strip() or None

    existing = (
        await uow.topic_repository.get_by_category_and_title(
            command.category_id,
            title,
        )
    )
    if existing is not None:
        raise TopicTitleExistsError(title)

    max_position = (
        await uow.topic_repository.get_max_position(
            command.category_id,
        )
    )
    topic = Topic(
        category_id=command.category_id,
        author_id=command.author_id,
        title=title,
        description=description,
        position=max_position + 1,
        is_restricted=is_restricted,
        is_closed=is_closed,
    )
    topic = await uow.topic_repository.add(topic)

    if is_restricted and allowed_uids:
        await uow.content_acl_repository.set_topic_users(
            topic.id,
            allowed_uids,
        )

    post = Post(
        topic_id=topic.id,
        author_id=command.author_id,
        body=body,
        reply_to_post_id=None,
        quoted_post_id=None,
        is_topic_starter=True,
    )
    await uow.post_repository.add(post)
    await uow.commit()

    logger.info(
        'Создана тема %s в категории %s restricted=%s',
        topic.id,
        category.id,
        is_restricted,
    )
    return CreateTopicResponse(
        id=topic.id,
        title=topic.title,
        category_id=topic.category_id,
    )


@log
async def handle_record_topic_view_command(
    command: commands.RecordTopicViewCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> bool:
    """
    Засчитывает первый просмотр темы зрителем за сутки.

    Собирает viewer_key, пишет topic_view и при новой
    записи увеличивает Topic.views_count.

    Args:
        command: topic_id, user_uid и/или anon_id.
        uow: Unit of Work текущего запроса.

    Returns:
        True, если просмотр засчитан впервые за день.
    """
    viewer_key = _viewer_key(
        command.user_uid,
        command.anon_id,
    )
    if viewer_key is None:
        return False

    recorded = (
        await uow.topic_view_repository.record_daily_view(
            topic_id=command.topic_id,
            viewer_key=viewer_key,
            user_id=command.user_uid,
            anon_id=(
                None
                if command.user_uid is not None
                else command.anon_id
            ),
            view_date=moscow_today(),
            viewed_at=utc_now_naive(),
        )
    )
    await uow.commit()
    return recorded
