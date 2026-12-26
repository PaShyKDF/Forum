"""Тесты переключателя «специальная тема» (только админ)."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from forum.domain import commands
from forum.domain.exceptions import (
    EntityNotFoundError,
    PermissionDeniedError,
)
from forum.service_layer.handlers.acl import (
    handle_set_topic_special_command,
)


@pytest.mark.asyncio
@pytest.mark.parametrize('flag', [True, False])
async def test_admin_sets_flag(flag):
    topic = SimpleNamespace(id=5, is_topic=not flag)
    uow = AsyncMock()
    uow.topic_repository.get_by_id.return_value = topic
    await handle_set_topic_special_command(
        commands.SetTopicSpecialCommand(5, flag, is_admin=True), uow,
    )
    assert topic.is_topic is flag
    uow.commit.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('is_admin', 'error'),
    [(False, PermissionDeniedError), (True, EntityNotFoundError)],
)
async def test_rejects_non_admin_and_missing(is_admin, error):
    uow = AsyncMock()
    uow.topic_repository.get_by_id.return_value = None
    with pytest.raises(error):
        await handle_set_topic_special_command(
            commands.SetTopicSpecialCommand(5, True, is_admin=is_admin), uow,
        )
    uow.commit.assert_not_awaited()
