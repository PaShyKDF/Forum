"""Разовый перенос схемы: разделы становятся категориями.

Темы переезжают из старых категорий в их разделы, таблица section
переименовывается в category (id сохраняются), старые категории
удаляются. Запускается до автогенерации миграций: иначе Alembic увидит
только удаление таблиц и темы потеряют свои разделы.

Всё в одной транзакции; без таблицы section скрипт ничего не делает.
"""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from forum.service_layer.unit_of_work import UnitOfWork


STATEMENTS = (
    # Категории без раздела — в «Общий»
    """
    INSERT INTO section (title, position)
    SELECT 'Общий', (
        SELECT coalesce(max(position), 0) + 1 FROM section WHERE NOT is_topic
    )
    WHERE EXISTS (SELECT 1 FROM category WHERE section_id IS NULL)
    ON CONFLICT (title) DO NOTHING
    """,
    """
    UPDATE category
    SET section_id = (SELECT id FROM section WHERE title = 'Общий')
    WHERE section_id IS NULL
    """,
    # Доступ к скрытой категории переходит на каждую её тему. Кому были
    # открыты только отдельные темы категории, остаются при них.
    """
    INSERT INTO topic_user_access (topic_id, user_uid)
    SELECT t.id, ca.user_uid
    FROM topic t
    JOIN category c ON c.id = t.category_id AND c.is_restricted
    JOIN category_user_access ca ON ca.category_id = c.id
    WHERE NOT EXISTS (
        SELECT 1
        FROM topic_user_access ta
        JOIN topic other ON other.id = ta.topic_id
        WHERE other.category_id = c.id AND ta.user_uid = ca.user_uid
    )
    """,
    """
    UPDATE topic t
    SET is_restricted = t.is_restricted OR c.is_restricted,
        is_active = t.is_active AND c.is_active
    FROM category c
    WHERE c.id = t.category_id AND (c.is_restricted OR NOT c.is_active)
    """,
    'ALTER TABLE topic DROP CONSTRAINT topic_category_id_fkey',
    'ALTER TABLE topic DROP CONSTRAINT uq_topic_category_id_title',
    # Одноимённые темы одного раздела: ко второй и далее — имя категории
    """
    UPDATE topic t
    SET title = t.title || ' (' || d.category_title || ')'
    FROM (
        SELECT t2.id, c.title AS category_title, row_number() OVER (
            PARTITION BY c.section_id, t2.title ORDER BY t2.id
        ) AS n
        FROM topic t2 JOIN category c ON c.id = t2.category_id
    ) d
    WHERE d.id = t.id AND d.n > 1
    """,
    """
    UPDATE topic t
    SET category_id = m.section_id, position = m.position
    FROM (
        SELECT t2.id, c.section_id, row_number() OVER (
            PARTITION BY c.section_id
            ORDER BY c.position, c.id, t2.position, t2.id
        ) - 1 AS position
        FROM topic t2 JOIN category c ON c.id = t2.category_id
    ) m
    WHERE m.id = t.id
    """,
    'DROP TABLE category_user_access',
    'DROP TABLE category',
    'ALTER TABLE section RENAME TO category',
    'ALTER SEQUENCE section_id_seq RENAME TO category_id_seq',
    'ALTER INDEX section_pkey RENAME TO category_pkey',
    'ALTER INDEX section_title_key RENAME TO category_title_key',
    'ALTER INDEX ix_section_id RENAME TO ix_category_id',
    """
    ALTER TABLE topic
    ADD CONSTRAINT topic_category_id_fkey
        FOREIGN KEY (category_id) REFERENCES category (id) ON DELETE CASCADE,
    ADD CONSTRAINT uq_topic_category_id_title UNIQUE (category_id, title)
    """,
)


async def merge_sections(session: AsyncSession) -> bool:
    """
    Превращает разделы в категории, если это ещё не сделано.

    Args:
        session: открытая сессия; commit делает вызывающий.

    Returns:
        True, если перенос выполнен.
    """
    if await session.scalar(text("SELECT to_regclass('section')")) is None:
        return False
    for statement in STATEMENTS:
        await session.execute(text(statement))
    return True


async def main() -> None:
    """Выполняет перенос на основной БД."""
    async with UnitOfWork() as uow:
        merged = await merge_sections(uow.session)
        await uow.commit()
    print(
        'Разделы перенесены в категории'
        if merged
        else 'Перенос разделов не нужен',
    )


if __name__ == '__main__':
    asyncio.run(main())
