"""Заполняет БД тестовыми пользователями, разделами, категориями и темами.

Повторный запуск ничего не делает (проверка по первому разделу).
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

REPLIES = [
    'Интересная мысль, спасибо!',
    'У меня похожий опыт.',
    'А можно подробнее?',
]


async def seed_test_data() -> None:
    """Создаёт тестовые данные, если их ещё нет."""
    first_section = next(iter(DATA))
    async with UnitOfWork() as uow:
        session = uow.session
        if await uow.section_repository.get_by_title(first_section):
            print('Тестовые данные уже есть, пропуск')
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
        now = utc_now_naive()
        minutes = 0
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
                    minutes += 37
                    created = now - timedelta(minutes=minutes)
                    topic = Topic(
                        title=t_title,
                        position=t_i,
                        category_id=category.id,
                        author_id=author.uid,
                        created_at=created,
                    )
                    session.add(topic)
                    await session.flush()
                    session.add(
                        Post(
                            topic_id=topic.id,
                            author_id=author.uid,
                            body=f'Открываю тему «{t_title}». Делитесь!',
                            is_topic_starter=True,
                            created_at=created,
                        ),
                    )
                    for r_i, text in enumerate(REPLIES[: t_i + 1], 1):
                        session.add(
                            Post(
                                topic_id=topic.id,
                                author_id=users[r_i % len(users)].uid,
                                body=text,
                                created_at=created + timedelta(minutes=r_i),
                            ),
                        )
                    topics_count += 1

        await uow.commit()
        print(
            f'Создано: пользователей {len(users)}, разделов {len(DATA)}, '
            f'категорий {sum(map(len, DATA.values()))}, тем {topics_count}',
        )


if __name__ == '__main__':
    asyncio.run(seed_test_data())
