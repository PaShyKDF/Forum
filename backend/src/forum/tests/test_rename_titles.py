"""Тесты переименования категорий."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from forum.domain import commands
from forum.domain.exceptions import (
    CategoryTitleExistsError,
    PermissionDeniedError,
)
from forum.service_layer.handlers.categories import (
    handle_update_category_command,
)


def _category(
    category_id: int = 1,
    *,
    title: str = 'Категория',
    position: int = 1,
    is_topic: bool = False,
):
    return SimpleNamespace(
        id=category_id,
        title=title,
        position=position,
        is_topic=is_topic,
    )


def _category_uow(category=None):
    uow = AsyncMock()
    uow.category_repository = AsyncMock()
    uow.commit = AsyncMock()
    if category is not None:
        uow.category_repository.get_by_id = AsyncMock(
            return_value=category,
        )
        uow.category_repository.update = AsyncMock(
            side_effect=lambda entity: entity,
        )
    return uow


@pytest.mark.asyncio
async def test_update_category_title_success():
    category = _category(title='Старое')
    uow = _category_uow(category)
    uow.category_repository.get_by_title = AsyncMock(
        return_value=None,
    )
    result = await handle_update_category_command(
        commands.UpdateCategoryCommand(
            category_id=1,
            title='Новое',
            is_admin=True,
        ),
        uow,
    )
    assert result.title == 'Новое'
    assert category.title == 'Новое'
    uow.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_update_category_title_same_allowed():
    category = _category(title='То же')
    uow = _category_uow(category)
    uow.category_repository.get_by_title = AsyncMock(
        return_value=category,
    )
    result = await handle_update_category_command(
        commands.UpdateCategoryCommand(
            category_id=1,
            title='То же',
            is_admin=True,
        ),
        uow,
    )
    assert result.title == 'То же'
    uow.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_update_category_title_duplicate():
    category = _category(1, title='Старое')
    other = _category(2, title='Занято')
    uow = _category_uow(category)
    uow.category_repository.get_by_title = AsyncMock(
        return_value=other,
    )
    with pytest.raises(CategoryTitleExistsError):
        await handle_update_category_command(
            commands.UpdateCategoryCommand(
                category_id=1,
                title='Занято',
                is_admin=True,
            ),
            uow,
        )


@pytest.mark.asyncio
async def test_update_category_title_rejects_non_admin():
    with pytest.raises(PermissionDeniedError):
        await handle_update_category_command(
            commands.UpdateCategoryCommand(
                category_id=1,
                title='Новое',
                is_admin=False,
            ),
            _category_uow(),
        )
