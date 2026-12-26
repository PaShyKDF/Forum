"""Заполняет БД тестовыми пользователями, категориями и темами.

Темам ставятся тестовые описания; добавляется тема с очень длинными
текстами для проверки обрезки в карточках.

Повторный запуск новых данных не создаёт (проверка по первой категории),
но заново раскладывает даты тем и сообщений по уровням активности
(fresh / warm / quiet) и ставит состояния для значков меток.
Пользователи только в БД, без Keycloak: войти под ними нельзя.
"""

import asyncio
import uuid
from datetime import timedelta

from sqlalchemy import func, select

from forum.domain.models import Category, Post, Topic, User
from forum.infrastructure.scripts.seed_texts import (
    story_body,
    topic_description,
)
from forum.service_layer.handlers.auth import make_initials
from forum.service_layer.timeutils import utc_now_naive
from forum.service_layer.unit_of_work import UnitOfWork


USERS = [
    ('anna_test', 'Анна Смирнова'),
    ('ivan_test', 'Иван Петров'),
    ('olga_test', 'Ольга Кузнецова'),
]
# От лица кого пишутся рассказы в первых сообщениях (род глаголов).
FEMALE_USERS = {'anna_test', 'olga_test'}
# Первое сообщение короче — заменяется рассказом (старые были в 1 строку).
STORY_MIN_WORDS = 500


def _user_uid(username: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_DNS, f'{username}.forum.test')


FEMALE_UIDS = {_user_uid(name) for name in FEMALE_USERS}

# категория -> темы
DATA = {
    'Знакомство': ['Привет всем!', 'Как я нашёл форум'],
    'Психология отношений': [
        'Как договариваться о быте',
        'Ревность',
        'Дружба на расстоянии',
        'Как заводить друзей',
    ],
    'Саморазвитие': [
        'Утренние ритуалы',
        'Как бросить откладывать',
        'С чего начать медитировать',
        'Планы на год',
        'Ведение дневника',
    ],
    'Здоровье и тело': [
        'Бессонница',
        'Сколько нужно спать',
        'Йога дома',
        'Прогулки каждый день',
    ],
    'Творчество': ['Покажите свои работы', 'Скетчинг для новичков'],
    'Книги и фильмы': [
        'Что читаете сейчас?',
        'Книги о психологии',
        'Фильмы, которые меняют взгляд',
    ],
    'Вопросы и ответы': ['Как оформить сообщение', 'Как найти тему'],
    'Оффтоп': ['Музыка под настроение', 'Котики'],
}

# Специальная категория (is_topic=True) для блока над популярными темами.
SPECIAL_DATA = {
    'Важное': ['Правила общения на форуме', 'Как устроен форум'],
}

CATEGORY_TITLES = [*DATA, *SPECIAL_DATA]


# Возраст тем категории (дни) по кругу: свежая / недавняя / тихая —
# при порогах FORUM_ACTIVITY_FRESH_DAYS=7, WARM_DAYS=30 дают три цвета метки.
AGE_DAYS_CYCLE = (0.2, 12, 50)
CLOSED_TOPICS = {'Ревность', 'Бессонница'}
PINNED_TOPICS = {'Как оформить сообщение', 'Привет всем!'}

THREAD_REPLIES = [
    'Согласна, у нас так же.',
    'Попробуйте обсудить это спокойно, без спешки.',
    'Спасибо, очень помогло!',
    'А как вы к этому пришли?',
]

# Тема с очень длинными названием, описанием и первым сообщением —
# проверка обрезки в карточках.
LONG_TOPIC_CATEGORY = 'Оффтоп'
LONG_TOPIC_TITLE = (
    'Очень длинное название темы, которое не помещается в карточку '
    'и должно аккуратно обрезаться многоточием через две строки текста'
)
LONG_TOPIC_DESCRIPTION = (
    'Длинное описание для проверки вёрстки. ' * 12
) + 'Сверхдлинноеслово' * 6
LONG_TOPIC_BODY = (
    'Первое сообщение темы с большим количеством текста. ' * 20
) + 'https://example.com/' + 'очень-длинная-ссылка-' * 10


REPLIES = [
    'Интересная мысль, спасибо!',
    'У меня похожий опыт.',
    'А можно подробнее?',
]


async def _ensure_thread_replies(session) -> int:
    """
    Добавляет ветки ответов к первому корневому ответу тестовых тем.

    Число ответов в ветке 1–4 по кругу, авторы по кругу из USERS —
    так стопка аватаров у «N ответов» бывает из 1, 2 и 3 человек.
    Ветку, где ответы уже есть, не трогает.

    Args:
        session: открытая сессия UoW.

    Returns:
        Число добавленных ответов.
    """
    users = [
        uuid.uuid5(uuid.NAMESPACE_DNS, f'{username}.forum.test')
        for username, _ in USERS
    ]
    topics = (await session.scalars(
        select(Topic)
        .join(Category, Category.id == Topic.category_id)
        .where(Category.title.in_(CATEGORY_TITLES))
        .order_by(Topic.id),
    )).all()
    added = 0
    for t_i, topic in enumerate(topics):
        root = await session.scalar(
            select(Post)
            .where(
                Post.topic_id == topic.id,
                Post.reply_to_post_id.is_(None),
                Post.is_topic_starter.is_(False),
            )
            .order_by(Post.id)
            .limit(1),
        )
        if root is None or await session.scalar(
            select(func.count(Post.id)).where(Post.reply_to_post_id == root.id),
        ):
            continue
        for r_i in range(1 + t_i % 4):
            session.add(
                Post(
                    topic_id=topic.id,
                    author_id=users[(t_i + r_i) % len(users)],
                    reply_to_post_id=root.id,
                    body=THREAD_REPLIES[r_i],
                ),
            )
            added += 1
    await session.flush()
    return added


async def _add_topics(session, category, topics, *, shift=0) -> None:
    """
    Создаёт темы категории: рассказ в первом сообщении и ответы.

    Args:
        session: открытая сессия UoW.
        category: сохранённая Category.
        topics: названия тем.
        shift: сдвиг автора и абзацев, чтобы категории различались.
    """
    for t_i, title in enumerate(topics, 1):
        author = _user_uid(USERS[(t_i + shift) % len(USERS)][0])
        topic = Topic(
            title=title,
            description=topic_description(title),
            position=t_i,
            category_id=category.id,
            author_id=author,
        )
        session.add(topic)
        await session.flush()
        session.add(
            Post(
                topic_id=topic.id,
                author_id=author,
                body=story_body(
                    title,
                    t_i + shift,
                    female=author in FEMALE_UIDS,
                ),
                is_topic_starter=True,
            ),
        )
        for r_i, text in enumerate(REPLIES[: t_i + 1], 1):
            session.add(
                Post(
                    topic_id=topic.id,
                    author_id=_user_uid(USERS[r_i % len(USERS)][0]),
                    body=text,
                ),
            )
    await session.flush()


async def _ensure_special_category(session) -> bool:
    """
    Создаёт специальную категорию SPECIAL_DATA с темами, если её нет.

    Args:
        session: открытая сессия UoW.

    Returns:
        True, если категория была создана.
    """
    created = False
    for title, topics in SPECIAL_DATA.items():
        if await session.scalar(
            select(Category.id).where(Category.title == title),
        ):
            continue
        position = await session.scalar(
            select(func.coalesce(func.max(Category.position), 0)).where(
                Category.is_topic.is_(True),
            ),
        )
        category = Category(title=title, position=position + 1, is_topic=True)
        session.add(category)
        await session.flush()
        await _add_topics(session, category, topics)
        created = True
    return created


async def _ensure_topic_texts(session) -> int:
    """
    Описания и первые сообщения-рассказы тестовых тем, плюс длинная тема.

    Трогает только темы тестовых категорий (DATA) от тестовых
    пользователей — темы реальных людей не меняются. Идемпотентно:
    описание ставится, если отличается, рассказ — если первое
    сообщение короче STORY_MIN_WORDS слов.

    Args:
        session: открытая сессия UoW.

    Returns:
        Число тем, у которых изменились описание или первое сообщение.
    """
    test_uids = [_user_uid(username) for username, _ in USERS]
    topics = (await session.scalars(
        select(Topic)
        .join(Category, Category.id == Topic.category_id)
        .where(
            Category.title.in_(CATEGORY_TITLES),
            Topic.author_id.in_(test_uids),
            Topic.title != LONG_TOPIC_TITLE,
        )
        .order_by(Topic.id),
    )).all()
    changed = 0
    for index, topic in enumerate(topics):
        touched = False
        description = topic_description(topic.title)
        if topic.description != description:
            topic.description = description
            touched = True
        starter = await session.scalar(
            select(Post).where(
                Post.topic_id == topic.id,
                Post.is_topic_starter.is_(True),
            ),
        )
        if starter is not None and (
            len((starter.body or '').split()) < STORY_MIN_WORDS
        ):
            starter.body = story_body(
                topic.title,
                index,
                female=starter.author_id in FEMALE_UIDS,
            )
            touched = True
        changed += touched

    category = await session.scalar(
        select(Category).where(Category.title == LONG_TOPIC_CATEGORY),
    )
    if category is not None and not await session.scalar(
        select(Topic.id).where(Topic.title == LONG_TOPIC_TITLE),
    ):
        author = _user_uid(USERS[0][0])
        position = await session.scalar(
            select(func.coalesce(func.max(Topic.position), 0)).where(
                Topic.category_id == category.id,
            ),
        )
        topic = Topic(
            title=LONG_TOPIC_TITLE,
            description=LONG_TOPIC_DESCRIPTION,
            position=position + 1,
            category_id=category.id,
            author_id=author,
        )
        session.add(topic)
        await session.flush()
        session.add(
            Post(
                topic_id=topic.id,
                author_id=author,
                body=LONG_TOPIC_BODY,
                is_topic_starter=True,
            ),
        )
    await session.flush()
    return changed


async def _spread_dates(session) -> int:
    """
    Раскладывает даты тестовых тем и сообщений по уровням активности.

    Категории по порядку получают возраст из AGE_DAYS_CYCLE, темы внутри
    категории — ещё +2 дня на каждую следующую, ответы — +1 час к старту.

    Args:
        session: открытая сессия UoW.

    Returns:
        Число обновлённых тем.
    """
    now = utc_now_naive()
    updated = 0
    for c_i, c_title in enumerate(CATEGORY_TITLES):
        category = await session.scalar(
            select(Category).where(Category.title == c_title),
        )
        if category is None:
            continue
        base_days = AGE_DAYS_CYCLE[c_i % len(AGE_DAYS_CYCLE)]
        topics = (await session.scalars(
            select(Topic)
            .where(Topic.category_id == category.id)
            .order_by(Topic.position),
        )).all()
        for t_i, topic in enumerate(topics):
            created = now - timedelta(days=base_days + 2 * t_i)
            topic.created_at = created
            topic.is_closed = topic.title in CLOSED_TOPICS
            topic.is_pinned = topic.title in PINNED_TOPICS
            if not topic.views_count:
                # разные просмотры — чтобы было видно сортировку по интересу
                topic.views_count = (topic.id * 37) % 200 + 1
            posts = (await session.scalars(
                select(Post)
                .where(Post.topic_id == topic.id)
                .order_by(Post.id),
            )).all()
            for p_i, post in enumerate(posts):
                post.created_at = created + timedelta(hours=p_i)
            updated += 1
    return updated


async def seed_test_data() -> None:
    """Создаёт тестовые данные, если их ещё нет, и раскладывает даты."""
    first_category = next(iter(DATA))
    async with UnitOfWork() as uow:
        session = uow.session
        if await uow.category_repository.get_by_title(first_category):
            special = await _ensure_special_category(session)
            added = await _ensure_thread_replies(session)
            described = await _ensure_topic_texts(session)
            updated = await _spread_dates(session)
            await uow.commit()
            print(
                'Тестовые данные уже есть; '
                f'спец. категория создана: {special}; '
                f'ответов в ветках добавлено {added}, '
                f'описаний и рассказов обновлено в {described} темах, '
                f'даты обновлены у {updated} тем',
            )
            return

        for username, name in USERS:
            uid = uuid.uuid5(uuid.NAMESPACE_DNS, f'{username}.forum.test')
            user = await session.get(User, uid)
            if user is None:
                user = User(
                    uid=uid,
                    username=username,
                    email=f'{username}@example.com',
                    display_name=name,
                    initials=make_initials(name),
                )
                session.add(user)
        await session.flush()

        last_position = await session.scalar(
            select(func.coalesce(func.max(Category.position), 0)).where(
                Category.is_topic.is_(False),
            ),
        )
        for c_i, (title, topics) in enumerate(DATA.items(), 1):
            category = Category(title=title, position=last_position + c_i)
            session.add(category)
            await session.flush()
            await _add_topics(session, category, topics, shift=c_i)

        await _ensure_special_category(session)
        await _ensure_thread_replies(session)
        await _ensure_topic_texts(session)
        await _spread_dates(session)
        await uow.commit()
        print(
            f'Создано: пользователей {len(USERS)}, категорий {len(DATA)}, '
            f'тем {sum(map(len, DATA.values()))}',
        )


if __name__ == '__main__':
    asyncio.run(seed_test_data())
