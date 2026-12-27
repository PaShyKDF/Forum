"""Заменяет почту в логинах старых аккаунтов на user-…"""

import asyncio

from sqlalchemy import or_, select

from forum.domain.models import User
from forum.service_layer.handlers.auth import (
    generated_username,
    make_initials,
)
from forum.service_layer.unit_of_work import UnitOfWork


async def replace_email_usernames() -> None:
    """Прячет почту в логине и имени; вход по почте идёт через Keycloak."""
    async with UnitOfWork() as uow:
        users = await uow.session.scalars(
            select(User).where(
                or_(
                    User.username.contains('@'),
                    User.display_name == User.email,
                ),
            ),
        )
        count = 0
        for user in users:
            new_name = generated_username(user.uid)
            if user.display_name in (user.username, user.email):
                user.display_name = new_name
                user.initials = make_initials(new_name)
            if '@' in user.username:
                user.username = new_name
            count += 1
        await uow.commit()
    print(f'Почта в логинах заменена у аккаунтов: {count}')


if __name__ == '__main__':
    asyncio.run(replace_email_usernames())
