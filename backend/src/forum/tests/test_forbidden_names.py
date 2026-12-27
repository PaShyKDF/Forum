"""Служебные и обидные имена, логины старых аккаунтов с почтой."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import uuid
import zipfile

import pytest

from forum.domain import commands
from forum.domain.exceptions import DomainError
from forum.service_layer import forbidden_names
from forum.service_layer.forbidden_names import is_forbidden_name
from forum.service_layer.handlers.auth import (
    ensure_user_command_from_keycloak,
)
from forum.service_layer.handlers.users import (
    handle_update_user_profile_command,
)


LOGINS = [
    line.split(' ', 1)
    for line in Path(__file__)
    .with_name('forbidden_logins.txt')
    .read_text(encoding='utf-8')
    .splitlines()
    if line and not line.startswith('#')
]
UID = uuid.UUID('12345678-1234-5678-1234-567812345678')


@pytest.mark.parametrize(('mark', 'login'), LOGINS)
def test_shared_logins(mark, login):
    assert is_forbidden_name(login) is (mark == '-')


@pytest.mark.parametrize(
    'name',
    [
        'Администратор',
        'Админ форума',
        'аdmin',  # первая «а» русская
        'Модератор Иван',
        'М о д е р а т о р',
        'Автор',
        'Служба поддержки',
        'Техподдержка',
        'Пользователь удален',
        'Удалённый',
        'ad\u200bmin',
        'ádmin',
        'ＡＤＭＩＮ',
        '@dmin',
        'Хуй',
        'х_у_й',
        'xуй',  # первая «x» латинская
        'Мудак',
        'Долбоёб',
        'ёбаный',
        'пидорас',
        'Блядь',
        'сука',
    ],
)
def test_forbidden_display_names(name):
    assert is_forbidden_name(name)


@pytest.mark.parametrize(
    'name',
    [
        'Иван Петров',
        'Психую',
        'Страхуем всех',
        'Колебания',
        'Дебаты',
        'Хлеба',
        'Учебный',
        'Небо',
        'Екатеринбург',
        'Команда мечты',
        'Авторитет',
        'Мандарин',
        'Рубля',
        'Барсук',
        'Требования',
        'Оскорблять',
        'Мария-Луиза',
        'Анна 2',
        '😀',
    ],
)
def test_allowed_display_names(name):
    assert not is_forbidden_name(name)


def test_keycloak_jar_has_same_list():
    jar = next(
        (
            path
            for parent in Path(__file__).resolve().parents
            for path in parent.glob(
                'keycloak-spi/providers/forum-registration-terms.jar',
            )
        ),
        None,
    )
    if jar is None:
        pytest.skip('jar есть только в репозитории, не в контейнере')
    source = Path(forbidden_names.__file__).with_suffix('.txt')
    with zipfile.ZipFile(jar) as archive:
        assert archive.read(source.name) == source.read_bytes()


def test_login_becomes_display_name():
    command = ensure_user_command_from_keycloak(
        {
            'sub': str(UID),
            'preferred_username': 'ivan',
            'name': 'Администратор Иванов',
        },
    )
    assert command.username == command.display_name == 'ivan'


@pytest.mark.parametrize('login', ['a@example.com', None])
def test_email_never_becomes_login(login):
    command = ensure_user_command_from_keycloak(
        {
            'sub': str(UID),
            'preferred_username': login,
            'email': 'a@example.com',
        },
    )
    assert command.username == command.display_name == 'user-123456781234'
    assert command.email == 'a@example.com'


def _uow(display_name):
    uow = AsyncMock()
    uow.user_repository.get_by_id.return_value = SimpleNamespace(
        display_name=display_name,
    )
    uow.user_repository.update_display_name.return_value = None
    return uow


async def _rename(uow, name):
    await handle_update_user_profile_command(
        commands.UpdateUserProfileCommand(
            user_uid=UID,
            display_name=name,
        ),
        uow,
    )


@pytest.mark.asyncio
async def test_rename_to_forbidden_is_rejected():
    uow = _uow('Иван')
    with pytest.raises(DomainError) as error:
        await _rename(uow, 'Администратор')
    assert error.value.error_code == 'FORBIDDEN_DISPLAY_NAME'
    uow.user_repository.update_display_name.assert_not_called()


@pytest.mark.asyncio
async def test_old_forbidden_name_does_not_block_profile_save(monkeypatch):
    # Форма профиля шлёт имя и тогда, когда меняют только фото
    uow = _uow('Администратор')
    uow.user_repository.update_display_name.return_value = MagicMock()
    monkeypatch.setattr(
        'forum.service_layer.handlers.users.build_user_profile_response',
        MagicMock(),
    )
    await _rename(uow, 'Администратор')
    uow.commit.assert_awaited_once()
