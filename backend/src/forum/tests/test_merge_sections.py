"""Перенос разделов в категории на настоящем PostgreSQL.

Нужна пустая БД: FORUM_MERGE_TEST_URL=postgresql+asyncpg://... pytest ...
Работает в отдельной схеме внутри транзакции, которую откатывает.
"""

import os
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from forum.infrastructure.scripts.merge_sections import merge_sections


URL = os.getenv('FORUM_MERGE_TEST_URL')

pytestmark = pytest.mark.skipif(not URL, reason='нет FORUM_MERGE_TEST_URL')

ALICE, BOB, CAROL = (uuid.UUID(int=n) for n in (1, 2, 3))

OLD_SCHEMA = f"""
CREATE SCHEMA merge_test;
SET LOCAL search_path TO merge_test;
CREATE TABLE section (
    id bigserial PRIMARY KEY, title varchar NOT NULL UNIQUE,
    position int NOT NULL DEFAULT 0, is_topic bool NOT NULL DEFAULT false);
CREATE INDEX ix_section_id ON section (id);
CREATE TABLE category (
    id bigserial PRIMARY KEY, title varchar NOT NULL UNIQUE,
    position int NOT NULL DEFAULT 0, is_active bool NOT NULL DEFAULT true,
    is_restricted bool NOT NULL DEFAULT false,
    section_id bigint REFERENCES section (id) ON DELETE CASCADE);
CREATE INDEX ix_category_id ON category (id);
CREATE TABLE topic (
    id bigserial PRIMARY KEY, title varchar NOT NULL,
    position int NOT NULL DEFAULT 0, is_active bool NOT NULL DEFAULT true,
    is_restricted bool NOT NULL DEFAULT false,
    category_id bigint NOT NULL,
    CONSTRAINT topic_category_id_fkey
        FOREIGN KEY (category_id) REFERENCES category (id) ON DELETE CASCADE,
    CONSTRAINT uq_topic_category_id_title UNIQUE (category_id, title));
CREATE TABLE category_user_access (
    category_id bigint REFERENCES category (id), user_uid uuid);
CREATE TABLE topic_user_access (
    topic_id bigint REFERENCES topic (id), user_uid uuid,
    PRIMARY KEY (topic_id, user_uid));
INSERT INTO section (id, title, position) VALUES (5, 'Раздел', 1);
INSERT INTO category
    (id, title, position, is_active, is_restricted, section_id)
VALUES (1, 'Открытая', 2, true, false, 5), (2, 'Скрытая', 1, true, true, 5),
       (3, 'Выключенная', 3, false, false, 5),
       (4, 'Без раздела', 1, true, false, NULL);
INSERT INTO topic (id, title, position, category_id)
VALUES (1, 'Привет', 0, 1), (2, 'Привет', 0, 2), (3, 'Тайна', 1, 2),
       (4, 'Архив', 0, 3), (5, 'Сирота', 0, 4);
INSERT INTO category_user_access VALUES (2, '{ALICE}'), (2, '{BOB}');
INSERT INTO topic_user_access VALUES (3, '{BOB}'), (3, '{CAROL}');
"""


@pytest.mark.asyncio
async def test_topics_move_to_sections_and_stay_private():
    engine = create_async_engine(URL)
    async with AsyncSession(engine) as session:
        for statement in OLD_SCHEMA.split(';\n'):
            if statement.strip():
                await session.execute(text(statement))

        assert await merge_sections(session) is True

        topics = {
            row.id: row
            for row in await session.execute(text(
                'SELECT t.*, c.title AS category FROM topic t '
                'JOIN category c ON c.id = t.category_id',
            ))
        }
        assert {i: t.category for i, t in topics.items()} == {
            1: 'Раздел', 2: 'Раздел', 3: 'Раздел', 4: 'Раздел', 5: 'Общий',
        }
        assert topics[1].title == 'Привет'
        assert topics[2].title == 'Привет (Скрытая)'
        order = sorted((1, 2, 3, 4), key=lambda i: topics[i].position)
        assert order == [2, 3, 1, 4]
        # скрытое и выключенное не стало публичным
        assert [i for i in topics if topics[i].is_restricted] == [2, 3]
        assert [i for i in topics if not topics[i].is_active] == [4]
        access = {
            (row.topic_id, row.user_uid)
            for row in await session.execute(
                text('SELECT * FROM topic_user_access'),
            )
        }
        # у Боба был доступ только к теме 3 — тема 2 ему не открылась
        assert access == {(2, ALICE), (3, ALICE), (3, BOB), (3, CAROL)}

        assert await merge_sections(session) is False
        await session.rollback()
    await engine.dispose()
