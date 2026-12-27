#!/usr/bin/env python3
"""
Включает проверки на форме регистрации Keycloak. Можно запускать повторно.

    ./keycloak-spi/scripts/enable-registration.py usernames
        логин выбирают при регистрации (без служебных и обидных слов),
        сменить его потом нельзя, вход по почте остаётся
    ./keycloak-spi/scripts/enable-registration.py terms
        без согласия с правилами регистрация отклоняется

Адрес и админ берутся из .env (FORUM_KEYCLOAK_BASE_URL,
FORUM_KEYCLOAK_REALM, FORUM_KC_ADMIN_LOGIN, FORUM_KC_ADMIN_PASSWORD),
переменные окружения с теми же именами важнее.
"""

import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


PROVIDERS = {
    'terms': 'registration-terms-and-conditions',
    'usernames': 'registration-username-rules',
}
FLOW_COPY = 'forum registration'


def load_settings() -> dict[str, str]:
    """Настройки из .env и окружения."""
    settings = {
        'FORUM_KEYCLOAK_BASE_URL': 'http://localhost:8282',
        'FORUM_KEYCLOAK_REALM': 'Forum',
        'FORUM_KC_ADMIN_LOGIN': 'admin',
        'FORUM_KC_ADMIN_PASSWORD': 'admin',
    }
    env_file = Path(__file__).resolve().parents[2] / '.env'
    lines = env_file.read_text().splitlines() if env_file.exists() else []
    for line in lines:
        key, _, value = line.partition('=')
        if key in settings:
            settings[key] = value.split(' #')[0].strip().strip('\'"')
    return {key: os.environ.get(key, settings[key]) for key in settings}


class Keycloak:
    """Admin API одного realm."""

    def __init__(self, settings: dict[str, str]):
        base = settings['FORUM_KEYCLOAK_BASE_URL'].rstrip('/')
        realm = quote(settings['FORUM_KEYCLOAK_REALM'])
        body = urlencode({
            'grant_type': 'password',
            'client_id': 'admin-cli',
            'username': settings['FORUM_KC_ADMIN_LOGIN'],
            'password': settings['FORUM_KC_ADMIN_PASSWORD'],
        })
        token_url = f'{base}/realms/master/protocol/openid-connect/token'
        with urlopen(token_url, body.encode(), timeout=30) as response:
            self.token = json.load(response)['access_token']
        self.url = f'{base}/admin/realms/{realm}'
        self.name = f'{base}, realm {realm}'

    def call(self, method: str, path: str = '', body=None):
        """Запрос к Admin API; path — уже закодированный."""
        request = Request(
            self.url + path,
            None if body is None else json.dumps(body).encode(),
            {
                'Authorization': f'Bearer {self.token}',
                'Content-Type': 'application/json',
            },
            method=method,
        )
        with urlopen(request, timeout=30) as response:
            data = response.read()
        return json.loads(data) if data else None

    def executions(self, flow: str) -> list[dict]:
        """Шаги flow вместе с вложенными."""
        return self.call('GET', f'{flow_path(flow)}/executions')


def flow_path(alias: str) -> str:
    """Путь flow в Admin API."""
    return f'/authentication/flows/{quote(alias, safe="")}'


def enable_step(keycloak: Keycloak, provider: str) -> None:
    """Добавляет обязательный шаг в форму регистрации."""
    flow = keycloak.call('GET')['registrationFlow']
    flows = {
        item['alias']: item
        for item in keycloak.call('GET', '/authentication/flows')
    }
    # Встроенный flow Keycloak менять не даёт: работаем с копией
    if flows[flow]['builtIn']:
        if FLOW_COPY not in flows:
            keycloak.call(
                'POST',
                f'{flow_path(flow)}/copy',
                {'newName': FLOW_COPY},
            )
        flow = FLOW_COPY

    steps = keycloak.executions(flow)
    if not any(step.get('providerId') == provider for step in steps):
        form = next(
            step['displayName']
            for step in steps
            if step.get('authenticationFlow')
        )
        keycloak.call(
            'POST',
            f'{flow_path(form)}/executions/execution',
            {'provider': provider},
        )
        steps = keycloak.executions(flow)

    step = next(
        step for step in steps if step.get('providerId') == provider
    )
    keycloak.call(
        'PUT',
        f'{flow_path(flow)}/executions',
        {**step, 'requirement': 'REQUIRED'},
    )
    # Только теперь: форма ни минуты не работает без проверки
    keycloak.call('PUT', '', {'registrationFlow': flow})


def main() -> None:
    """Точка входа."""
    if len(sys.argv) != 2 or sys.argv[1] not in PROVIDERS:
        sys.exit(__doc__)
    mode = sys.argv[1]
    keycloak = Keycloak(load_settings())
    print(f'Keycloak: {keycloak.name}')
    enable_step(keycloak, PROVIDERS[mode])
    if mode == 'usernames':
        keycloak.call(
            'PUT',
            '',
            {
                'registrationEmailAsUsername': False,
                'editUsernameAllowed': False,
                'loginWithEmailAllowed': True,
            },
        )
    print(f'Готово: {mode}')


if __name__ == '__main__':
    try:
        main()
    except HTTPError as error:
        sys.exit(f'{error} {error.url}\n{error.read().decode()}')
