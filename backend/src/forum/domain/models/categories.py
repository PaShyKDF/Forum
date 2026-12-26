from typing import TYPE_CHECKING

from sqlalchemy import Boolean, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from forum.domain.models.base import Base
from forum.domain.models.mixins import (
    CreatedAtMixin,
    IDMixin,
    IsActiveMixin,
    PositionMixin,
    TitleUniqueMixin,
    UpdatedAtMixin,
)


if TYPE_CHECKING:
    from forum.domain.models.topics import Topic


class Category(
    IDMixin,
    TitleUniqueMixin,
    PositionMixin,
    IsActiveMixin,
    CreatedAtMixin,
    UpdatedAtMixin,
    Base,
):
    """
    Категория форума (верхний уровень на главной).

    is_topic=True — специальная категория.
    Без описания: только название.
    """

    is_topic: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )

    topics: Mapped[list['Topic']] = relationship(
        back_populates='category',
        cascade='all, delete-orphan',
        order_by='Topic.position',
    )

    def __str__(self) -> str:
        return self.title
