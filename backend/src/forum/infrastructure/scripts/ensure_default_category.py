"""Создаёт категорию «Общий», если её нет."""

import asyncio

from forum.domain.models import Category
from forum.service_layer.unit_of_work import UnitOfWork


DEFAULT_CATEGORY_TITLE = 'Общий'


async def _bump_zero_positions(uow: UnitOfWork) -> None:
    """
    Убирает позицию 0: сдвигает шкалу на +1.

    Args:
        uow: открытый Unit of Work.
    """
    for is_topic in (False, True):
        zero = await uow.category_repository.get_by_position(
            is_topic=is_topic,
            position=0,
        )
        if zero is not None:
            await uow.category_repository.shift_positions_up(
                is_topic=is_topic,
                from_position=0,
            )


async def ensure_default_category() -> None:
    """Гарантирует категорию «Общий»."""
    async with UnitOfWork() as uow:
        await _bump_zero_positions(uow)

        category = await uow.category_repository.get_by_title(
            DEFAULT_CATEGORY_TITLE,
        )
        if category is None:
            category = Category(
                title=DEFAULT_CATEGORY_TITLE,
                position=1,
                is_topic=False,
                is_active=True,
            )
            await uow.category_repository.add(category)

        await uow.commit()
        print(f'Категория «{DEFAULT_CATEGORY_TITLE}» id={category.id}')


if __name__ == '__main__':
    asyncio.run(ensure_default_category())
