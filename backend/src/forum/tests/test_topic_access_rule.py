"""Правило видимости тем: Python и SQL отвечают одинаково."""

from itertools import product
from types import SimpleNamespace
from unittest.mock import AsyncMock
import uuid

import pytest
from sqlalchemy import create_engine, select

from forum.adapters.repositories.search import _readable_topic
from forum.domain.models import Category, Topic
from forum.service_layer.access_control import can_read_topic


USER = uuid.uuid4()
# тема включена, категория включена, тема скрыта, USER в whitelist
CASES = list(enumerate(product([True, False], repeat=4), start=1))


def _expected(case, user_uid, is_admin) -> bool:
    topic_on, category_on, restricted, listed = case
    if not topic_on:
        return False
    if is_admin:
        return True
    if not category_on:
        return False
    return not restricted or (listed and user_uid == USER)


def _sql_visible_ids(user_uid, is_admin) -> set[int]:
    """Выполняет условие поиска на SQLite в памяти."""
    with create_engine('sqlite://').begin() as conn:
        for ddl in (
            'CREATE TABLE category (id int, is_active bool)',
            'CREATE TABLE topic (id int, category_id int,'
            ' is_active bool, is_restricted bool)',
            'CREATE TABLE topic_user_access'
            ' (topic_id int, user_uid text)',
        ):
            conn.exec_driver_sql(ddl)
        for num, (topic_on, category_on, restricted, listed) in CASES:
            conn.exec_driver_sql(
                'INSERT INTO category VALUES (?, ?)', (num, category_on),
            )
            conn.exec_driver_sql(
                'INSERT INTO topic VALUES (?, ?, ?, ?)',
                (num, num, topic_on, restricted),
            )
            if listed:
                conn.exec_driver_sql(
                    'INSERT INTO topic_user_access VALUES (?, ?)',
                    (num, USER.hex),
                )
        return set(
            conn.scalars(
                select(Topic.id)
                .join(Category, Category.id == Topic.category_id)
                .where(_readable_topic(user_uid, is_admin)),
            ),
        )


@pytest.mark.asyncio
@pytest.mark.parametrize('is_admin', [False, True])
@pytest.mark.parametrize(
    'user_uid', [None, USER, uuid.uuid4()], ids=['guest', 'user', 'other'],
)
async def test_python_and_sql_rules_match(user_uid, is_admin):
    expected, python = set(), set()
    for num, case in CASES:
        topic_on, category_on, restricted, listed = case
        uow = AsyncMock()
        uow.content_acl_repository.user_has_topic_access.return_value = (
            listed and user_uid == USER
        )
        visible = await can_read_topic(
            uow,
            SimpleNamespace(
                id=num,
                category_id=num,
                is_active=topic_on,
                is_restricted=restricted,
            ),
            SimpleNamespace(id=num, is_active=category_on),
            user_uid=user_uid,
            is_admin=is_admin,
        )
        if visible:
            python.add(num)
        if _expected(case, user_uid, is_admin):
            expected.add(num)
    assert python == expected
    assert _sql_visible_ids(user_uid, is_admin) == expected
