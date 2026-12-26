"""Тесты удаления категорий и тем с сайта (только админ)."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from forum.domain import commands
from forum.domain.exceptions import (
    EntityNotFoundError,
    PermissionDeniedError,
)
from forum.infrastructure.scripts import ensure_default_category as script
from forum.service_layer.handlers.acl import handle_delete_topic_command
from forum.service_layer.handlers.categories import (
    handle_delete_category_command,
)


@pytest.mark.asyncio
async def test_delete_category_closes_position_gap():
    uow = AsyncMock()
    uow.category_repository.get_by_id.return_value = SimpleNamespace(
        id=3, position=2, is_topic=True,
    )
    await handle_delete_category_command(
        commands.DeleteCategoryCommand(category_id=3, is_admin=True),
        uow,
    )
    uow.category_repository.delete.assert_awaited_once_with(3)
    uow.category_repository.shift_positions_down.assert_awaited_once_with(
        is_topic=True,
        after_position=2,
    )
    uow.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_delete_topic():
    uow = AsyncMock()
    uow.topic_repository.delete.return_value = True
    await handle_delete_topic_command(
        commands.DeleteTopicCommand(topic_id=5, is_admin=True),
        uow,
    )
    uow.topic_repository.delete.assert_awaited_once_with(5)
    uow.commit.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('is_admin', 'error'),
    [(False, PermissionDeniedError), (True, EntityNotFoundError)],
)
async def test_delete_rejects_non_admin_and_missing(is_admin, error):
    uow = AsyncMock()
    uow.category_repository.get_by_id.return_value = None
    uow.topic_repository.delete.return_value = False
    with pytest.raises(error):
        await handle_delete_category_command(
            commands.DeleteCategoryCommand(category_id=1, is_admin=is_admin),
            uow,
        )
    with pytest.raises(error):
        await handle_delete_topic_command(
            commands.DeleteTopicCommand(topic_id=1, is_admin=is_admin),
            uow,
        )
    uow.category_repository.delete.assert_not_awaited()
    uow.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(('existing', 'created'), [([], 1), (['Другая'], 0)])
async def test_default_category_only_for_empty_forum(existing, created):
    uow = AsyncMock()
    uow.category_repository.get_by_position.return_value = None
    uow.category_repository.get_all.return_value = existing
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=uow)
    context.__aexit__ = AsyncMock(return_value=False)
    with patch.object(script, 'UnitOfWork', return_value=context):
        await script.ensure_default_category()
    assert uow.category_repository.add.await_count == created
