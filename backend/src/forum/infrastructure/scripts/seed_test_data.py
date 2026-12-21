"""Заполняет БД тестовыми пользователями, разделами, категориями и темами.

Повторный запуск новых данных не создаёт (проверка по первому разделу),
но заново раскладывает даты тем и сообщений по уровням активности
(fresh / warm / quiet) и ставит состояния для значков меток.
Пользователи только в БД, без Keycloak: войти под ними нельзя.
"""

import asyncio
import uuid
from datetime import timedelta

from sqlalchemy import func, select

from forum.domain.models import Category, Post, Section, Topic, User
from forum.service_layer.handlers.auth import make_initials
from forum.service_layer.timeutils import utc_now_naive
from forum.service_layer.unit_of_work import UnitOfWork


USERS = [
    ('anna_test', 'Анна Смирнова'),
    ('ivan_test', 'Иван Петров'),
    ('olga_test', 'Ольга Кузнецова'),
]

# раздел -> категория -> темы
DATA = {
    'Знакомство': {
        'Расскажите о себе': ['Привет всем!', 'Как я нашёл форум'],
    },
    'Психология отношений': {
        'Пары и семья': ['Как договариваться о быте', 'Ревность'],
        'Дружба': ['Дружба на расстоянии', 'Как заводить друзей'],
    },
    'Саморазвитие': {
        'Привычки': ['Утренние ритуалы', 'Как бросить откладывать'],
        'Медитация': ['С чего начать медитировать'],
        'Цели и планы': ['Планы на год', 'Ведение дневника'],
    },
    'Здоровье и тело': {
        'Сон': ['Бессонница', 'Сколько нужно спать'],
        'Движение': ['Йога дома', 'Прогулки каждый день'],
    },
    'Творчество': {
        'Рисование': ['Покажите свои работы', 'Скетчинг для новичков'],
    },
    'Книги и фильмы': {
        'Книги': ['Что читаете сейчас?', 'Книги о психологии'],
        'Фильмы': ['Фильмы, которые меняют взгляд'],
    },
    'Вопросы и ответы': {
        'Вопросы по форуму': ['Как оформить сообщение', 'Как найти тему'],
        # ровно одна тема: проверка автоперехода в тему
        'Одна тема (проверка)': ['Единственная тема категории'],
    },
    'Оффтоп': {
        'Обо всём': ['Музыка под настроение', 'Котики'],
    },
}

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
    titles = [c for categories in DATA.values() for c in categories]
    topics = (await session.scalars(
        select(Topic)
        .join(Category, Category.id == Topic.category_id)
        .where(Category.title.in_(titles))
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
    titles = [c for categories in DATA.values() for c in categories]
    updated = 0
    for c_i, c_title in enumerate(titles):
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
    first_section = next(iter(DATA))
    async with UnitOfWork() as uow:
        session = uow.session
        if await uow.section_repository.get_by_title(first_section):
            added = await _ensure_thread_replies(session)
            updated = await _spread_dates(session)
            await uow.commit()
            print(
                f'Тестовые данные уже есть; ответов в ветках добавлено {added}, '
                f'даты обновлены у {updated} тем',
            )
            return

        users = []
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
            users.append(user)
        await session.flush()

        section_pos = await session.scalar(
            select(func.coalesce(func.max(Section.position), 0)).where(
                Section.is_topic.is_(False),
            ),
        )
        topics_count = 0
        for s_i, (s_title, categories) in enumerate(DATA.items(), 1):
            section = Section(title=s_title, position=section_pos + s_i)
            session.add(section)
            await session.flush()
            for c_i, (c_title, topics) in enumerate(categories.items(), 1):
                category = Category(
                    title=c_title,
                    description=f'Тестовая категория «{c_title}»',
                    position=c_i,
                    section_id=section.id,
                )
                session.add(category)
                await session.flush()
                for t_i, t_title in enumerate(topics, 1):
                    author = users[(t_i + c_i) % len(users)]
                    topic = Topic(
                        title=t_title,
                        position=t_i,
                        category_id=category.id,
                        author_id=author.uid,
                    )
                    session.add(topic)
                    await session.flush()
                    session.add(
                        Post(
                            topic_id=topic.id,
                            author_id=author.uid,
                            body=f'Открываю тему «{t_title}». Делитесь!',
                            is_topic_starter=True,
                        ),
                    )
                    for r_i, text in enumerate(REPLIES[: t_i + 1], 1):
                        session.add(
                            Post(
                                topic_id=topic.id,
                                author_id=users[r_i % len(users)].uid,
                                body=text,
                            ),
                        )
                    topics_count += 1

        await session.flush()
        await _ensure_thread_replies(session)
        await _spread_dates(session)
        await uow.commit()
        print(
            f'Создано: пользователей {len(users)}, разделов {len(DATA)}, '
            f'категорий {sum(map(len, DATA.values()))}, тем {topics_count}',
        )


if __name__ == '__main__':
    asyncio.run(seed_test_data())
