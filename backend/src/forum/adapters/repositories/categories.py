"""Репозиторий категорий форума."""

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from forum.adapters.repositories.base import SQLAlchemyRepository
from forum.domain.models import Category


class CategoryRepository(SQLAlchemyRepository[Category, int]):
    """Репозиторий категорий форума."""

    def __init__(self, session: AsyncSession):
        super().__init__(Category, session)

    async def list_filtered(
        self,
        *,
        is_topic: bool | None = None,
        is_active: bool = True,
    ) -> list[Category]:
        """
        Список категорий с фильтром и сортировкой.

        Сортировка по position ASC.

        Args:
            is_topic: фильтр флага is_topic или None.
            is_active: фильтр активности (по умолчанию True).

        Returns:
            Список Category, отсортированный по position.
        """
        stmt = select(Category).where(
            Category.is_active.is_(is_active),
        )
        if is_topic is not None:
            stmt = stmt.where(Category.is_topic.is_(is_topic))
        stmt = stmt.order_by(Category.position.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().unique().all())

    async def list_scale(
        self,
        *,
        is_topic: bool,
    ) -> list[Category]:
        """
        Все категории шкалы (включая неактивные).

        Сортировка по position ASC. Статус is_active
        не фильтруется.

        Args:
            is_topic: True — специальные, False — обычные.

        Returns:
            Список Category шкалы по position.
        """
        stmt = (
            select(Category)
            .where(Category.is_topic.is_(is_topic))
            .order_by(Category.position.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().unique().all())

    async def get_active_by_id(
        self,
        category_id: int,
    ) -> Category | None:
        """
        Активная категория по ID.

        Args:
            category_id: ID категории.

        Returns:
            Category или None.
        """
        stmt = select(Category).where(
            Category.id == category_id,
            Category.is_active.is_(True),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_title(
        self,
        title: str,
    ) -> Category | None:
        """
        Категория по точному названию.

        Args:
            title: точное название категории.

        Returns:
            Category или None.
        """
        stmt = select(Category).where(Category.title == title)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_position(
        self,
        *,
        is_topic: bool,
        position: int,
    ) -> Category | None:
        """
        Категория шкалы с точной позицией.

        Args:
            is_topic: шкала (спец / обычные).
            position: искомый position.

        Returns:
            Category или None, если слот свободен.
        """
        stmt = select(Category).where(
            Category.is_topic.is_(is_topic),
            Category.position == position,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_max_position(
        self,
        *,
        is_topic: bool,
    ) -> int:
        """
        Максимальный position в шкале.

        Args:
            is_topic: шкала (спец / обычные).

        Returns:
            max(position) или 0, если категорий нет.
        """
        stmt = select(
            func.coalesce(func.max(Category.position), 0),
        ).where(Category.is_topic.is_(is_topic))
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def list_from_position(
        self,
        *,
        is_topic: bool,
        position: int,
    ) -> list[Category]:
        """
        Категории шкалы с position >= указанного.

        Args:
            is_topic: шкала (спец / обычные).
            position: нижняя граница включительно.

        Returns:
            Список Category по position ASC.
        """
        stmt = (
            select(Category)
            .where(
                Category.is_topic.is_(is_topic),
                Category.position >= position,
            )
            .order_by(Category.position.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().unique().all())

    async def shift_positions_up(
        self,
        *,
        is_topic: bool,
        from_position: int,
        exclude_id: int | None = None,
    ) -> None:
        """
        Сдвигает position на +1 для записей >= from.

        Args:
            is_topic: шкала (спец / обычные).
            from_position: начиная с какой позиции.
            exclude_id: ID категории, которую не сдвигать.
        """
        stmt = (
            update(Category)
            .where(
                Category.is_topic.is_(is_topic),
                Category.position >= from_position,
            )
            .values(position=Category.position + 1)
        )
        if exclude_id is not None:
            stmt = stmt.where(Category.id != exclude_id)
        await self.session.execute(stmt)
        await self.session.flush()

    async def shift_positions_down(
        self,
        *,
        is_topic: bool,
        after_position: int,
        exclude_id: int | None = None,
    ) -> None:
        """
        Сдвигает position на -1 для записей > after.

        Args:
            is_topic: шкала (спец / обычные).
            after_position: позиции строго больше этой.
            exclude_id: ID категории, которую не сдвигать.
        """
        stmt = (
            update(Category)
            .where(
                Category.is_topic.is_(is_topic),
                Category.position > after_position,
            )
            .values(position=Category.position - 1)
        )
        if exclude_id is not None:
            stmt = stmt.where(Category.id != exclude_id)
        await self.session.execute(stmt)
        await self.session.flush()
